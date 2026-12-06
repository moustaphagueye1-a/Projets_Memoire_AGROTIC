"""Étude : règle ANACIM contre règle avec sol, fin de saison, fenêtre de semis (Kaolack, 1984-2025).

Période 1984-2025 : NASA POWER n'a pas de rayonnement avant 1984, donc pas d'ET0 en 1981-1983.
La section 6 teste l'effet de ces trois années avec une ET0 moyenne (hypothèse).
À lancer depuis le dossier backend : python etude_sol.py
Lit : pluies_kaolack_chirps.csv (obligatoire), et si présents :
      et0_kaolack.csv (extraire_et0.py) et sols_kaolack.json (extraire_sol.py).
Écrit les tableaux dans le dossier resultats/.
"""
import os

import django
import numpy as np
import pandas as pd

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from alerte_debut.config import PROFILS
from alerte_debut.etude import charger_historique
from alerte_debut.regles import evaluer
from alerte_debut.sol import (SOLS, charger_sols, evaluer_sol, fenetre_depuis_taux,
                              fin_de_saison, taux_reussite)

ANNEES = range(1984, 2026)       # ET0 disponible à partir de 1984
CYCLES = {'cycle 90 j (Fleur 11)': 90, 'cycle 110 j (73-33)': 110}   # à confirmer avec la base ISRA
SEUILS_FENETRE = (0.7, 0.8, 0.9)
OFFICIEL = {2020: '2020-06-12', 2021: '2021-06-11', 2022: '2022-05-27',
            2023: '2023-06-18', 2025: '2025-06-13'}

os.makedirs('resultats', exist_ok=True)
pluie = charger_historique(csv='pluies_kaolack_chirps.csv')

if charger_sols():
    print('Sols : fichier sols_kaolack.json (iSDAsoil + CIRAD)')
else:
    print('Sols : valeurs de repli de la littérature (sols_kaolack.json absent)')
et0 = None
if os.path.exists('et0_kaolack.csv'):
    et0 = pd.read_csv('et0_kaolack.csv', index_col=0, parse_dates=True)['et0_mm']
    print('ET0 : série NASA POWER (et0_kaolack.csv)')
else:
    print('ET0 : valeur constante de 5 mm/jour (et0_kaolack.csv absent)')
BASE = {'et0_serie': et0}


def saison(a):
    return pluie[f'{a}-05-01':f'{a}-09-30']


def resume(nom, fonction, annees=ANNEES):
    lignes = []
    for a in annees:
        r = fonction(saison(a))
        jour = pd.Timestamp(r['debut']).day_of_year if r['debut'] else np.nan
        lignes.append({'nb_faux': len(r['faux_departs']), 'jour': jour})
    d = pd.DataFrame(lignes)
    return {'cas': nom, 'annees_avec_faux': int((d['nb_faux'] > 0).sum()),
            'total_faux': int(d['nb_faux'].sum()), 'debut_median_jour': d['jour'].median()}


# 1. Règle ANACIM contre règle avec sol ------------------------------------------------
PROFILS['p10'] = {**PROFILS['anacim'], 'cumul_mm': 15, 'sequence_seche': 10}
PROFILS['p20'] = {**PROFILS['anacim'], 'cumul_mm': 15, 'sequence_seche': 20}
lignes = [resume('ANACIM officiel (20 mm, pause 20 j)', lambda p: evaluer(p, 'anacim')),
          resume('pluie seule 15 mm, pause 20 j', lambda p: evaluer(p, 'p20')),
          resume('pluie seule 15 mm, pause 10 j', lambda p: evaluer(p, 'p10'))]
for sol in SOLS:
    for niveau in ('min', 'central', 'max'):
        lignes.append(resume(f'sol {sol}, réserve {niveau}',
                             lambda p, s=sol, n=niveau: evaluer_sol(p, s, n, **BASE)))
t1 = pd.DataFrame(lignes)
print('\n--- 1. Règle ANACIM contre règle avec sol ---')
print(t1.to_string(index=False))
t1.to_csv('resultats/1_comparaison_regles.csv', index=False)

# 2. Écart aux dates officielles de début de saison ----------------------------------
def ecart(r, a):
    if not r['debut']:
        return np.nan
    return (pd.Timestamp(r['debut']) - pd.Timestamp(OFFICIEL[a])).days


ecarts = []
for a in OFFICIEL:
    p = saison(a)
    ligne = {'annee': a, 'ANACIM 20mm/20j': ecart(evaluer(p, 'anacim'), a),
             'pluie seule 15mm/10j': ecart(evaluer(p, 'p10'), a)}
    for sol in SOLS:
        ligne[f'sol {sol}'] = ecart(evaluer_sol(p, sol, **BASE), a)
    ecarts.append(ligne)
t2 = pd.DataFrame(ecarts)
print('\n--- 2. Écart au début officiel (jours, positif = plus tard que l\'ANACIM) ---')
print(t2.to_string(index=False))
print('Écart moyen en valeur absolue :')
print(t2.drop(columns='annee').abs().mean().round(1).to_string())
t2.to_csv('resultats/2_ecart_dates_officielles.csv', index=False)
del PROFILS['p10'], PROFILS['p20']

# 3. Fin de saison ---------------------------------------------------------------------
fins = {a: fin_de_saison(pluie, a) for a in ANNEES}
t3 = pd.DataFrame({'annee': list(fins), 'fin_saison': [d.date().isoformat() if d is not None
                                                       else None for d in fins.values()]})
t3['jour_annee'] = [d.day_of_year if d is not None else np.nan for d in fins.values()]
print('\n--- 3. Fin de saison (dernière pluie avant 20 jours secs, à partir du 15 septembre) ---')
print(t3['jour_annee'].describe().round(1).to_string())
ok = t3.dropna()
pente = np.polyfit(ok['annee'], ok['jour_annee'], 1)[0] * 10
print(f'Années sans fin de saison trouvée : {int(t3["jour_annee"].isna().sum())}')
print(f'Tendance : {pente:+.1f} jours par décennie (positif = fin plus tardive)')
print('Repère : jour 273 = 30 septembre, jour 304 = 31 octobre')
t3.to_csv('resultats/3_fin_de_saison.csv', index=False)

# 4. Fenêtre de semis : taux de réussite de chaque date, par sol et par cycle -------------
print('\n--- 4. Fenêtre de semis (taux de réussite sur les années étudiées) ---')
lignes, taux_tous = [], {}
for sol in SOLS:
    taux, n_ans = taux_reussite(pluie, fins, sol, 'central', tuple(CYCLES.values()), **BASE)
    for nom_c, c in CYCLES.items():
        taux_tous[(sol, nom_c)] = taux[c]
        for seuil in SEUILS_FENETRE:
            f = fenetre_depuis_taux(taux[c], seuil)
            lignes.append({'sol': sol, 'cycle': nom_c, 'seuil_taux': seuil,
                           'ouverture': f['ouverture'], 'fermeture': f['fermeture'],
                           'meilleur_jour': f['meilleur_jour'], 'taux_max': f['taux_max']})
t4 = pd.DataFrame(lignes)
print(f'Années utilisées : {n_ans} sur {len(list(ANNEES))}')
print(t4.to_string(index=False))
t4.to_csv('resultats/4_fenetre_de_semis.csv', index=False)
pd.DataFrame({f'{s} | {c}': v for (s, c), v in taux_tous.items()}).to_csv(
    'resultats/4_taux_par_date.csv', index_label='jour')

# 5. Sensibilité aux hypothèses ----------------------------------------------------------
print('\n--- 5. Sensibilité (réserve centrale) : années avec faux départ et début médian ---')
sens = []
for sol in SOLS:
    for nom, extra in ((' kc 0,3', {'kc': 0.3}), (' kc 0,4', {'kc': 0.4}), (' kc 0,6', {'kc': 0.6}),
                       (' f_germ 0,3', {'f_germ': 0.3}), (' f_germ 0,5', {'f_germ': 0.5}),
                       (' f_germ 0,7', {'f_germ': 0.7}),
                       (' installation 10 j', {'jours_install': 10}),
                       (' installation 14 j', {'jours_install': 14}),
                       (' installation 21 j', {'jours_install': 21}),
                       (' couche 0,10 m', {'couche_m': 0.10}), (' couche 0,20 m', {'couche_m': 0.20}),
                       (' couche 0,30 m', {'couche_m': 0.30})):
        sens.append(resume(f'{sol},{nom}', lambda p, s=sol, e=extra:
                           evaluer_sol(p, s, **{**BASE, **e})))
t5 = pd.DataFrame(sens)
print(t5.to_string(index=False))
t5.to_csv('resultats/5_sensibilite.csv', index=False)

# 6. Sensibilité à l'ET0 de 1981-1983 (hypothèse : ET0 moyenne du jour, calculée sur 1984-2025)
if et0 is not None:
    print('\n--- 6. ET0 de 1981-1983 : série réelle 1984-2025 contre ET0 moyenne ajoutée ---')
    valide = et0.dropna()
    moyenne_jour = valide.groupby([valide.index.month, valide.index.day]).mean()
    jours = pd.date_range('1981-01-01', '1983-12-31')
    comble = pd.Series([moyenne_jour[(d.month, d.day)] for d in jours], index=jours)
    et0_b = pd.concat([comble, valide]).sort_index()
    sens_b = []
    for sol in SOLS:
        for nom, serie_et0, annees in (('1984-2025, ET0 réelle', et0, range(1984, 2026)),
                                       ('1981-2025, ET0 moyenne en 1981-83', et0_b, range(1981, 2026))):
            sens_b.append(resume(f'sol {sol} central, {nom}',
                                 lambda p, s=sol, e=serie_et0: evaluer_sol(p, s, 'central', et0_serie=e),
                                 annees))
    t6 = pd.DataFrame(sens_b)
    print(t6.to_string(index=False))
    t6.to_csv('resultats/6_sensibilite_et0_1981_1983.csv', index=False)

print('\nTableaux écrits dans le dossier resultats/')