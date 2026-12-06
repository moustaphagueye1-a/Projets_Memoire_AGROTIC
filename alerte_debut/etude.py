import os

import pandas as pd

from .config import PROFILS, SAISON
from .regles import evaluer
from .sources import pluies_historique


def charger_historique(debut_an=1981, fin_an=2025,
                       csv="pluies_kaolack_historique.csv") -> pd.Series:
    if os.path.exists(csv):
        return pd.read_csv(csv, index_col=0, parse_dates=True)["pluie_mm"]
    s = pluies_historique(f"{debut_an}-01-01", f"{fin_an}-12-31")
    s.rename("pluie_mm").to_csv(csv, index_label="date")
    return s


def lancer_etude(debut_an=1981, fin_an=2025,
                 csv="pluies_kaolack_historique.csv") -> pd.DataFrame:
    pluie = charger_historique(debut_an, fin_an, csv)
    lignes = []
    for nom in PROFILS:
        for a in range(debut_an, fin_an + 1):
            p = pluie[f"{a}-{SAISON['debut_recherche']}":f"{a}-{SAISON['fin_recherche']}"]
            r = evaluer(p, nom)
            lignes.append({"profil": nom, "annee": a, "etat": r["etat"],
                           "debut": r["debut"],
                           "nb_faux_departs": len(r["faux_departs"])})
    return pd.DataFrame(lignes)