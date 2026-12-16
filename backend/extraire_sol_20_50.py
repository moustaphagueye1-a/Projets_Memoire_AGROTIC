"""Couche 20-50 cm de Kaolack : iSDAsoil (Earth Engine) + Rosetta3, comme extraire_sol.py.

Même grille de 81 points, mêmes fonctions de calcul : seule la bande iSDAsoil change
(mean_20_50 au lieu de mean_0_20). Ce n'est pas la carte du CIRAD, mais la même méthode.
Écrit des fichiers à part : sols_kaolack.json (0-20 cm) n'est pas touché.

À lancer depuis le dossier backend : python extraire_sol_20_50.py
"""
import json

import numpy as np

import extraire_sol as base

BANDE = 'mean_20_50'


def lire_isdasoil_20_50(ee):
    couches = {'sable': ['sand_content'], 'limon': ['silt_content'],
               'argile': ['clay_content'], 'oc': ['carbon_organic', 'organic_carbon'],
               'densite': ['bulk_density']}
    brut = {}
    for var, noms in couches.items():
        print('iSDAsoil 20-50 cm :', var)
        res = base.echantillonner(ee, noms)
        if res is not None:
            valeurs = [res[k].get(BANDE) for k in range(len(base.POINTS))]
            if all(v is None for v in valeurs):
                raise SystemExit(f'La bande {BANDE} est absente ou vide pour {var}.')
            brut[var] = np.array([np.nan if v is None else v for v in valeurs], dtype=float)
    return brut


def main():
    ee = base.init_ee()
    df = base.ru_rosetta(base.tableau_isdasoil(lire_isdasoil_20_50(ee)))
    colonne = 'ru_rosetta_mm_m'
    print('\nRéserve utile 20-50 cm (mm par mètre) :')
    print(df[[c for c in ('ru_rosetta_mm_m', 'ru_saxton_mm_m') if c in df]].describe().round(1).to_string())
    print('\nTexture médiane 20-50 cm (%) : sable', round(float(df['sable'].median()), 1),
          '| limon', round(float(df['limon'].median()), 1),
          '| argile', round(float(df['argile'].median()), 1))
    sols = base.construire_classes(df, colonne)
    with open('sols_kaolack_20_50.json', 'w', encoding='utf-8') as f:
        json.dump({'sols': sols,
                   'methode': f'iSDAsoil 20-50 cm + Rosetta3 (méthode de Lavarenne et Leroux, 2024) '
                              f'sur {len(df)} points autour de Kaolack ; FC à -30 kPa, PWP à -1500 kPa',
                   'sources': ['iSDAsoil (Hengl et al., 2021)', 'Rosetta3 (Zhang et Schaap, 2017)',
                               'Lavarenne et Leroux (2024), EJSS 75(2)']},
                  f, ensure_ascii=False, indent=2)
    df.to_csv('sols_kaolack_20_50_points.csv', index=False)
    print('\nClasses de sols 20-50 cm :', json.dumps(sols, ensure_ascii=False, indent=2))
    print('Fichiers écrits : sols_kaolack_20_50.json et sols_kaolack_20_50_points.csv')


if __name__ == '__main__':
    main()