"""Suivi des pauses sèches d'une parcelle : rassemble les données puis appelle pauses.py.

Données : pluie et ET0 d'Open-Meteo, réserve utile de la fiche de sol (CIRAD), CN de GCN250.
"""
import hashlib
import json
import logging
from datetime import date, timedelta
from pathlib import Path

import requests
from django.core.cache import cache

from alerte_debut import zone
from alerte_recolte.rendement import bilan_rendement, message_alerte
from alerte_debut.sources import ARCHIVE, FORECAST, MARGE_JOURS

from . import cultures, pauses

log = logging.getLogger(__name__)

ASSET_CN = "users/jaafarhadi/GCN250/GCN250Average"
CN_DEFAUT = 68  # valeur GCN250 la plus fréquente à moins de 20 km de Kaolack (52 % de la zone)
VARIABLES = "precipitation_sum,et0_fao_evapotranspiration"
FICHIER_VARIETES = Path(__file__).resolve().parent / "varietes_arachide.json"


class Indisponible(Exception):
    """Une donnée nécessaire au calcul manque : on le dit, on ne la remplace pas en silence."""


def varietes():
    return json.loads(FICHIER_VARIETES.read_text(encoding="utf-8"))["varietes"]


def _lire(url, lat, lon, **periode):
    r = requests.get(url, params={"latitude": lat, "longitude": lon, "daily": VARIABLES,
                                  "timezone": "Africa/Dakar", **periode}, timeout=60)
    r.raise_for_status()
    d = r.json()["daily"]
    return {date.fromisoformat(t): (p, e) for t, p, e in
            zip(d["time"], d["precipitation_sum"], d["et0_fao_evapotranspiration"])}


def meteo_saison(lat, lon, debut, fin, aujourdhui):
    """(pluie, et0) du `debut` à `fin` : archive pour le passé, API de prévision pour le récent."""
    cle = f"saison_{lat:.2f}_{lon:.2f}_{debut}_{fin}_{aujourdhui}"
    valeur = cache.get(cle)
    if valeur is not None:
        return valeur
    jours = {}
    limite = aujourdhui - timedelta(days=MARGE_JOURS)
    if debut <= limite:
        jours.update(_lire(ARCHIVE, lat, lon, start_date=debut.isoformat(),
                           end_date=min(fin, limite).isoformat()))
    if fin > limite:
        jours.update(_lire(FORECAST, lat, lon, past_days=MARGE_JOURS,
                           forecast_days=pauses.HORIZON_JOURS + 1))
    pluie = {d: v[0] for d, v in jours.items() if debut <= d <= fin}
    et0 = {d: v[1] for d, v in jours.items() if debut <= d <= fin}
    cache.set(cle, (pluie, et0), 3 * 3600)
    return pluie, et0


def curve_number(lat, lon, contour=None):
    """(CN, source). Avec un contour : moyenne des pixels de la parcelle. Sans Earth Engine : valeur par défaut."""
    cle = f"cn_{lat:.3f}_{lon:.3f}" + (f"_{hashlib.md5(json.dumps(contour).encode()).hexdigest()[:10]}" if contour else "")
    valeur = cache.get(cle)
    if valeur is not None:
        return valeur, "GCN250"
    try:
        ee = zone._earth_engine()
        if contour:
            valeur = zone._valeur_asset(ee, ASSET_CN, ee.Geometry.Polygon([contour]), moyenne=True)
        else:
            valeur = zone._valeur_asset(ee, ASSET_CN, ee.Geometry.Point([lon, lat]))
    except Exception as erreur:
        log.warning("GCN250 indisponible : %s", erreur)
        valeur = None
    if valeur is None or not 30 <= valeur <= 100:
        return CN_DEFAUT, "valeur par défaut de Kaolack (GCN250 non lu)"
    cache.set(cle, valeur, 30 * 24 * 3600)
    return valeur, "GCN250"


def suivre(lat, lon, variete, semis, aujourdhui, contour=None):
    """Résultat complet pour l'écran. `variete` : un élément de varietes()."""
    cycle = variete["cycle_max"]
    recolte = semis + timedelta(days=cycle)
    code = variete.get("culture", "arachide")
    try:
        params = cultures.CULTURES[code]
        periode = cultures.periode_sensible(code, variete["nom"])
    except (KeyError, ValueError):
        raise Indisponible("Cette culture ou cette variété n'est pas encore prise en charge.")

    # Parcelle tracée : sol et CN moyennés sur sa surface ; sinon, au point central
    sol = zone.sol_parcelle(contour, lat, lon) if contour else zone.appeler("sol", lat, lon)
    ru = sol.get("reserve_utile")
    if not sol.get("ok") or not ru:
        raise Indisponible("Les données de sol sont indisponibles pour cette position.")
    cn, source_cn = curve_number(lat, lon, contour)

    fin = min(recolte, aujourdhui + timedelta(days=pauses.HORIZON_JOURS))
    try:
        pluie, et0 = meteo_saison(lat, lon, date(semis.year, 5, 1), fin, aujourdhui)
        attendu = (fin - date(semis.year, 5, 1)).days + 1
        if len(pluie) != attendu:
            raise ValueError(f"{attendu - len(pluie)} jour(s) absents")
        jours = pauses.bilan(pluie, et0, semis, cycle, ru, cn, params)
    except (requests.RequestException, KeyError, ValueError) as erreur:
        log.warning("Météo de la saison indisponible : %s", erreur)
        raise Indisponible("La pluie ou l'ET0 de la saison sont incomplètes. Réessayez plus tard.")

    alerte = pauses.evaluer_alerte(jours, aujourdhui, semis, cycle, params, periode)
    sans_stress = all(x.ks >= 1 for x in jours if x.jas >= 0 and x.date <= aujourdhui)
    alerte["message"] = message_alerte(code, alerte, sans_stress)
    indice = pauses.wrsi(jours, semis, cycle, aujourdhui)
    situation = None
    if aujourdhui <= recolte:
        x = next(j for j in jours if j.date == aujourdhui)
        situation = {"jas": x.jas, "stade": x.stade, "reserve": round(x.reserve, 1),
                     "taw": round(x.taw, 1), "seuil_stress": round(x.seuil_stress, 1),
                     "ks": round(x.ks, 2), "racines_m": round(x.racines, 2)}
    return {
        "ok": True,
        "culture": code, "periode_sensible": list(periode),
        "variete": variete["nom"], "cycle": cycle,
        "semis": semis.isoformat(), "recolte_prevue": recolte.isoformat(),
        "date": aujourdhui.isoformat(),
        "alerte": alerte,
        "wrsi": indice,
        "rendement": bilan_rendement(code, indice["valeur"], aujourdhui >= recolte),
        "situation": situation,
        "jours": [{"date": x.date.isoformat(), "jas": x.jas, "pluie": round(x.pluie, 1),
                   "reserve": round(x.reserve, 1), "seuil_stress": round(x.seuil_stress, 1),
                   "taw": round(x.taw, 1), "stress": x.ks < 1, "prevision": x.date > aujourdhui}
                  for x in jours if x.jas >= 0],
        "parametres": {"reserve_utile": ru, "source_sol": sol.get("reserve_source"), "sol_sur_surface": bool(sol.get("surface")),
                       "cn": round(cn), "source_cn": source_cn,
                       "source_meteo": "Open-Meteo (pluie et ET0)"},
    }


def wrsi_campagne(lat, lon, nom, semis, cycle, aujourdhui, culture="arachide", contour=None):
    """WRSI d'une campagne (valeur entre 0 et 1, ou None si le bilan hydrique est indisponible).

    Utilisé par la récolte et à la clôture d'une campagne. Même calcul que `suivre` : un seul bilan.
    """
    try:
        return suivre(lat, lon, {"nom": nom, "cycle_max": cycle, "culture": culture}, semis, aujourdhui, contour)["wrsi"]["valeur"]
    except Indisponible:
        return None