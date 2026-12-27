"""Règles de l'alerte de récolte du mil.

Le cycle retenu est le cycle minimum de la variété (catalogue officiel) : à partir de là,
l'agriculteur vérifie si le grain est dur. Messages : les mêmes que pour l'arachide (regles.py).
Séchage sur pied 15 à 30 jours et des épis 7 à 15 jours : attribué à la FAO, à revérifier.
"""
from datetime import date, timedelta

from .regles import (_date, bilan_eau, controle_pluie, message_avant_cycle, message_cycle_atteint,
                     resultat_recolte)

MIL = {
    "avance_annonce_jours": 10,   # « la récolte approche » : même choix que pour l'arachide
    "sechage_jours": 1,           # la règle retenue est « couper quand il ne pleut pas »
    "pluie_jour_mm": 1,
    "wrsi_suffisant": 0.80,       # même choix de décision que pour l'arachide (classes FEWS NET)
}
TEST = {
    "nom": "Test du grain dur",
    "consigne": ("Prenez quelques épis à plusieurs endroits du champ et écrasez des grains : "
                 "liquide blanc ou pâte molle, le mil n'est pas mûr ; grain dur, il est mûr. "
                 "Laissez-le ensuite sécher sur pied 15 à 30 jours. Après la coupe, faites sécher "
                 "les épis 7 à 15 jours (13 % d'humidité au plus pour le stockage)."),
    "seuil_pct": None,
}


def evaluer_recolte_mil(semis, cycle_min, pluie_aujourdhui, previsions=(), wrsi=None, aujourdhui=None):
    semis = _date(semis)
    auj = _date(aujourdhui) if aujourdhui is not None else date.today()
    fin_cycle = semis + timedelta(days=cycle_min)
    reste = (fin_cycle - auj).days
    eau = bilan_eau(wrsi)
    pluie = controle_pluie(pluie_aujourdhui, previsions, auj, MIL["sechage_jours"])
    if reste > 0:
        niveau = "info"
        statut, message = message_avant_cycle(reste, fin_cycle)
    else:
        statut = "maturite"
        niveau, message = message_cycle_atteint(pluie, eau, auj)
    return {"culture": "mil",
            **resultat_recolte(statut, niveau, message, fin_cycle, reste, pluie, eau, TEST, dict(MIL))}
