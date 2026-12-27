"""Fenêtre de semis calculée à la position de la parcelle.

Même règle que l'étude de Kaolack (fenetre.py), appliquée aux pluies CHIRPS du carré (0,05 degré, environ 5 km)
où se trouve la parcelle. Le résultat est gardé 30 jours pour toutes les parcelles du même carré.
Si Earth Engine ne répond pas : l'étude de Kaolack près de Kaolack, sinon aucune date (comme avant).
"""
import logging
import math
import threading
from collections import defaultdict

import pandas as pd
from django.conf import settings
from django.core.cache import cache

from .config import ANNEES_ETUDE, KAOLACK
from .conseil import etude
from .fenetre import dates_semis, fenetres, taux_par_date
from .zone import _earth_engine, distance_km

log = logging.getLogger(__name__)

RAYON_KAOLACK_KM = 30    # l'étude enregistrée de Kaolack (secours)
# Choix (non issu d'une source) : rayon autour de Kaolack qui couvre les trois départements de la région.
RAYON_PARCELLE_KM = 100
CARRE = 0.05             # taille d'un carré CHIRPS, en degrés
_VERROUS = defaultdict(threading.Lock)  # un seul téléchargement à la fois par carré


def carre(lat, lon):
    """(ligne, colonne) du carré CHIRPS qui contient la position."""
    return math.floor(round(lat / CARRE, 6)), math.floor(round(lon / CARRE, 6))


def pluies_chirps(lat, lon):
    """Pluie journalière CHIRPS à la position, sur les années étudiées (jusqu'au 30 novembre)."""
    ee = _earth_engine()
    col = (ee.ImageCollection("UCSB-CHG/CHIRPS/DAILY").select("precipitation")
           .filterDate(f"{ANNEES_ETUDE[0]}-01-01", f"{ANNEES_ETUDE[1]}-12-01"))
    lignes = col.getRegion(ee.Geometry.Point([lon, lat]), 5566).getInfo()
    table = pd.DataFrame(lignes[1:], columns=lignes[0])
    dates = pd.to_datetime(table["time"], unit="ms").dt.normalize()
    return pd.Series(table["precipitation"].astype(float).values, index=dates).sort_index()


def calculer(pluie):
    """Fenêtres et scores de chaque cycle, au même format que fenetres_par_cycle.json."""
    annees = range(ANNEES_ETUDE[0], ANNEES_ETUDE[1] + 1)
    dates = dates_semis()
    par_cycle = {}
    for cycle in etude()["par_cycle"]:  # les mêmes cycles que l'étude enregistrée
        taux = taux_par_date(pluie, int(cycle), annees, dates)
        par_cycle[cycle] = {**fenetres(taux), "taux": {d: round(float(t) * 100, 1) for d, t in taux.items()}}
    return {"annees": list(ANNEES_ETUDE), "par_cycle": par_cycle}


def _modele_du_carre(lat, lon):
    """Modèle du carré de la parcelle, ou None si les pluies sont indisponibles."""
    i, j = carre(lat, lon)
    cle = f"fenetre_parcelle_{i}_{j}_{ANNEES_ETUDE[1]}"
    with _VERROUS[cle]:
        modele = cache.get(cle)
        if modele is None:
            try:
                # centre du carré : toutes ses parcelles lisent la même valeur
                modele = calculer(pluies_chirps((i + 0.5) * CARRE, (j + 0.5) * CARRE))
                cache.set(cle, modele, 30 * 24 * 3600)
            except Exception as erreur:
                log.warning("Fenêtre à la parcelle indisponible : %s", erreur)
                modele = False  # on ne réessaie pas avant 5 minutes
                cache.set(cle, modele, 5 * 60)
    return modele or None


def modele_pour(lat, lon):
    """(modèle, origine) : origine vaut "parcelle", "kaolack" (secours) ou None (pas de date ici)."""
    km = distance_km(lat, lon, KAOLACK["lat"], KAOLACK["lon"])
    if settings.FENETRE_PARCELLE and km <= RAYON_PARCELLE_KM:
        modele = _modele_du_carre(lat, lon)
        if modele:
            return modele, "parcelle"
    if km <= RAYON_KAOLACK_KM:
        return etude(), "kaolack"
    return None, None
