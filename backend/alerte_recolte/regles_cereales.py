"""Règles de l'alerte de récolte du maïs et du sorgho.

Signes de maturité et humidité de récolte : FAO, « L'après-récolte des grains »
(https://www.fao.org/4/t0522f/T0522F02.htm) ; récolte 10 à 15 jours après la maturité physiologique.
Stockage : FAO (https://www.fao.org/4/T0522E/T0522E09.htm), maïs 13 %, sorgho 12,5 %.
L'application ne mesure pas l'humidité : elle demande à l'agriculteur de vérifier les signes.
Messages : les mêmes que pour l'arachide (voir regles.py).
"""
from datetime import date, timedelta

from .regles import (_date, bilan_eau, controle_pluie, message_avant_cycle, message_cycle_atteint,
                     resultat_recolte)

REGLE = {
    "avance_annonce_jours": 10,
    "sechage_jours": 1,  # couper un jour sans pluie
    "pluie_jour_mm": 1,
    "wrsi_suffisant": 0.80,
}

CEREALES = {
    "mais": {"nom": "maïs", "signes": "rafles presque sèches, grains durs et point noir à la base du grain",
             "stockage": "13 %"},
    "sorgho": {"nom": "sorgho", "signes": "tiges et feuilles sèches, grains durs sous l'ongle",
               "stockage": "12,5 %"},
}


def evaluer_recolte_cereale(culture, semis, cycle, pluie_aujourdhui, previsions=(), wrsi=None,
                            aujourdhui=None):
    c = CEREALES[culture]
    semis = _date(semis)
    auj = _date(aujourdhui) if aujourdhui is not None else date.today()
    fin_cycle = semis + timedelta(days=cycle)
    reste = (fin_cycle - auj).days
    eau = bilan_eau(wrsi)
    pluie = controle_pluie(pluie_aujourdhui, previsions, auj, REGLE["sechage_jours"])
    if reste > 0:
        niveau = "info"
        statut, message = message_avant_cycle(reste, fin_cycle)
    else:
        statut = "maturite"
        niveau, message = message_cycle_atteint(pluie, eau, auj)
    test = {
        "nom": "Signes de maturité",
        "consigne": (f"Regardez plusieurs endroits du champ : {c['signes']}. En général, la récolte se fait "
                     f"10 à 15 jours après la maturité du grain. Séchez jusqu'à {c['stockage']} d'humidité "
                     "au plus avant le stockage."),
        "seuil_pct": None,
    }
    return {"culture": culture,
            **resultat_recolte(statut, niveau, message, fin_cycle, reste, pluie, eau, test, dict(REGLE))}
