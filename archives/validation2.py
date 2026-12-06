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
    for cumul in (15, 20):
        PROFILS['t'] = {**PROFILS['anacim'], 'cumul_mm': cumul}
        for a, d in OFFICIEL.items():
            r = evaluer(p[f'{a}-05-01':f'{a}-09-30'], 't')
            ecart = (pd.Timestamp(r['debut']) - pd.Timestamp(f'{a}-{d}')).days
            lignes.append({'source': nom, 'cumul': cumul, 'annee': a, 'ecart': ecart})
del PROFILS['t']

df2 = pd.DataFrame(lignes)
print(df2.pivot_table(index=['source', 'cumul'], columns='annee', values='ecart'))
print(df2.assign(abs_ecart=df2['ecart'].abs())
      .groupby(['source', 'cumul'])['abs_ecart'].mean().round(1))

c = charger_historique(csv='pluies_kaolack_chirps.csv')
print(c['2022-05-24':'2022-05-30'])
print(c['2025-06-05':'2025-06-20'])
