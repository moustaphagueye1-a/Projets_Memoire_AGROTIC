import os

import django
import pandas as pd

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from alerte_debut.config import PROFILS
from alerte_debut.etude import charger_historique
from alerte_debut.regles import evaluer

pluie = charger_historique(csv="pluies_kaolack_historique.csv")
lignes = []
for seq in [5, 7, 8, 10, 12, 14, 17, 20]:
    PROFILS["test"] = {**PROFILS["anacim"], "sequence_seche": seq}
    for a in range(1981, 2026):
        r = evaluer(pluie[f"{a}-05-01":f"{a}-09-30"], "test")
        lignes.append({"seq": seq, "annee": a,
                       "nb_faux": len(r["faux_departs"]), "debut": r["debut"]})
del PROFILS["test"]

s = pd.DataFrame(lignes)
s["debut"] = pd.to_datetime(s["debut"])
s["jour"] = s["debut"].dt.dayofyear
print(s.groupby("seq").agg(
    annees_avec_faux=("nb_faux", lambda x: (x > 0).sum()),
    total_faux=("nb_faux", "sum"),
    debut_median=("jour", "median"),
))
for seq in [8, 10]:
    PROFILS["test"] = {**PROFILS["anacim"], "sequence_seche": seq}
    print(f"--- pause sèche de {seq} jours ---")
    for a in range(1981, 2026):
        r = evaluer(pluie[f"{a}-05-01":f"{a}-09-30"], "test")
        if r["faux_departs"]:
            print(a, "faux départs :", r["faux_departs"], "-> début :", r["debut"])
del PROFILS["test"]