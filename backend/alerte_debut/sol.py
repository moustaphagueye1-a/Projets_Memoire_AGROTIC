"""Moteur de l'étude : faux départ avec le sol, fin de saison, taux de réussite des semis.

Principe : une pluie n'est un vrai départ que si l'eau qui reste dans le sol permet la
germination, puis tient jusqu'à l'installation de la plantule. Les valeurs marquées
« hypothèse » sont à sourcer et sont testées en sensibilité dans etude_sol.py.
"""
import json
import os

import numpy as np
import pandas as pd

# Valeurs de repli (littérature du bassin arachidier + pédotransfert de Saxton et Rawls).
# Si le fichier produit par extraire_sol.py existe, il les remplace (voir charger_sols).
SOLS = {
    'sableux': {'ru_mm_par_m': {'min': 41, 'central': 45, 'max': 61}},
    'fin': {'ru_mm_par_m': {'min': 102, 'central': 118, 'max': 134}},
}
CHEMIN_SOLS = 'sols_kaolack.json'

PARAMS = {
    'cumul_mm': 15,        # déclencheur de pluie (calibré sur 5 dates officielles, à confirmer)
    'jours_cumul': 3,      # le cumul porte sur 1 à 3 jours (règle du GTP)
    'couche_m': 0.30,      # épaisseur de la couche de semis (à justifier)
    'kc': 0.4,             # coefficient cultural du stade initial (à lire dans FAO-56)
    'et0_mm_j': 5.0,       # ET0 constante, utilisée seulement si aucune série n'est fournie
    'et0_serie': None,     # série d'ET0 journalière (extraire_et0.py)
    'f_germ': 0.5,         # part de la réserve utile nécessaire à la germination (hypothèse)
    'jours_install': 14,   # durée d'installation de la plantule (hypothèse)
    'ruissellement': 0.0,  # part de la pluie perdue par ruissellement (hypothèse)
}


def charger_sols(chemin=CHEMIN_SOLS):
    """Remplace SOLS par le fichier de extraire_sol.py s'il existe. Retourne True si chargé."""
    if os.path.exists(chemin):
        with open(chemin, encoding='utf-8') as f:
            donnees = json.load(f)
        SOLS.clear()
        SOLS.update(donnees['sols'])
        return True
    return False


def _exiger_complet(serie, nom):
    """Refuse une série avec des jours manquants : jamais de remplissage silencieux."""
    manque = serie[serie.isna()]
    if not manque.empty:
        raise ValueError(
            f"{nom} manquante pour {len(manque)} jour(s), du {manque.index[0].date()} "
            f"au {manque.index[-1].date()}. Fournir une série complète ou restreindre "
            f"la période (NASA POWER n'a pas de rayonnement avant 1984).")


def _perte(pluie, P):
    """Évapotranspiration de la culture (mm/jour) : Kc x ET0, série ou valeur fixe."""
    if P.get('et0_serie') is not None:
        et0 = P['et0_serie'].reindex(pluie.index)
        _exiger_complet(et0, 'ET0')
        return P['kc'] * et0
    return P['kc'] * P['et0_mm_j']


def simuler_stock(pluie, taw, perte, ruissellement=0.0, stock0=0.0):
    """Stock d'eau disponible (mm) en fin de journée, entre 0 et taw.

    perte : évapotranspiration de la culture (mm/jour), nombre ou série.
    L'excédent au-dessus de taw est perdu par drainage.
    """
    if not isinstance(perte, pd.Series):
        perte = pd.Series(float(perte), index=pluie.index)
    perte = perte.reindex(pluie.index)
    _exiger_complet(perte, 'La perte (Kc x ET0)')
    s, sortie = stock0, []
    for p, e in zip(pluie.values, perte.values):
        s = min(taw, max(0.0, s + p * (1.0 - ruissellement) - e))
        sortie.append(s)
    return pd.Series(sortie, index=pluie.index)


def candidats(pluie, cumul_mm, jours_cumul):
    """Jours où le cumul glissant atteint le seuil ; un épisode compte une fois."""
    cumul = pluie.rolling(jours_cumul, min_periods=1).sum()
    res, dernier = [], None
    for d in cumul[cumul >= cumul_mm].index:
        if dernier is None or (d - dernier).days > jours_cumul:
            res.append(d)
        dernier = d
    return res


def evaluer_sol(pluie, sol='sableux', niveau='central', **surcharge):
    """Détecte faux départs et début de saison pour un sol donné.

    pluie : série de pluies journalières (mm), du 1er mai à la dernière date connue.
    Retourne un dictionnaire : état, début, faux départs, stock et autonomie.
    """
    P = {**PARAMS, **surcharge}
    taw = SOLS[sol]['ru_mm_par_m'][niveau] * P['couche_m']
    perte = _perte(pluie, P)
    stock = simuler_stock(pluie, taw, perte, P['ruissellement'])
    seuil_germ = P['f_germ'] * taw
    perte_moy = float(perte.mean()) if isinstance(perte, pd.Series) else float(perte)

    faux = []
    for d in candidats(pluie, P['cumul_mm'], P['jours_cumul']):
        # Le sol peut mettre un ou deux jours à atteindre l'humidité de germination
        # pendant l'épisode de pluie : on cherche le premier jour qui la dépasse.
        fenetre = stock[d:].iloc[:P['jours_cumul'] + 1]
        prets = fenetre[fenetre >= seuil_germ]
        if prets.empty:
            continue                       # pluie trop faible pour germer sur ce sol
        j0 = prets.index[0]
        suite = stock[j0:].iloc[1:P['jours_install'] + 1]
        if (suite <= 1e-9).any():          # eau épuisée avant l'installation
            faux.append(j0.date().isoformat())
            continue
        complet = len(suite) >= P['jours_install']
        return {
            'etat': 'depart_confirme' if complet else 'semis_possible',
            'debut': j0.date().isoformat(),
            'faux_departs': faux,
            'stock_mm': round(float(stock.iloc[-1]), 1),
            'taw_mm': round(taw, 1),
            'autonomie_jours': round(float(stock.iloc[-1]) / perte_moy, 1),
        }
    return {
        'etat': 'faux_depart' if faux else 'attente',
        'debut': None,
        'faux_departs': faux,
        'stock_mm': round(float(stock.iloc[-1]), 1),
        'taw_mm': round(taw, 1),
        'autonomie_jours': round(float(stock.iloc[-1]) / perte_moy, 1),
    }


def fin_de_saison(pluie, annee, debut='09-15', seuil=1.0, pause=20):
    """Date de la dernière pluie (>= seuil) avant la première pause sèche de `pause` jours
    qui se poursuit au-delà de `debut` (définition du GTP/ANACIM telle qu'écrite dans la
    spécification, à vérifier à la source). Retourne un Timestamp ou None."""
    s = pluie[f'{annee}-05-01':f'{annee}-12-31']
    sec = (s < seuil).astype(int)
    serie_seche = sec.groupby((sec == 0).cumsum()).cumsum()   # jours secs consécutifs
    t0 = pd.Timestamp(f'{annee}-{debut}')
    fins = serie_seche[(serie_seche >= pause) & (serie_seche.index >= t0)]
    if fins.empty:
        return None
    debut_pause = fins.index[0] - pd.Timedelta(days=pause - 1)
    avant = s[:debut_pause - pd.Timedelta(days=1)]
    pluvieux = avant[avant >= seuil]
    return pluvieux.index[-1] if not pluvieux.empty else None


def taux_reussite(pluie, fins_saison, sol, niveau='central', cycles=(90,),
                  debut_semis='06-01', fin_semis='08-31', **surcharge):
    """Part des années où un semis à chaque date aurait réussi.

    Un semis à la date d réussit si : (a) le sol est assez humide pour germer ce jour-là,
    (b) l'eau ne s'épuise pas pendant l'installation, (c) le cycle de la variété se
    termine avant la fin de saison de cette année-là.
    fins_saison : dictionnaire {année: Timestamp ou None}.
    Retourne un DataFrame (index = jour MM-JJ, colonnes = cycles) et le nombre d'années.
    """
    P = {**PARAMS, **surcharge}
    taw = SOLS[sol]['ru_mm_par_m'][niveau] * P['couche_m']
    seuil_germ = P['f_germ'] * taw
    resultats, nb_annees = {}, 0
    for a, fin in sorted(fins_saison.items()):
        if fin is None:
            continue
        nb_annees += 1
        p = pluie[f'{a}-05-01':f'{a}-12-31']
        stock = simuler_stock(p, taw, _perte(p, P), P['ruissellement'])
        for d in pd.date_range(f'{a}-{debut_semis}', f'{a}-{fin_semis}'):
            germe = stock[d] >= seuil_germ
            suite = stock[d:].iloc[1:P['jours_install'] + 1]
            tient = not (suite <= 1e-9).any()
            for c in cycles:
                ok = bool(germe and tient and (d + pd.Timedelta(days=c) <= fin))
                resultats.setdefault((d.strftime('%m-%d'), c), []).append(ok)
    tableau = {}
    for (jour, c), oks in resultats.items():
        tableau.setdefault(c, {})[jour] = float(np.mean(oks))
    return pd.DataFrame(tableau).sort_index(), nb_annees


def fenetre_depuis_taux(taux, seuil=0.8):
    """Premier jour, dernier jour et meilleur jour où le taux de réussite atteint le seuil."""
    bons = taux[taux >= seuil]
    if bons.empty:
        return {'ouverture': None, 'fermeture': None, 'meilleur_jour': taux.idxmax(),
                'taux_max': round(float(taux.max()), 2)}
    return {'ouverture': bons.index[0], 'fermeture': bons.index[-1],
            'meilleur_jour': taux.idxmax(), 'taux_max': round(float(taux.max()), 2)}