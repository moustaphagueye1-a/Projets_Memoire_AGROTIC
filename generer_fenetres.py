"""Calcule les fenêtres de semis et l'épuisement du stock, et écrit le fichier lu par l'API.

À lancer depuis le dossier du projet :  python generer_fenetres.py
Lit : pluies_kaolack_chirps.csv et et0_kaolack.csv. Écrit : alerte_debut/fenetres_kaolack.json
"""
import json

import pandas as pd

from alerte_debut.config import ANNEES_ETUDE, FICHIERS
from alerte_debut.fenetre import calculer_modele


def lire(chemin, colonne):
    return pd.read_csv(chemin, index_col=0, parse_dates=True)[colonne]


if __name__ == "__main__":
    pluie = lire(FICHIERS["pluie"], "pluie_mm")
    et0 = lire(FICHIERS["et0"], "et0_mm")
    modele = calculer_modele(pluie, et0, range(ANNEES_ETUDE[0], ANNEES_ETUDE[1] + 1))
    with open(FICHIERS["fenetres"], "w", encoding="utf-8") as f:
        json.dump(modele, f, ensure_ascii=False, indent=1)
    print("Écrit :", FICHIERS["fenetres"])
    for cle, v in modele["varietes"].items():
        print(f"{v['libelle']:18s} idéale {v['ideale']}  tolérable {v['tolerable']}")
    print("Épuisement :", modele["epuisement"])