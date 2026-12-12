"""Fenêtre de semis de l'arachide à Kaolack : faux départ ANACIM + fermeture du semis.

Un semis à la date D, l'année A, réussit si :
  1. il n'y a pas de faux départ : aucune pause de 20 jours secs ou plus dans les 30 jours après D ;
  2. le cycle finit avant la fin de saison : D + cycle <= fin de saison de l'année A.
Le taux de réussite d'une date est la part des années où le semis réussit.

Le module ne dépend pas de Django : seulement de pandas, numpy et alerte_debut.config.
Toutes les dates « jour-mois » sont des textes "MM-JJ".
"""
import numpy as np
import pandas as pd

from .config import (ANNEES_ETUDE, DATES_SEMIS, FAUX_DEPART, FIN_SAISON, JOUR_SEC_MM,
                     SEUILS_CONSEIL, STOCK, VARIETES)

DEBUT_ANNEE = "05-01"   # début de la série journalière utilisée (début de recherche)
FIN_ANNEE = "12-31"
ANNEE_REF = 2001        # année non bissextile servant seulement à écrire des dates "MM-JJ"


# ---------------------------------------------------------------------------
# Outils
# ---------------------------------------------------------------------------
def _serie_annee(serie, annee, nom):
    """Extrait du 1er mai au 31 décembre et refuse toute série incomplète."""
    s = serie[f"{annee}-{DEBUT_ANNEE}":f"{annee}-{FIN_ANNEE}"]
    attendu = pd.date_range(f"{annee}-{DEBUT_ANNEE}", f"{annee}-{FIN_ANNEE}", freq="D")
    if len(s) != len(attendu) or not s.index.equals(attendu):
        raise ValueError(f"{nom} : série incomplète pour {annee} (jours manquants entre "
                         f"le {DEBUT_ANNEE} et le {FIN_ANNEE}).")
    if s.isna().any():
        premier = s[s.isna()].index[0].date()
        raise ValueError(f"{nom} manquante en {annee} (à partir du {premier}).")
    return s


def _debuts_de_pause(secs, pause):
    """out[i] est vrai si les `pause` jours à partir de i sont tous secs."""
    n = len(secs)
    out = np.zeros(n, dtype=bool)
    if n >= pause:
        c = np.concatenate(([0], np.cumsum(secs)))
        out[: n - pause + 1] = (c[pause:] - c[: n - pause + 1]) == pause
    return out


def _mmjj(offset):
    """Décalage en jours depuis le 1er mai -> "MM-JJ" (année de référence)."""
    return (pd.Timestamp(f"{ANNEE_REF}-{DEBUT_ANNEE}") + pd.Timedelta(days=int(offset))).strftime("%m-%d")


def dates_semis():
    """Liste des dates de semis testées, "MM-JJ", du début à la fin de DATES_SEMIS."""
    d0, d1 = DATES_SEMIS
    return list(pd.date_range(f"{ANNEE_REF}-{d0}", f"{ANNEE_REF}-{d1}").strftime("%m-%d"))


def _decalage(mmjj):
    return (pd.Timestamp(f"{ANNEE_REF}-{mmjj}") - pd.Timestamp(f"{ANNEE_REF}-{DEBUT_ANNEE}")).days


# ---------------------------------------------------------------------------
# Fin de saison
# ---------------------------------------------------------------------------
def fin_de_saison(pluie, annee):
    """Date de la dernière pluie (>= 1 mm) avant la première pause de 20 jours secs
    qui commence à partir du 15 septembre (GTP/ANACIM 2024, p. 16).
    Retourne un Timestamp. Lève ValueError si aucune fin n'est trouvée avant le 31 décembre."""
    s = _serie_annee(pluie, annee, "Pluie")
    secs = (s < JOUR_SEC_MM).to_numpy()
    pauses = _debuts_de_pause(secs, FIN_SAISON["pause_jours"])
    debut = (pd.Timestamp(f"{annee}-{FIN_SAISON['debut']}") - s.index[0]).days
    candidats = np.flatnonzero(pauses[debut:])
    if len(candidats) == 0:
        raise ValueError(f"Aucune fin de saison trouvée en {annee} (pas de pause de "
                         f"{FIN_SAISON['pause_jours']} jours après le {FIN_SAISON['debut']}).")
    debut_pause = debut + int(candidats[0])
    pluvieux = np.flatnonzero(~secs[:debut_pause])
    if len(pluvieux) == 0:
        raise ValueError(f"Aucune pluie de {JOUR_SEC_MM} mm ou plus avant la pause en {annee}.")
    return s.index[int(pluvieux[-1])]


# ---------------------------------------------------------------------------
# Réussite d'un semis et taux par date
# ---------------------------------------------------------------------------
def reussites_annee(pluie, annee, cycle, dates=None):
    """Tableau de booléens : le semis réussit-il à chaque date de `dates` ("MM-JJ") ?"""
    dates = dates or dates_semis()
    s = _serie_annee(pluie, annee, "Pluie")
    secs = (s < JOUR_SEC_MM).to_numpy()
    pauses = _debuts_de_pause(secs, FAUX_DEPART["pause_jours"])
    fin = (fin_de_saison(pluie, annee) - s.index[0]).days
    # une pause de P jours tient dans les F jours qui suivent D si elle débute entre D+1 et D+F-P+1
    marge = FAUX_DEPART["fenetre_jours"] - FAUX_DEPART["pause_jours"] + 1
    res = []
    for mmjj in dates:
        j = _decalage(mmjj)
        faux_depart = bool(pauses[j + 1: j + 1 + marge].any())
        res.append((not faux_depart) and (j + cycle <= fin))
    return np.array(res, dtype=bool)


def taux_par_date(pluie, cycle, annees=None, dates=None):
    """Taux de réussite (0 à 1) de chaque date de semis, sur les années données."""
    annees = list(annees or range(ANNEES_ETUDE[0], ANNEES_ETUDE[1] + 1))
    dates = dates or dates_semis()
    m = np.array([reussites_annee(pluie, a, cycle, dates) for a in annees])
    return pd.Series(m.mean(axis=0), index=dates)


# ---------------------------------------------------------------------------
# Classement : idéale / tolérable / non conseillé
# ---------------------------------------------------------------------------
def classer_date(taux):
    """Classe d'une date selon son taux de réussite."""
    if taux >= SEUILS_CONSEIL["ideale"]:
        return "ideale"
    if taux >= SEUILS_CONSEIL["tolerable"]:
        return "tolerable"
    return "non_conseille"


def _intervalles(masque, dates):
    """Regroupe les dates consécutives vraies en intervalles [début, fin] ("MM-JJ")."""
    res, debut = [], None
    for i, ok in enumerate(masque):
        if ok and debut is None:
            debut = i
        if debut is not None and (not ok or i == len(masque) - 1):
            fin = i if ok else i - 1
            res.append([dates[debut], dates[fin]])
            debut = None
    return res


def fenetres(taux):
    """Intervalles idéaux et tolérables d'une série de taux indexée par "MM-JJ"."""
    dates = list(taux.index)
    classes = [classer_date(t) for t in taux.to_numpy()]
    return {
        "ideale": _intervalles([c == "ideale" for c in classes], dates),
        "tolerable": _intervalles([c == "tolerable" for c in classes], dates),
    }


# ---------------------------------------------------------------------------
# Date d'épuisement du stock d'eau (information)
# ---------------------------------------------------------------------------
def date_epuisement(pluie, et0, annee, ru_mm_par_m, kc_fin=None):
    """Premier jour après la fin de saison où le stock d'eau du sol est nul.

    Stock = min(réserve, max(0, stock de la veille + pluie - Kc x ET0)), départ nul le 1er mai,
    ruissellement nul. Kc = Kc initial jusqu'à la fin de saison, puis Kc de fin de cycle.
    Si le stock n'est jamais nul avant le 31 décembre, retourne le 31 décembre."""
    kc_fin = STOCK["kc_fin"] if kc_fin is None else kc_fin
    p = _serie_annee(pluie, annee, "Pluie")
    e = _serie_annee(et0, annee, "ET0")
    fin = (fin_de_saison(pluie, annee) - p.index[0]).days
    taw = ru_mm_par_m * STOCK["couche_m"]
    s = STOCK["stock_initial_mm"]
    pv, ev = p.to_numpy(), e.to_numpy()
    for t in range(len(pv)):
        kc = STOCK["kc_ini"] if t <= fin else kc_fin
        s = min(taw, max(0.0, s + pv[t] - kc * ev[t]))
        if t > fin and s <= 1e-9:
            return p.index[t]
    return p.index[-1]


def resume_epuisement(pluie, et0, annees=None, kc_fin=None):
    """Par sol : médiane et plage (10 % à 90 %) de la date d'épuisement, et délai après la
    fin de saison (jours), sur les années données."""
    annees = list(annees or range(ANNEES_ETUDE[0], ANNEES_ETUDE[1] + 1))
    fins = {a: (fin_de_saison(pluie, a) - pd.Timestamp(f"{a}-{DEBUT_ANNEE}")).days for a in annees}
    res = {}
    for sol, ru in STOCK["ru_mm_par_m"].items():
        offs = np.array([(date_epuisement(pluie, et0, a, ru, kc_fin)
                          - pd.Timestamp(f"{a}-{DEBUT_ANNEE}")).days for a in annees])
        delais = offs - np.array([fins[a] for a in annees])
        res[sol] = {
            "mediane": _mmjj(np.median(offs)),
            "p10": _mmjj(np.percentile(offs, 10)),
            "p90": _mmjj(np.percentile(offs, 90)),
            "delai_median_jours": float(np.median(delais)),
        }
    return res


# ---------------------------------------------------------------------------
# Assemblage : tout ce que l'API publie
# ---------------------------------------------------------------------------
def calculer_modele(pluie, et0, annees=None):
    """Calcule les fenêtres de chaque variété et l'épuisement du stock (dictionnaire JSON)."""
    annees = list(annees or range(ANNEES_ETUDE[0], ANNEES_ETUDE[1] + 1))
    dates = dates_semis()
    varietes = {}
    for cle, (libelle, cycle) in VARIETES.items():
        taux = taux_par_date(pluie, cycle, annees, dates)
        varietes[cle] = {
            "libelle": libelle,
            "cycle_jours": cycle,
            **fenetres(taux),
            "taux": {d: round(float(t) * 100, 1) for d, t in taux.items()},
        }
    fins = [fin_de_saison(pluie, a) for a in annees]
    return {
        "meta": {
            "annees": [annees[0], annees[-1]],
            "nb_annees": len(annees),
            "seuils_conseil": SEUILS_CONSEIL,
            "kc_fin": STOCK["kc_fin"],
            "fin_saison_mediane": _mmjj(np.median(
                [(f - pd.Timestamp(f"{f.year}-{DEBUT_ANNEE}")).days for f in fins])),
        },
        "varietes": varietes,
        "epuisement": resume_epuisement(pluie, et0, annees),
    }