"""Compare les fenêtres de semis des points de la région (ne modifie pas l'application).

À lancer depuis backend :  python comparer_fenetres_region.py
Lit : pluies_region_kaolack.csv. Écrit : fenetres_region.csv.
"""
import numpy as np
import pandas as pd

from alerte_debut.config import ANNEES_ETUDE, VARIETES
from alerte_debut.fenetre import fenetres, fin_de_saison, taux_par_date

pluies = pd.read_csv("pluies_region_kaolack.csv", index_col=0, parse_dates=True)
annees = range(ANNEES_ETUDE[0], ANNEES_ETUDE[1] + 1)
cycles = sorted({cycle for _, cycle in VARIETES.values()})


def texte(intervalles):
    return " + ".join(f"{d} au {f}" for d, f in intervalles) or "aucune"


print(f"Saisons étudiées : {annees[0]} à {annees[-1]} ({len(annees)})")
print("Dates au format MM-JJ\n")

print("Fin de saison médiane (dernière pluie) :")
for point in pluies.columns:
    jours = [(fin_de_saison(pluies[point], a) - pd.Timestamp(f"{a}-05-01")).days for a in annees]
    date = pd.Timestamp("2001-05-01") + pd.Timedelta(days=int(np.median(jours)))
    print(f"  {point:14s} {date:%m-%d}")

lignes = []
for cycle in cycles:
    print(f"\nCycle {cycle} jours")
    for point in pluies.columns:
        f = fenetres(taux_par_date(pluies[point], cycle, annees))
        ideale, tolerable = texte(f["ideale"]), texte(f["tolerable"])
        print(f"  {point:14s} idéale {ideale} | tolérable {tolerable}")
        lignes.append({"point": point, "cycle_jours": cycle,
                       "ideale": ideale, "tolerable": tolerable})

pd.DataFrame(lignes).to_csv("fenetres_region.csv", index=False)
print("\nÉcrit : fenetres_region.csv")
