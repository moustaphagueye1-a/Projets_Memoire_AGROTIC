import pandas as pd
from .config import JOUR_SEC_MM, PROFILS, PROFIL_ACTIF

MESSAGES = {
    "attente": "Attendez, la saison n'a pas démarré.",
    "semis_possible": "Pluie utile tombée (à confirmer).",
    "faux_depart": "Faux départ : attendez la prochaine pluie utile.",
    "saison_confirmee": "Le début de saison est confirmé.",
}
MESSAGE_INCOMPLET = "Pluie utile tombée, mais des données de pluie manquent : début de saison non confirmé."


def _plus_longue_seche(p: pd.Series) -> int:
    sec = (p < JOUR_SEC_MM).astype(int)
    if sec.empty:
        return 0
    return int(sec.groupby((sec == 0).cumsum()).sum().max())


def _candidats(p: pd.Series, profil: dict):
    cumul = p.rolling(profil["jours_cumul"], min_periods=1).sum()
    res, dernier = [], None
    for d in cumul[cumul.round(2) > profil["cumul_mm"]].index:
        if dernier is None or (d - dernier).days > profil["jours_cumul"]:
            res.append(d)
        dernier = d
    return res


def evaluer(p: pd.Series, nom_profil: str = PROFIL_ACTIF) -> dict:
    """p : pluies journalières (mm) du 1er mai à la dernière date connue."""
    profil = PROFILS[nom_profil]
    # Calendrier complet : un jour absent reste « inconnu » (NaN), ni sec ni pluvieux
    p = p.asfreq("D")
    faux = []
    for d in _candidats(p, profil):
        suite = p[d:].iloc[1:profil["fenetre_jours"] + 1]
        if _plus_longue_seche(suite) >= profil["sequence_seche"]:
            faux.append(d.date().isoformat())
            continue
        complet = len(suite) >= profil["fenetre_jours"]
        manquants = int(suite.isna().sum())
        etat = "saison_confirmee" if complet and not manquants else "semis_possible"
        message = MESSAGE_INCOMPLET if complet and manquants else MESSAGES[etat]
        return {"etat": etat, "message": message, "debut": d.date().isoformat(),
                "faux_departs": faux, "jours_manquants": manquants}
    etat = "faux_depart" if faux else "attente"
    return {"etat": etat, "message": MESSAGES[etat],
            "debut": None, "faux_departs": faux}