"""Essai : fenêtre de semis calculée à la position d'une parcelle (ne modifie pas l'application).

À lancer depuis backend :  python essai_parcelle.py LATITUDE LONGITUDE
Exemple :                  python essai_parcelle.py 13.75 -15.80
"""
import sys
import time

import ee
import pandas as pd

from alerte_debut.config import ANNEES_ETUDE, VARIETES
from alerte_debut.fenetre import fenetres, taux_par_date

PROJET = "premierprojet-512908"


def texte(intervalles):
    return " + ".join(f"{d} au {f}" for d, f in intervalles) or "aucune"


def pluie_parcelle(lat, lon):
    """Série journalière CHIRPS à la position, en une seule demande à Earth Engine."""
    col = (ee.ImageCollection("UCSB-CHG/CHIRPS/DAILY").select("precipitation")
           .filterDate("1981-01-01", "2026-12-01"))
    lignes = col.getRegion(ee.Geometry.Point([lon, lat]), 5566).getInfo()
    table = pd.DataFrame(lignes[1:], columns=lignes[0])
    dates = pd.to_datetime(table["time"], unit="ms").dt.normalize()
    return pd.Series(table["precipitation"].astype(float).values, index=dates).sort_index()


lat, lon = float(sys.argv[1]), float(sys.argv[2])
try:
    ee.Initialize(project=PROJET)
except Exception:
    ee.Authenticate()
    ee.Initialize(project=PROJET)

debut = time.time()
pluie = pluie_parcelle(lat, lon)
t_pluie = time.time() - debut

annees = range(ANNEES_ETUDE[0], ANNEES_ETUDE[1] + 1)
print(f"Position : {lat}, {lon}")
print(f"Jours reçus : {len(pluie)} | manquants : {int(pluie.isna().sum())}\n")
debut = time.time()
for cycle in sorted({c for _, c in VARIETES.values()}):
    f = fenetres(taux_par_date(pluie, cycle, annees))
    print(f"Cycle {cycle:3d} j : idéale {texte(f['ideale'])} | tolérable {texte(f['tolerable'])}")
t_calcul = time.time() - debut

print(f"\nTemps pour recevoir la pluie : {t_pluie:.1f} secondes")
print(f"Temps de calcul            : {t_calcul:.1f} secondes")
