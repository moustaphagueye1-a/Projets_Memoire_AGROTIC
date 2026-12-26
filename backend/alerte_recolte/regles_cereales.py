"""Règles de l'alerte de récolte du maïs et du sorgho.

Signes de maturité et humidité de récolte : FAO, « L'après-récolte des grains »
(https://www.fao.org/4/t0522f/T0522F02.htm) ; récolte 10 à 15 jours après la maturité physiologique.
Stockage : FAO (https://www.fao.org/4/T0522E/T0522E09.htm), maïs 13 %, sorgho 12,5 %.
L'application ne mesure pas l'humidité : elle demande à l'agriculteur de vérifier les signes.
Choix de décision sans source : annonce 10 jours avant, « retard » 30 jours après le cycle (comme le mil).
"""
from datetime import date, timedelta

from .regles import _date, _fr, bilan_eau

REGLE = {
    "avance_annonce_jours": 10,
    "retard_apres_jours": 30,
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


def evaluer_recolte_cereale(culture, semis, cycle, pluie_aujourdhui, wrsi=None, aujourdhui=None):
    c = CEREALES[culture]
    semis = _date(semis)
    auj = _date(aujourdhui) if aujourdhui is not None else date.today()
    maturite = semis + timedelta(days=cycle)
    limite = maturite + timedelta(days=REGLE["retard_apres_jours"])
    reste = (maturite - auj).days
    connue = pluie_aujourdhui is not None
    pluie = connue and pluie_aujourdhui >= REGLE["pluie_jour_mm"]

    if reste > REGLE["avance_annonce_jours"]:
        statut, niveau = "croissance", "info"
        message = f"Vérification de la maturité du {c['nom']} à partir du {_fr(maturite)}."
    elif reste > 0:
        statut, niveau = "approche", "info"
        message = f"La récolte approche : dans {reste} jour{'s' if reste > 1 else ''}, vérifiez la maturité."
    else:
        statut = "maturite" if auj <= limite else "retard"
        niveau = "bon" if statut == "maturite" else "attention"
        message = f"Vérifiez : {c['signes']}."
        if statut == "retard":
            message = f"Récolte en retard. {message}"
        if pluie:
            niveau, message = "attention", f"{message} Il pleut aujourd'hui : ne coupez pas."
        elif not connue:
            niveau, message = "attention", f"{message} Vérifiez la météo avant de couper."
        else:
            message += " Si ces signes sont là, récoltez un jour sans pluie."

    return {
        "culture": culture,
        "statut": statut,
        "niveau": niveau,
        "date_maturite": maturite.isoformat(),
        "jours_avant_maturite": max(0, reste),
        "jours_depuis_maturite": max(0, -reste),
        "pluie": {"annoncee": bool(pluie), "prevision_complete": connue,
                  "premier_jour_pluvieux": auj.isoformat() if pluie else None},
        "eau": bilan_eau(wrsi),
        "test_maturite": {
            "nom": "Signes de maturité",
            "consigne": (f"Regardez plusieurs endroits du champ : {c['signes']}. La récolte se fait en général "
                         f"10 à 15 jours après la maturité. Séchez jusqu'à {c['stockage']} d'humidité au plus "
                         "avant le stockage."),
            "seuil_pct": None,
        },
        "regle": dict(REGLE),
        "message": message,
    }
