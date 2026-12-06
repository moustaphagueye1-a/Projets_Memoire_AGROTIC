import os

import django
import pandas as pd

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from alerte_debut.config import PROFILS
from alerte_debut.etude import charger_historique
from alerte_debut.regles import evaluer

OFFICIEL = {2020: '06-12', 2021: '06-11', 2022: '05-27', 2023: '06-18', 2025: '06-13'}
SOURCES = {'chirps': 'pluies_kaolack_chirps.csv',
           'open_meteo': 'pluies_kaolack_historique.csv'}

lignes = []
for nom, csv in SOURCES.items():
    p = charger_historique(csv=csv)
    for a, d in OFFICIEL.items():
        r = evaluer(p[f'{a}-05-01':f'{a}-09-30'], 'anacim')
        ecart = (pd.Timestamp(r['debut']) - pd.Timestamp(f'{a}-{d}')).days
        lignes.append({'source': nom, 'annee': a, 'officiel': f'{a}-{d}',
                       'calcule': r['debut'], 'ecart_jours': ecart})
print(pd.DataFrame(lignes))

for nom, csv in SOURCES.items():
    p = charger_historique(csv=csv)
    for cumul in (15, 20):
        PROFILS['t'] = {**PROFILS['anacim'], 'cumul_mm': cumul}
        jours = []
        for a in range(1981, 2026):
            r = evaluer(p[f'{a}-05-01':f'{a}-09-30'], 't')
            jours.append(pd.Timestamp(r['debut']).day_of_year)
        print(nom, cumul, 'mm, début médian (jour) :', pd.Series(jours).median())
del PROFILS['t']