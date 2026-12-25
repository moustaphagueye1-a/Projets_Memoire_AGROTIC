"""Données agricoles d'une position : météo, pluviométrie, sol, NASA POWER, et fonctions (alerte de semis).

Deux familles, volontairement séparées :
  - les DONNÉES (meteo, pluviometrie, sol, nasa) sont générales : aucune fonction n'y est liée d'avance,
    l'utilisateur choisit lesquelles afficher ;
  - les FONCTIONS (semis) appellent elles-mêmes les données dont elles ont besoin.
Chaque source est indépendante : si l'une tombe en panne, les autres restent disponibles.
"""
import hashlib
import json
import logging
import math
import os
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import requests
from django.core.cache import cache

from .config import JOUR_SEC_MM, KAOLACK, PROFIL_ACTIF, PROFILS, SAISON
from .regles import evaluer
from .sources import pluies_recentes

log = logging.getLogger(__name__)

FORECAST = "https://api.open-meteo.com/v1/forecast"
POWER = "https://power.larc.nasa.gov/api/temporal/daily/point"
SOILGRIDS = "https://rest.isric.org/soilgrids/v2.0/properties/query"
SOLS_KAOLACK = Path(__file__).resolve().parent.parent / "sols_kaolack.json"


# ---------------------------------------------------------------- outils

def distance_km(lat1, lon1, lat2, lon2):
    """Distance entre deux points (formule de haversine)."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = (math.sin((p2 - p1) / 2) ** 2
         + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2)
    return 6371 * 2 * math.asin(math.sqrt(a))


def _n(x, chiffres=1):
    """Nombre arrondi, ou None si la valeur manque."""
    if x is None:
        return None
    x = float(x)
    return None if math.isnan(x) else round(x, chiffres)


# ---------------------------------------------------------------- météo (Open-Meteo)

def _meteo(lat, lon):
    r = requests.get(FORECAST, params={
        "latitude": lat, "longitude": lon,
        "current": "temperature_2m,relative_humidity_2m,weather_code,precipitation,wind_speed_10m",
        "daily": ("precipitation_sum,temperature_2m_max,temperature_2m_min,"
                  "weather_code,precipitation_probability_max"),
        "past_days": 14, "forecast_days": 4, "timezone": "auto",
    }, timeout=20)
    r.raise_for_status()
    js = r.json()
    cur, daily = js["current"], js["daily"]
    jours = daily["time"]
    i = jours.index(cur["time"][:10])  # position d'aujourd'hui dans les listes

    def val(cle, k, chiffres=1):
        return _n(daily[cle][k], chiffres)

    pluies = [{"date": jours[k], "mm": val("precipitation_sum", k)}
              for k in range(max(0, i - 14), i + 1)]
    passe = [p["mm"] for p in pluies[:-1]]

    connus = [mm for mm in passe if mm is not None]

    jours_secs, secs_incomplets = 0, False
    for mm in reversed(passe):
        if mm is None:  # jour inconnu : on ne sait pas s'il a été sec
            secs_incomplets = True
            break
        if mm >= JOUR_SEC_MM:
            break
        jours_secs += 1

    previsions = [{"date": jours[k], "mm": val("precipitation_sum", k),
                   "proba": val("precipitation_probability_max", k, 0),
                   "tmax": val("temperature_2m_max", k, 0),
                   "tmin": val("temperature_2m_min", k, 0),
                   "code": daily["weather_code"][k]}
                  for k in range(i + 1, min(i + 4, len(jours)))]

    return {"ok": True,
            "temperature": _n(cur["temperature_2m"]),
            "humidite": _n(cur["relative_humidity_2m"], 0),
            "vent_kmh": _n(cur["wind_speed_10m"], 0),
            "code": cur["weather_code"],
            "tmax": val("temperature_2m_max", i, 0),
            "tmin": val("temperature_2m_min", i, 0),
            "pluie_jour": pluies[-1]["mm"],
            "pluie_14j": round(sum(connus), 1) if connus else None,
            "jours_manquants": len(passe) - len(connus),
            "jours_secs": jours_secs,
            "jours_secs_incomplets": secs_incomplets,
            "fenetre_jours": len(passe),
            "pluies": pluies,
            "previsions": previsions}


# ---------------------------------------------------------------- NASA POWER

VARIABLES_NASA = "T2M,T2M_MAX,T2M_MIN,RH2M,WS2M,ALLSKY_SFC_SW_DWN,PRECTOTCORR"


def _e0(t):
    """Pression de vapeur saturante (kPa) à la température t (°C)."""
    return 0.6108 * np.exp(17.27 * t / (t + 237.3))


def et0_fao56(tmax, tmin, rh_moy, u2, rs, lat, jour, alt):
    """ET0 (mm/jour) par Penman-Monteith FAO-56 (même formule que extraire_et0.py)."""
    tmoy = (tmax + tmin) / 2.0
    es = (_e0(tmax) + _e0(tmin)) / 2.0
    ea = rh_moy / 100.0 * es
    delta = 4098.0 * _e0(tmoy) / (tmoy + 237.3) ** 2
    pression = 101.3 * ((293.0 - 0.0065 * alt) / 293.0) ** 5.26
    gamma = 0.000665 * pression
    phi = np.radians(lat)
    dr = 1.0 + 0.033 * np.cos(2 * np.pi * jour / 365.0)
    decl = 0.409 * np.sin(2 * np.pi * jour / 365.0 - 1.39)
    ws = np.arccos(np.clip(-np.tan(phi) * np.tan(decl), -1.0, 1.0))
    ra = (24 * 60 / np.pi) * 0.0820 * dr * (
        ws * np.sin(phi) * np.sin(decl) + np.cos(phi) * np.cos(decl) * np.sin(ws))
    rso = (0.75 + 2e-5 * alt) * ra
    rns = 0.77 * rs
    rapport = np.clip(rs / rso, 0.3, 1.0)
    rnl = 4.903e-9 * ((tmax + 273.16) ** 4 + (tmin + 273.16) ** 4) / 2.0 * (
        0.34 - 0.14 * np.sqrt(ea)) * (1.35 * rapport - 0.35)
    rn = rns - rnl
    num = 0.408 * delta * rn + gamma * 900.0 / (tmoy + 273.0) * u2 * (es - ea)
    return num / (delta + gamma * (1.0 + 0.34 * u2))


def _nasa(lat, lon):
    fin = date.today() - timedelta(days=3)  # NASA POWER publie avec quelques jours de retard
    debut = fin - timedelta(days=13)
    r = requests.get(POWER, params={
        "parameters": VARIABLES_NASA, "community": "AG", "longitude": lon, "latitude": lat,
        "start": debut.strftime("%Y%m%d"), "end": fin.strftime("%Y%m%d"), "format": "JSON",
    }, timeout=45)
    r.raise_for_status()
    js = r.json()

    df = pd.DataFrame(js["properties"]["parameter"])
    df.index = pd.to_datetime(df.index, format="%Y%m%d")
    df = df.replace(-999, np.nan).sort_index()
    obligatoires = ["T2M_MAX", "T2M_MIN", "RH2M", "WS2M", "ALLSKY_SFC_SW_DWN"]
    df = df.dropna(subset=obligatoires).tail(7)
    if df.empty:
        raise ValueError("NASA POWER n'a pas encore de données pour cette position")

    try:
        alt = max(float(js["geometry"]["coordinates"][2]), 0.0)
    except (KeyError, IndexError, TypeError, ValueError):
        alt = 30.0

    rs = df["ALLSKY_SFC_SW_DWN"]
    if rs.mean() < 12:  # unité kWh/m2/jour : conversion en MJ/m2/jour (comme extraire_et0.py)
        rs = rs * 3.6
    et0 = et0_fao56(df["T2M_MAX"], df["T2M_MIN"], df["RH2M"], df["WS2M"], rs,
                    lat, df.index.dayofyear.values, alt).clip(lower=0)
    tmoy = df["T2M"].fillna(df[["T2M_MAX", "T2M_MIN"]].mean(axis=1))
    pluie = df["PRECTOTCORR"] if "PRECTOTCORR" in df else pd.Series(np.nan, index=df.index)

    jours = [{"date": d.date().isoformat(), "tmoy": _n(tmoy[d]), "tmax": _n(df.at[d, "T2M_MAX"]),
              "tmin": _n(df.at[d, "T2M_MIN"]), "rh": _n(df.at[d, "RH2M"], 0),
              "rs": _n(rs[d]), "et0": _n(et0[d], 2), "pluie": _n(pluie[d])}
             for d in df.index]
    return {"ok": True, "derniere_date": jours[-1]["date"], "nb_jours": len(jours),
            "resume": {"tmoy": _n(tmoy.mean()), "rs": _n(rs.mean()), "et0": _n(et0.mean(), 2),
                       "rh": _n(df["RH2M"].mean(), 0), "pluie": _n(pluie.sum())},
            "jours": jours}


# ---------------------------------------------------------------- sol (iSDAsoil, repli SoilGrids)

PROPRIETES_SOL = ("sand", "silt", "clay", "phh2o", "soc")
PROFONDEURS = {"0-5cm": 5, "5-15cm": 10, "15-30cm": 15}  # épaisseurs en cm


def classe_texture(s, l, a):
    """Classe de texture (triangle USDA) à partir de sable, limon, argile en %."""
    if l + 1.5 * a < 15:
        return "Sableuse"
    if l + 1.5 * a >= 15 and l + 2 * a < 30:
        return "Sablo-limoneuse"
    if (7 <= a < 20 and s > 52 and l + 2 * a >= 30) or (a < 7 and l < 50 and l + 2 * a >= 30):
        return "Sablo-limoneuse"
    if 7 <= a < 27 and 28 <= l < 50 and s <= 52:
        return "Limoneuse équilibrée"
    if (l >= 50 and 12 <= a < 27) or (50 <= l < 80 and a < 12) or (l >= 80 and a < 12):
        return "Limoneuse"
    if 20 <= a < 35 and l < 28 and s > 45:
        return "Sablo-argileuse"
    if 27 <= a < 40 and 20 < s <= 45:
        return "Argilo-limoneuse"
    if 27 <= a < 40 and s <= 20:
        return "Argilo-limoneuse"
    if a >= 35 and s > 45:
        return "Sablo-argileuse"
    if a >= 40:
        return "Argileuse"
    return "Limoneuse équilibrée"


def reserve_utile_mm_par_m(sable, argile, matiere_organique):
    """Réserve utile estimée (mm d'eau par mètre de sol), pédotransfert de Saxton et Rawls (2006).

    sable et argile en %, matière organique en %.
    """
    s, c, om = sable / 100.0, argile / 100.0, matiere_organique
    t1500 = (-0.024 * s + 0.487 * c + 0.006 * om + 0.005 * s * om
             - 0.013 * c * om + 0.068 * s * c + 0.031)
    pf_1500 = t1500 + (0.14 * t1500 - 0.02)
    t33 = (-0.251 * s + 0.195 * c + 0.011 * om + 0.006 * s * om
           - 0.027 * c * om + 0.452 * s * c + 0.299)
    cc_33 = t33 + (1.283 * t33 ** 2 - 0.374 * t33 - 0.015)
    return max(0.0, (cc_33 - pf_1500) * 1000.0)


def _etude_kaolack(lat, lon):
    """Résultats de l'étude iSDAsoil + Rosetta3 de Kaolack, seulement près de Kaolack."""
    if distance_km(lat, lon, KAOLACK["lat"], KAOLACK["lon"]) > 30:
        return None
    try:
        sols = json.loads(SOLS_KAOLACK.read_text(encoding="utf-8"))["sols"]
        return {nom: round(s["ru_mm_par_m"]["central"]) for nom, s in sols.items()}
    except (OSError, ValueError, KeyError):
        return None


def _fiche_sol(sable, limon, argile, ph, carbone, source, lat, lon, cirad=None):
    """Fiche de sol commune aux deux sources. carbone : carbone organique en g/kg.

    cirad : réserve utile lue dans la carte du CIRAD (voir _cirad), prioritaire sur l'estimation.
    """
    somme = sable + limon + argile
    sable, limon, argile = (100 * x / somme for x in (sable, limon, argile))
    matiere_organique = carbone * 1.724 / 10  # g/kg de carbone vers % de matière organique
    fiche = {"ok": True, "source": source,
             "sable": round(sable), "limon": round(limon), "argile": round(argile),
             "ph": _n(ph), "carbone": _n(carbone),
             "texture": classe_texture(sable, limon, argile),
             "etude_kaolack": _etude_kaolack(lat, lon)}
    if cirad:  # ce qu'iSDAsoil ne donne pas (eau du sol) vient du CIRAD
        fiche.update(reserve_utile=cirad["reserve_utile"], reserve_source=SOURCE_CIRAD,
                     capacite_champ=cirad.get("capacite_champ"),
                     point_fletrissement=cirad.get("point_fletrissement"))
    else:
        fiche.update(reserve_utile=round(reserve_utile_mm_par_m(sable, argile, matiere_organique)),
                     reserve_source="Estimation (Saxton et Rawls, 2006) à partir de la texture")
    return fiche


# -- iSDAsoil, lu dans Google Earth Engine (comme extraire_sol.py)

ISDA = "ISDASOIL/Africa/v1/"
EE_PROJETS = ["memoire-516902", "premierprojet-512908"]  # essayés dans l'ordre, comme extraire_sol.py
_EE_VERROU = threading.Lock()
_EE_PRET = False


def _earth_engine():
    """Initialise Earth Engine une seule fois et renvoie le module `ee`.

    Sans configuration, utilise les identifiants enregistrés par ee.Authenticate().
    Pour un serveur : EE_KEY_FILE = chemin d'une clé JSON de compte de service.
    EE_PROJECT impose un projet précis.
    """
    global _EE_PRET
    import ee  # import tardif : sans le paquet, on bascule sur SoilGrids
    with _EE_VERROU:
        if not _EE_PRET:
            projets = [os.environ["EE_PROJECT"]] if os.environ.get("EE_PROJECT") else EE_PROJETS
            cle = os.environ.get("EE_KEY_FILE")
            derniere = None
            for projet in projets:
                try:
                    if cle:
                        compte = json.loads(Path(cle).read_text(encoding="utf-8"))["client_email"]
                        ee.Initialize(ee.ServiceAccountCredentials(compte, cle), project=projet)
                    else:
                        ee.Initialize(project=projet)
                    _EE_PRET = True
                    break
                except Exception as erreur:
                    derniere = erreur
            if not _EE_PRET:
                raise RuntimeError(f"Earth Engine non initialisé : {derniere}")
    return ee


# -- CIRAD (Lavarenne et Leroux, 2024) : eau du sol, que iSDAsoil ne fournit pas.
# Mêmes assets et mêmes conversions que extraire_sol.py. Couverture : Sénégal seulement.

SOURCE_CIRAD = "CIRAD (Lavarenne et Leroux, 2024), couche 0-20 cm"
ASSETS_CIRAD = {
    "awc": "projects/memoire-516902/assets/senegal_theta_a_mm_interp_0_20cm_mask",  # mm/cm
    "fc": "projects/memoire-516902/assets/senegal_theta_fc_0_20cm_mask",             # %vol
    "pwp": "projects/memoire-516902/assets/senegal_theta_wp_0_20cm_mask",            # %vol
}


def _reducteur(ee, moyenne):
    """Pixel central (un point) ou moyenne des pixels de la parcelle (un polygone)."""
    return ee.Reducer.mean() if moyenne else ee.Reducer.first()


def _valeur_asset(ee, asset, point, moyenne=False):
    """Valeur d'un asset au point (ou moyenne sur le polygone), ou None (hors couverture, masque, asset illisible)."""
    try:
        img = ee.Image(asset).select(0).rename("v")
        v = img.reduceRegion(_reducteur(ee, moyenne), point, 30, maxPixels=10**8).getInfo().get("v")
    except Exception as erreur:
        log.warning("Asset CIRAD illisible (%s) : %s", asset.rsplit("/", 1)[-1], erreur)
        return None
    if v is None or v == -9999:
        return None
    return float(v)


def _pourcent_vol(v):
    """Teneur en eau en %vol ; une valeur entre 0 et 1 est une fraction (comme extraire_sol.py)."""
    return v * 100.0 if 0 < v <= 1.0 else v


def _cirad(ee, point, moyenne=False):
    """Réserve utile (mm/m) lue dans la carte du CIRAD, ou None si elle n'existe pas ici.

    D'abord la couche de réserve utile (mm/cm x 100) ; à défaut, capacité au champ moins point de
    flétrissement (%vol x 10). Ne lève jamais d'erreur : sans CIRAD, on garde l'estimation.
    """
    try:
        awc = _valeur_asset(ee, ASSETS_CIRAD["awc"], point, moyenne)
        fc = _valeur_asset(ee, ASSETS_CIRAD["fc"], point, moyenne)
        pwp = _valeur_asset(ee, ASSETS_CIRAD["pwp"], point, moyenne)
        fc = _pourcent_vol(fc) if fc else None
        pwp = _pourcent_vol(pwp) if pwp else None
        ru = awc * 100.0 if awc else None
        if ru is None and fc is not None and pwp is not None and fc > pwp:
            ru = (fc - pwp) * 10.0
        if ru is None or not 0 < ru < 400:  # absent ou invraisemblable : on garde l'estimation
            return None
        return {"reserve_utile": round(ru), "capacite_champ": _n(fc), "point_fletrissement": _n(pwp)}
    except Exception as erreur:
        log.warning("CIRAD indisponible : %s", erreur)
        return None


def _sol_isdasoil(lat, lon, contour=None):
    """Sol au point central ; avec un contour, moyenne des pixels de 30 m à l'intérieur de la parcelle."""
    ee = _earth_engine()
    moyenne = bool(contour)
    point = ee.Geometry.Polygon([contour]) if moyenne else ee.Geometry.Point([lon, lat])

    def bande(nom, asset):
        return ee.Image(ISDA + asset).select("mean_0_20").rename(nom)

    image = ee.Image.cat([bande("sable", "sand_content"), bande("limon", "silt_content"),
                          bande("argile", "clay_content"), bande("carbone", "carbon_organic")])
    v = image.reduceRegion(_reducteur(ee, moyenne), point, 30, maxPixels=10**8).getInfo()
    if any(v.get(k) is None for k in ("sable", "limon", "argile", "carbone")):
        raise ValueError("Position hors de la couverture iSDAsoil (Afrique)")

    # Texture : % directs ou valeurs à rétro-transformer ; on garde la lecture dont la somme se
    # rapproche de 100 % (même test que extraire_sol.py).
    brut = (v["sable"], v["limon"], v["argile"])
    lectures = [brut, tuple(math.exp(x / 10.0) - 1.0 for x in brut)]
    sable, limon, argile = min(lectures, key=lambda t: abs(sum(t) - 100.0))
    carbone = math.exp(v["carbone"] / 10.0) - 1.0  # g/kg, rétro-transformation du catalogue

    ph = None
    try:  # le pH est facultatif : son absence ne doit pas faire perdre le reste
        brut_ph = bande("ph", "ph").reduceRegion(_reducteur(ee, moyenne), point, 30, maxPixels=10**8).getInfo().get("ph")
        if brut_ph is not None:
            ph = brut_ph / 10.0 if brut_ph > 14 else brut_ph  # stocké en pH x 10
    except Exception as erreur:
        log.warning("pH iSDAsoil indisponible : %s", erreur)

    fiche = _fiche_sol(sable, limon, argile, ph, carbone,
                       "iSDAsoil (Hengl et al., 2021), couche 0-20 cm", lat, lon,
                       cirad=_cirad(ee, point, moyenne))
    if moyenne:  # nombre de pixels de 30 m dans la parcelle, pour l'afficher
        n = ee.Image.constant(1).reduceRegion(ee.Reducer.count(), point, 30, maxPixels=10**8).getInfo().get("constant")
        fiche["surface"] = {"pixels": int(n or 0), "methode": "moyenne des pixels de la parcelle"}
    return fiche


# -- SoilGrids : source de secours, mondiale et sans identifiants

def _sol_soilgrids(lat, lon):
    params = [("lon", lon), ("lat", lat), ("value", "mean")]
    params += [("property", p) for p in PROPRIETES_SOL] + [("depth", d) for d in PROFONDEURS]
    r = requests.get(SOILGRIDS, params=params, timeout=45)
    r.raise_for_status()

    moyennes = {}
    for couche in r.json()["properties"]["layers"]:
        facteur = (couche.get("unit_measure") or {}).get("d_factor") or 1
        total = poids = 0.0
        for prof in couche.get("depths", []):
            valeur = (prof.get("values") or {}).get("mean")
            epaisseur = PROFONDEURS.get(prof.get("label"))
            if valeur is None or epaisseur is None:
                continue
            total += valeur / facteur * epaisseur
            poids += epaisseur
        if poids:
            moyennes[couche["name"]] = total / poids
    if not all(p in moyennes for p in PROPRIETES_SOL):
        raise ValueError("Pas de données de sol à cet endroit")

    return _fiche_sol(moyennes["sand"], moyennes["silt"], moyennes["clay"],
                      moyennes["phh2o"], moyennes["soc"],
                      "SoilGrids (ISRIC), couche 0-30 cm", lat, lon)


def _sol(lat, lon):
    """iSDAsoil d'abord ; si Earth Engine est indisponible, SoilGrids prend le relais."""
    try:
        return _sol_isdasoil(lat, lon)
    except Exception as erreur:
        log.warning("iSDAsoil indisponible (%s) : repli sur SoilGrids", erreur)
    fiche = _sol_soilgrids(lat, lon)
    fiche["source"] += " (iSDAsoil indisponible)"
    fiche["repli"] = True  # gardé peu de temps en cache, pour réessayer iSDAsoil bientôt
    return fiche


def sol_parcelle(contour, lat, lon):
    """Sol d'une parcelle tracée : moyenne sur sa surface si Earth Engine répond, sinon sol du point central.

    Le résultat est gardé 30 jours (le contour fixe la clé). Jamais d'erreur : une panne renvoie
    le sol du point central, signalé par l'absence de la clé « surface ».
    """
    cle = "solsurf_" + hashlib.md5(json.dumps(contour).encode()).hexdigest()
    valeur = cache.get(cle)
    if valeur is not None:
        return valeur
    try:
        valeur = _sol_isdasoil(lat, lon, contour)
    except Exception as erreur:
        log.warning("Sol de la surface indisponible (%s) : sol du point central", erreur)
        return appeler("sol", lat, lon)
    cache.set(cle, valeur, 30 * 24 * 3600)
    return {"date": date.today().isoformat(), "position": {"lat": lat, "lon": lon}, **valeur}


# ---------------------------------------------------------------- alerte de semis

def _alerte(lat, lon):
    aujourdhui = date.today()
    mmdd = aujourdhui.strftime("%m-%d")
    # La règle appliquée est jointe à la réponse : l'écran peut l'expliquer sans la recopier
    regle = {**PROFILS[PROFIL_ACTIF], "jour_sec_mm": JOUR_SEC_MM}
    if not SAISON["debut_recherche"] <= mmdd <= SAISON["fin_recherche"]:
        return {"ok": True, "etat": "hors_saison", "profil": PROFIL_ACTIF, "regle": regle,
                "message": "Hors saison : le suivi du début d'hivernage va du 1er mai au 30 septembre."}
    p = pluies_recentes(lat, lon)[f"{aujourdhui.year}-{SAISON['debut_recherche']}":]
    return {"ok": True, "profil": PROFIL_ACTIF, "regle": regle, **evaluer(p)}


# ---------------------------------------------------------------- données générales

def _open_meteo(lat, lon):
    """Un seul appel Open-Meteo, partagé par la météo et la pluviométrie (gardé 30 minutes)."""
    cle = f"open_meteo_{lat:.2f}_{lon:.2f}"
    brut = cache.get(cle)
    if brut is None:
        brut = _meteo(lat, lon)
        cache.set(cle, brut, 30 * 60)
    return brut


def _conditions(lat, lon):
    """Météo : conditions du moment et prévisions à 3 jours."""
    m = _open_meteo(lat, lon)
    return {k: m[k] for k in ("ok", "temperature", "humidite", "vent_kmh", "code", "tmax", "tmin", "previsions")}


def _pluviometrie(lat, lon):
    """Pluviométrie : pluies observées sur 15 jours, cumul et jours secs d'affilée."""
    m = _open_meteo(lat, lon)
    return {k: m[k] for k in ("ok", "pluie_jour", "pluie_14j", "jours_manquants", "jours_secs", "jours_secs_incomplets", "fenetre_jours", "pluies")}


# Données générales : (producteur, durée de cache en secondes)
DONNEES = {
    "meteo": (_conditions, 30 * 60),
    "pluviometrie": (_pluviometrie, 30 * 60),
    "sol": (_sol, 30 * 24 * 3600),
    "nasa": (_nasa, 6 * 3600),
}
# Fonctions : elles appellent elles-mêmes leurs données (l'alerte de semis lit les pluies de la saison)
FONCTIONS = {
    "semis": (_alerte, 3600),
}


# ---------------------------------------------------------------- assemblage

SOURCES = {
    "meteo": (_meteo, 30 * 60),
    "nasa": (_nasa, 6 * 3600),
    "sol": (_sol, 30 * 24 * 3600),
    "alerte": (_alerte, 3600),
}
ERREURS = {
    "meteo": "Données météo indisponibles pour le moment.",
    "nasa": "Données NASA POWER indisponibles pour le moment.",
    "sol": "Données de sol indisponibles pour cette position.",
    "alerte": "Alerte de semis indisponible pour le moment.",
    "pluviometrie": "Données de pluviométrie indisponibles pour le moment.",
    "semis": "Alerte de semis indisponible pour le moment.",
}


def _executer(nom, lat, lon, registre=None, prefixe="zone"):
    fonction, duree = (registre or SOURCES)[nom]
    cle = f"{prefixe}_{nom}_{lat:.2f}_{lon:.2f}"
    valeur = cache.get(cle)
    if valeur is not None:
        return valeur
    try:
        valeur = fonction(lat, lon)
    except Exception as erreur:  # une source en panne ne bloque pas les autres
        log.warning("Source %s indisponible : %s", nom, erreur)
        return {"ok": False, "erreur": ERREURS[nom]}
    if valeur.get("repli"):
        duree = 10 * 60
    cache.set(cle, valeur, duree)
    return valeur


def donnees_zone(lat, lon):
    """Toutes les données d'une position, récupérées en parallèle (coordonnées arrondies à 1 km)."""
    lat, lon = round(float(lat), 2), round(float(lon), 2)
    with ThreadPoolExecutor(max_workers=len(SOURCES)) as pool:
        futures = {nom: pool.submit(_executer, nom, lat, lon) for nom in SOURCES}
        resultats = {nom: f.result() for nom, f in futures.items()}
    return {"date": date.today().isoformat(), "position": {"lat": lat, "lon": lon}, **resultats}


def appeler(nom, lat, lon):
    """Une donnée générale ou une fonction, à la demande (coordonnées arrondies à 1 km).

    Lève KeyError si le nom est inconnu. Une panne de la source renvoie {"ok": False, "erreur": ...}.
    """
    registre = DONNEES if nom in DONNEES else FONCTIONS
    if nom not in registre:
        raise KeyError(nom)
    lat, lon = round(float(lat), 2), round(float(lon), 2)
    resultat = _executer(nom, lat, lon, registre=registre, prefixe="appel")
    return {"date": date.today().isoformat(), "position": {"lat": lat, "lon": lon}, **resultat}