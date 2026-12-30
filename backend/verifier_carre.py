"""Vérifie dans quel carré CHIRPS tombe le point de Nioro (ne modifie rien).

À lancer depuis backend :  python verifier_carre.py
"""
import ee
import pandas as pd

PROJET = "premierprojet-512908"
LAT, LON = 13.75, -15.80
DEMI = 0.025  # moitié d'un carré CHIRPS (0,05 degré)

try:
    ee.Initialize(project=PROJET)
except Exception:
    ee.Authenticate()
    ee.Initialize(project=PROJET)

col = (ee.ImageCollection("UCSB-CHG/CHIRPS/DAILY").select("precipitation")
       .filterDate("1981-01-01", "2026-12-01"))


def serie(lat, lon):
    lignes = col.getRegion(ee.Geometry.Point([lon, lat]), 5566).getInfo()
    t = pd.DataFrame(lignes[1:], columns=lignes[0])
    dates = pd.to_datetime(t["time"], unit="ms").dt.normalize()
    return pd.Series(t["precipitation"].astype(float).values, index=dates).sort_index()


etude = pd.read_csv("pluies_region_kaolack.csv", index_col=0, parse_dates=True)["nioro"]
essais = {"point exact (essai)": (LAT, LON),
          "carré nord-ouest": (LAT + DEMI, LON - DEMI),
          "carré nord-est": (LAT + DEMI, LON + DEMI),
          "carré sud-ouest": (LAT - DEMI, LON - DEMI),
          "carré sud-est": (LAT - DEMI, LON + DEMI)}

print("Nombre de jours différents de l'étude des quatre points :")
for nom, (lat, lon) in essais.items():
    ecart = (serie(lat, lon) - etude).abs()
    print(f"  {nom:22s} {int((ecart > 0.001).sum()):5d} jours différents sur {len(etude)}")
