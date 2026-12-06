"""Sols de Kaolack : cartes du CIRAD (Earth Engine) + réplication iSDAsoil / Rosetta3.

Le CIRAD (Lavarenne et Leroux, 2024, EJSS 75(2)) a produit une carte de la réserve en eau
du Sénégal à partir d'iSDAsoil et du modèle Rosetta3. Ses fichiers sont trop lourds pour être
téléchargés : le script lit les cartes du CIRAD déjà importées dans tes assets Earth Engine,
sur une grille de points autour de Kaolack, et les compare à une réplication de la méthode.

Étapes :
  1. iSDAsoil (Earth Engine) : sable, limon, argile, densité apparente et carbone organique
     à 0-20 cm, sur une grille de 625 points (25 x 25, un point par kilomètre environ).
  2. Rosetta3 (paquet rosetta-soil) : paramètres de van Genuchten, puis teneur en eau à la
     capacité au champ (-30 kPa) et au point de flétrissement (-1500 kPa), comme le CIRAD.
  3. Cartes du CIRAD lues aux mêmes points (assets ASSETS_CIRAD). Les classes de sols sont
     définies sur la réserve utile du CIRAD, et à défaut sur la réplication.
  4. Deux classes de sols (rétention faible et forte), d'après les terciles de la réserve
     utile, écrites dans sols_kaolack.json pour sol.py.

Installation : pip install rosetta-soil --default-timeout=120 (et rasterio, seulement si tu lis des fichiers du CIRAD)
À lancer depuis le dossier backend : python extraire_sol.py
"""
import glob
import json
import os

import numpy as np
import pandas as pd

PROJETS = ['memoire-516902', 'premierprojet-512908']   # projets Earth Engine essayés dans l'ordre
ASSETS_CIRAD = {
    'awc': 'projects/memoire-516902/assets/senegal_theta_a_mm_interp_0_20cm_mask',   # mm/cm
    'fc': 'projects/memoire-516902/assets/senegal_theta_fc_0_20cm_mask',              # fraction ou %vol
    'pwp': 'projects/memoire-516902/assets/senegal_theta_wp_0_20cm_mask',             # fraction ou %vol
}
UNITES_ASSETS = {'awc': 'mm/cm', 'fc': '%vol', 'pwp': '%vol'}

# Grille de points : 25 x 25 = 625 points, un point par kilomètre environ (0,01 degré),
# soit un carré d'environ 25 km de côté centré sur Kaolack.
LAT0, LON0 = 14.15, -16.07
PAS = 0.01
N_DEMI = 12
POINTS = [(LAT0 + i * PAS, LON0 + j * PAS)
          for i in range(-N_DEMI, N_DEMI + 1) for j in range(-N_DEMI, N_DEMI + 1)]

DOSSIER_CIRAD = os.path.join('donnees_sol', 'cirad')
KPA_EN_CM = 10.197            # 1 kPa = 10,197 cm d'eau
MIN_POINTS_VALIDES = 12       # en dessous, on normalise les textures (écart au CIRAD signalé)

# Fichiers de la carte du CIRAD s'ils sont présents (tableau 2 de l'article) : motif, unité.
CIRAD_FICHIERS = {
    'awc': ('theta_a_mm_interp_0_20cm', 'mm/cm'),   # réserve utile 0-20 cm, trous comblés
    'fc': ('theta_fc_0_20cm', '%vol'),               # capacité au champ à -30 kPa
    'pwp': ('theta_wp_0_20cm', '%vol'),              # point de flétrissement à -1500 kPa
    'pawc50': ('pawc_mm_0_50cm', 'mm'),              # réserve utile intégrée sur 0-50 cm
}
FACTEUR_MM_PAR_M = {'mm/cm': 100.0, '%vol': 10.0}


# ---------------------------------------------------------------- iSDAsoil
def inverse_log(x):
    """Rétro-transformation indiquée par le catalogue : exp(x/10) - 1."""
    return np.exp(np.asarray(x, dtype=float) / 10.0) - 1.0


def echantillonner(ee, noms_candidats):
    """Valeurs iSDAsoil aux points de la grille, ou None si la couche est introuvable."""
    fc = ee.FeatureCollection([
        ee.Feature(ee.Geometry.Point([lon, lat]), {'id': k})
        for k, (lat, lon) in enumerate(POINTS)])
    for nom in noms_candidats:
        try:
            img = ee.Image(f'ISDASOIL/Africa/v1/{nom}')
            res = img.reduceRegions(fc, ee.Reducer.first(), 30).getInfo()['features']
            return {f['properties']['id']: f['properties'] for f in res}
        except Exception as e:
            print('  indisponible :', nom, '->', str(e)[:90])
    return None


def init_ee():
    """Initialise Earth Engine avec le premier projet qui fonctionne."""
    import ee
    for projet in PROJETS:
        try:
            ee.Initialize(project=projet)
            print('Earth Engine initialisé avec le projet', projet)
            return ee
        except Exception:
            continue
    ee.Authenticate()
    ee.Initialize(project=PROJETS[0])
    return ee


def lire_isdasoil(ee):
    couches = {'sable': ['sand_content'], 'limon': ['silt_content'],
               'argile': ['clay_content'], 'oc': ['carbon_organic', 'organic_carbon'],
               'densite': ['bulk_density']}
    brut = {}
    for var, noms in couches.items():
        print('iSDAsoil :', var)
        res = echantillonner(ee, noms)
        if res is not None:
            brut[var] = np.array([res[k].get('mean_0_20') or np.nan
                                  for k in range(len(POINTS))], dtype=float)
    return brut


def choisir_transformation(brut):
    """Sable, limon, argile sont-ils directement des % ou à rétro-transformer ?"""
    scores = {}
    for nom, f in (('directe', lambda x: np.asarray(x, dtype=float)), ('exp', inverse_log)):
        somme = f(brut['sable']) + f(brut['limon']) + f(brut['argile'])
        scores[nom] = float(np.nanmedian(np.abs(somme - 100.0)))
    return min(scores, key=scores.get), scores


def convertir_densite(brut_densite):
    """Densité apparente en g/cm3 : le facteur n'est pas certain, on retient celui qui donne
    des valeurs plausibles (0,9 à 1,9 g/cm3 pour un sol de Kaolack)."""
    for facteur in (100.0, 10.0, 1000.0, 1.0):
        d = brut_densite / facteur
        if 0.9 <= np.nanmedian(d) <= 1.9:
            return d, facteur
    return None, None


def saxton_rawls(sable_pc, argile_pc, mo_pc):
    """Réserve utile en mm par mètre (Saxton et Rawls, 2006), pour comparaison."""
    S, C = sable_pc / 100.0, argile_pc / 100.0
    t1500 = (-0.024 * S + 0.487 * C + 0.006 * mo_pc + 0.005 * S * mo_pc
             - 0.013 * C * mo_pc + 0.068 * S * C + 0.031)
    th1500 = t1500 + (0.14 * t1500 - 0.02)
    t33 = (-0.251 * S + 0.195 * C + 0.011 * mo_pc + 0.006 * S * mo_pc
           - 0.027 * C * mo_pc + 0.452 * S * C + 0.299)
    th33 = t33 + (1.283 * t33 ** 2 - 0.374 * t33 - 0.015)
    return (th33 - th1500) * 1000.0


def tableau_isdasoil(brut):
    nom_t, scores = choisir_transformation(brut)
    print(f'Texture iSDAsoil : lecture « {nom_t} » retenue (écart à 100 % : {scores})')
    f = (lambda x: np.asarray(x, dtype=float)) if nom_t == 'directe' else inverse_log
    sable, limon, argile = f(brut['sable']), f(brut['limon']), f(brut['argile'])
    oc = inverse_log(brut['oc']) if 'oc' in brut else np.full_like(sable, np.nan)
    mo = np.where(np.isnan(oc), 0.66, oc / 10.0 * 1.724)  # g/kg (hypothèse) vers % de MO
    densite = np.full_like(sable, np.nan)
    if 'densite' in brut:
        d, facteur = convertir_densite(brut['densite'])
        if d is None:
            print('Densité apparente : valeurs non plausibles, elle est ignorée')
        else:
            densite = d
            print(f'Densité apparente : brut / {facteur:g} (médiane {np.nanmedian(d):.2f} g/cm3)')
    return pd.DataFrame({
        'lat': [p[0] for p in POINTS], 'lon': [p[1] for p in POINTS],
        'sable': sable, 'limon': limon, 'argile': argile, 'densite': densite,
        'oc_g_kg': oc, 'ru_saxton_mm_m': saxton_rawls(sable, argile, mo)})


# ------------------------------------------------- Méthode du CIRAD : Rosetta3
def _appeler_rosetta(d, colonnes):
    """Paramètres de van Genuchten par Rosetta3 ; NaN si les textures sont refusées.

    Rosetta3 n'accepte que des textures dont la somme est très proche de 100 %.
    """
    from rosetta import rosetta
    sortie = np.full((len(d), 5), np.nan)
    complet = d[colonnes].notna().all(axis=1).values
    if complet.any():
        entrees = d.loc[complet, colonnes].clip(lower=0.0).values.tolist()
        moyenne, _, _ = rosetta(3 if 'densite' in colonnes else 2, entrees)
        a = np.array(moyenne)
        tr, ts, alpha, n, ks = a[:, 0], a[:, 1], a[:, 2], a[:, 3], a[:, 4]
        m = 1.0 - 1.0 / n

        def theta(h_cm):
            return tr + (ts - tr) / (1.0 + (alpha * h_cm) ** n) ** m
        fc, pwp = theta(30 * KPA_EN_CM), theta(1500 * KPA_EN_CM)
        sortie[complet] = np.column_stack([fc, pwp, (fc - pwp) * 1000.0, ks, ts])
    return sortie


def ru_rosetta(df):
    """Réserve utile (mm/m), capacité au champ et point de flétrissement par Rosetta3.

    Reprend la méthode de Lavarenne et Leroux (2024) : FC à -30 kPa, PWP à -1500 kPa, les
    points dont la texture est refusée par Rosetta3 sont écartés (le CIRAD en écarte 67 %
    sur le pays et comble les trous par le voisin le plus proche). Si moins de
    MIN_POINTS_VALIDES points restent, les textures sont normalisées à 100 %.
    """
    d = df.copy()
    avec_densite = bool(d['densite'].notna().all())
    colonnes = ['sable', 'limon', 'argile'] + (['densite'] if avec_densite else [])
    sortie = _appeler_rosetta(d, colonnes)
    n_valides = int(np.isfinite(sortie[:, 2]).sum())
    print(f'Points acceptés par Rosetta3 (somme des textures proche de 100 %) : '
          f'{n_valides}/{len(d)}')
    if n_valides < MIN_POINTS_VALIDES:
        print('ATTENTION : trop peu de points acceptés : textures normalisées à 100 % '
              '(écart à la méthode du CIRAD)')
        somme = d['sable'] + d['limon'] + d['argile']
        for c in ('sable', 'limon', 'argile'):
            d[c] = d[c] / somme * 100.0
        sortie = _appeler_rosetta(d, colonnes)
        print(f'Après normalisation : {int(np.isfinite(sortie[:, 2]).sum())}/{len(d)}')
    d['fc_rosetta'] = sortie[:, 0]
    d['pwp_rosetta'] = sortie[:, 1]
    d['ru_rosetta_mm_m'] = sortie[:, 2]
    d['ks_cm_jour'] = sortie[:, 3]
    print('Rosetta3 :', 'texture + densité (modèle 3)' if avec_densite
          else 'texture seule (modèle 2)')
    return d


# ------------------------------------------- Fichiers du CIRAD, si disponibles
def lire_raster_aux_points(chemin):
    """Valeur (bande 1) d'un GeoTIFF aux points de la grille."""
    import rasterio
    from rasterio.warp import transform
    with rasterio.open(chemin) as src:
        xs, ys = transform('EPSG:4326', src.crs, [p[1] for p in POINTS], [p[0] for p in POINTS])
        vals = np.array([v[0] for v in src.sample(zip(xs, ys))], dtype=float)
        if src.nodata is not None:
            vals[vals == src.nodata] = np.nan
    return vals


def ru_depuis_cirad(c):
    """Réserve utile CIRAD (mm/m) à partir des colonnes awc, fc, pwp ou pawc50 d'un tableau.

    La colonne awc (réserve utile interpolée, trous comblés) est prioritaire : elle suffit
    à elle seule, même quand fc et pwp ont des pixels vides.
    """
    if 'awc' in c:
        return c['awc'] * FACTEUR_MM_PAR_M['mm/cm']
    if 'fc' in c and 'pwp' in c:
        return (c['fc'] - c['pwp']) * FACTEUR_MM_PAR_M['%vol']
    if 'pawc50' in c:
        return c['pawc50'] / 0.5
    return None


def _valeur_propriete(props):
    """Valeur d'un point : avec une seule bande, la propriété s'appelle « first », pas « v »."""
    for cle, val in props.items():
        if cle != 'id' and val is not None:
            return float(val)
    return np.nan


def lire_assets_cirad(ee):
    """Valeurs des assets du CIRAD aux points de la grille (tableau awc, fc, pwp), ou None."""
    fc = ee.FeatureCollection([
        ee.Feature(ee.Geometry.Point([lon, lat]), {'id': k})
        for k, (lat, lon) in enumerate(POINTS)])
    brut = {}
    for role, asset in ASSETS_CIRAD.items():
        try:
            img = ee.Image(asset).select(0).rename('v')
            res = img.reduceRegions(fc, ee.Reducer.first(), 30).getInfo()['features']
            v = np.array([_valeur_propriete(f['properties'])
                          for f in sorted(res, key=lambda f: f['properties']['id'])], dtype=float)
        except Exception as e:
            print(f'  asset CIRAD {role} introuvable ou illisible : {str(e)[:90]}')
            continue
        v[(v == -9999) | ((v == 0) & (role != 'awc'))] = np.nan   # absence de donnée éventuelle
        if UNITES_ASSETS[role] == '%vol' and np.isfinite(v).any() and np.nanmax(v) <= 1.0:
            v = v * 100.0
        brut[role] = v
        part = float(np.isfinite(v).mean()) * 100.0
        mediane = float(np.nanmedian(v)) if np.isfinite(v).any() else float('nan')
        print(f'  CIRAD {role} : médiane {mediane:.2f}, pixels valides {part:.0f} % '
              f'({int(np.isfinite(v).sum())}/{len(v)})')
    return pd.DataFrame(brut) if brut else None


def valeurs_cirad():
    """Valeurs de la carte du CIRAD lues dans des fichiers locaux, ou None."""
    tous = sorted(glob.glob(os.path.join(DOSSIER_CIRAD, '**', '*.tif*'), recursive=True))
    trouves = {}
    for role, (motif, _) in CIRAD_FICHIERS.items():
        for f in tous:
            if motif in os.path.basename(f).lower():
                trouves[role] = f
                break
    if not trouves:
        return None
    brut = {}
    for role, f in trouves.items():
        v = lire_raster_aux_points(f)
        if CIRAD_FICHIERS[role][1] == '%vol' and np.nanmax(v) <= 1.0:
            v = v * 100.0
        brut[role] = v
        print(f'  CIRAD (fichier) {role} : {os.path.basename(f)}')
    return pd.DataFrame(brut)


# ----------------------------------------------------------------- classes
def construire_classes(df, colonne):
    """Deux classes de sols d'après les terciles de la réserve utile `colonne` (mm/m)."""
    d = df.dropna(subset=[colonne]).copy()
    if len(d) < 9:
        raise SystemExit(f'Trop peu de points valides ({len(d)}) pour définir deux classes')
    q1, q2 = d[colonne].quantile([1 / 3, 2 / 3])
    classes = {'sableux': d[d[colonne] <= q1], 'fin': d[d[colonne] >= q2]}
    sols = {}
    for nom, c in classes.items():
        ru = c[colonne]
        sols[nom] = {
            'ru_mm_par_m': {'min': round(float(ru.quantile(0.1)), 1),
                            'central': round(float(ru.median()), 1),
                            'max': round(float(ru.quantile(0.9)), 1)},
            'points': int(len(c)),
            'texture_mediane': {k: round(float(c[k].median()), 1)
                                for k in ('sable', 'limon', 'argile') if c[k].notna().any()},
        }
    return sols


def main():
    ee = init_ee()
    print(f'Grille : {len(POINTS)} points, un tous les {PAS * 111:.1f} km environ')
    df = ru_rosetta(tableau_isdasoil(lire_isdasoil(ee)))
    print('\nCarte du CIRAD (assets Earth Engine) :')
    c = lire_assets_cirad(ee)
    if c is not None and not c.notna().any().any():
        print('ATTENTION : les assets du CIRAD sont lisibles mais sans aucune valeur aux points '
              '(zone non couverte ou pixels masqués).')
        c = None
    if c is None:
        c = valeurs_cirad()
    colonne = 'ru_rosetta_mm_m'
    source = 'iSDAsoil + Rosetta3 (méthode de Lavarenne et Leroux, 2024) appliquée à la grille'
    if c is not None:
        ru_c = ru_depuis_cirad(c)
        for col in c.columns:
            df[f'cirad_{col}'] = c[col].values
        df['ru_cirad_mm_m'] = ru_c.values
        colonne = 'ru_cirad_mm_m'
        source = 'Carte du CIRAD (Lavarenne et Leroux, 2024), lue dans Earth Engine'
        commun = df.dropna(subset=['ru_rosetta_mm_m', 'ru_cirad_mm_m'])
        print(f'\nContrôle de la réplication sur {len(commun)} points communs :')
        if len(commun) >= 5:
            print('  corrélation :', round(float(commun[['ru_rosetta_mm_m', 'ru_cirad_mm_m']]
                                                 .corr().iloc[0, 1]), 2))
            print('  écart moyen (réplication - CIRAD) :',
                  round(float((commun['ru_rosetta_mm_m'] - commun['ru_cirad_mm_m']).mean()), 1),
                  'mm/m')
    else:
        print('Carte du CIRAD non disponible : classes définies par la réplication.')
    print('\nRéserve utile 0-20 cm (mm par mètre) selon la méthode :')
    cols = [x for x in ('ru_cirad_mm_m', 'ru_rosetta_mm_m', 'ru_saxton_mm_m') if x in df]
    print(df[cols].describe().round(1).to_string())
    if 'ru_cirad_mm_m' in df and 'cirad_fc' in df and 'cirad_pwp' in df:
        alt = (df['cirad_fc'] - df['cirad_pwp']) * FACTEUR_MM_PAR_M['%vol']
        print('\nContrôle interne du CIRAD : (fc - pwp) contre réserve utile interpolée :',
              round(float(alt.median()), 1), 'contre', round(float(df['ru_cirad_mm_m'].median()), 1),
              'mm/m (médianes)')
    print('\nTexture médiane iSDAsoil (%) : sable', round(float(df['sable'].median()), 1),
          '| limon', round(float(df['limon'].median()), 1),
          '| argile', round(float(df['argile'].median()), 1))
    sols = construire_classes(df, colonne)
    n_classes = int(df[colonne].notna().sum())
    with open('sols_kaolack.json', 'w', encoding='utf-8') as f:
        json.dump({'sols': sols,
                   'methode': f'{source} ; terciles de la réserve utile sur {n_classes} points '
                              'autour de Kaolack ; FC à -30 kPa, PWP à -1500 kPa',
                   'sources': ['iSDAsoil (Hengl et al., 2021)',
                               'Rosetta3 (Zhang et Schaap, 2017)',
                               'Lavarenne et Leroux (2024), EJSS 75(2)']},
                  f, ensure_ascii=False, indent=2)
    df.to_csv('sols_kaolack_points.csv', index=False)
    print('\nClasses de sols :', json.dumps(sols, ensure_ascii=False, indent=2))
    print('Fichiers écrits : sols_kaolack.json et sols_kaolack_points.csv')


if __name__ == '__main__':
    main()