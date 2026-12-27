"""Pluie journalière CHIRPS en plusieurs points de la région de Kaolack (1981 → 30/11/2026).

À lancer depuis backend :  python extraire_chirps_region.py
Écrit : pluies_region_kaolack.csv (ne modifie pas pluies_kaolack_chirps.csv).
"""
import os

import ee
import pandas as pd

PROJET = "premierprojet-512908"
SORTIE = "pluies_region_kaolack.csv"
ACTUEL = "pluies_kaolack_chirps.csv"

# nom de colonne : (longitude, latitude)
POINTS = {
    "kaolack": (-16.07, 14.15),          # département de Kaolack (point actuel)
    "guinguineo": (-15.95, 14.267),      # département de Guinguinéo
    "nioro": (-15.80, 13.75),            # département de Nioro du Rip
    "medina_sabakh": (-15.58, 13.60),    # département de Nioro du Rip (sud-est)
}

try:
    ee.Initialize(project=PROJET)
except Exception:
    ee.Authenticate()
    ee.Initialize(project=PROJET)

CHIRPS = ee.ImageCollection("UCSB-CHG/CHIRPS/DAILY").select("precipitation")


def pluies_annee(annee):
    col = CHIRPS.filterDate(f"{annee}-01-01", min(f"{annee + 1}-01-01", "2026-12-01"))

    def extraire(img):
        valeurs = {"date": img.date().format("YYYY-MM-dd")}
        for nom, (lon, lat) in POINTS.items():
            point = ee.Geometry.Point([lon, lat])
            valeurs[nom] = img.reduceRegion(ee.Reducer.first(), point, 5566).get("precipitation")
        return ee.Feature(None, valeurs)

    feats = col.map(extraire).getInfo()["features"]
    return pd.DataFrame([f["properties"] for f in feats])


morceaux = []
for annee in range(1981, 2027):
    morceaux.append(pluies_annee(annee))
    print(annee, "ok")

table = pd.concat(morceaux)
table["date"] = pd.to_datetime(table["date"])
table = table.set_index("date").sort_index().reindex(columns=list(POINTS))
table.to_csv(SORTIE, index_label="date")

print("\nJours :", len(table), "| du", table.index.min().date(), "au", table.index.max().date())
print("Valeurs manquantes par point :")
print(table.isna().sum().to_string())

pluie_annuelle = table[table.index.year <= 2025].resample("YS").sum(min_count=1)
print("\nPluie annuelle moyenne 1981-2025 (mm) :")
print(pluie_annuelle.mean().round(0).to_string())

# Contrôle : le point de Kaolack doit redonner le fichier déjà utilisé
if os.path.exists(ACTUEL):
    ancien = pd.read_csv(ACTUEL, index_col=0, parse_dates=True)["pluie_mm"]
    ecart = (table["kaolack"] - ancien).abs().max()
    print("\nÉcart maximal avec le fichier actuel de Kaolack (mm) :", round(float(ecart), 4))
