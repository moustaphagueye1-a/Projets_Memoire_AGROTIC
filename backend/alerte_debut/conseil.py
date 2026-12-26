"""Conseil de semis : état de l'année en cours (regles.py) + score de la date (étude sur les années passées).

Le module ne dépend pas de Django.
"""
import json
from functools import lru_cache
from pathlib import Path

from .fenetre import classer_date

FICHIER = Path(__file__).resolve().parent.parent / "exploitation" / "fenetres_par_cycle.json"

SUITE = {"semis_possible": " À confirmer : surveillez la pluie pendant 30 jours.", "saison_confirmee": ""}


@lru_cache(maxsize=1)
def etude():
    return json.loads(FICHIER.read_text(encoding="utf-8"))


def conseiller(etat, cycle, jour, modele=None, jours_manquants=0):
    """etat : état renvoyé par evaluer() ; cycle : jours ; jour : "MM-JJ" du semis envisagé.

    Retourne None hors saison ou si le cycle n'est pas dans l'étude."""
    par_cycle = (modele or etude())["par_cycle"].get(str(cycle))
    if etat == "hors_saison" or par_cycle is None:
        return None
    fins = [fin for _, fin in par_cycle["ideale"] + par_cycle["tolerable"]]
    res = {"cycle": cycle, "score": None, "dernier_semis": max(fins) if fins else None}
    if etat == "attente":
        return {**res, "code": "attendre", "message": "Attendez une pluie de plus de 20 mm."}
    if etat == "faux_depart":
        return {**res, "code": "faux_depart",
                "message": "Faux départ : attendez la prochaine pluie de plus de 20 mm."}
    score = par_cycle["taux"].get(jour)
    if score is None:
        return None
    classe = classer_date(score / 100)
    if classe == "non_conseille":
        return {**res, "score": score, "code": "trop_tard",
                "message": f"Il est trop tard pour un cycle de {cycle} jours : choisissez une variété plus courte."}
    texte = "Semez : date idéale." if classe == "ideale" else "Vous pouvez semer."
    suite = SUITE[etat]
    if etat == "semis_possible" and jours_manquants:
        suite = " À confirmer : des données de pluie manquent, vérifiez au champ."
    return {**res, "score": score, "code": classe, "message": texte + suite}
