import ee
import pandas as pd

PROJET = "premierprojet-512908"  # ID du projet Google Cloud, pas le client ID

try:
    ee.Initialize(project=PROJET)
except Exception:
    ee.Authenticate()          # ouvre le navigateur, une seule fois
    ee.Initialize(project=PROJET)

POINT = ee.Geometry.Point([-16.07, 14.15])  # [longitude, latitude]
CHIRPS = ee.ImageCollection("UCSB-CHG/CHIRPS/DAILY").select("precipitation")


def pluies_annee(annee):
    # 2026 s'arrête au 30 novembre (date de fin exclue)
    col = CHIRPS.filterDate(f"{annee}-01-01", min(f"{annee + 1}-01-01", "2026-12-01"))

    def extraire(img):
        v = img.reduceRegion(ee.Reducer.first(), POINT, 5566).get("precipitation")
        return ee.Feature(None, {"date": img.date().format("YYYY-MM-dd"),
                                 "pluie_mm": v})

    feats = col.map(extraire).getInfo()["features"]
    return pd.Series(
        {pd.Timestamp(f["properties"]["date"]): f["properties"].get("pluie_mm")
         for f in feats},
        dtype="float64",
    )


morceaux = []
for a in range(1981, 2027):
    morceaux.append(pluies_annee(a))
    print(a, "ok")

serie = pd.concat(morceaux).sort_index()
serie.rename("pluie_mm").to_csv("pluies_kaolack_chirps.csv", index_label="date")
print(len(serie), serie.isna().sum(), serie.index.min(), serie.index.max())