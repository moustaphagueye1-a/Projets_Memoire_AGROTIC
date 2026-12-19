"""Règles de l'alerte de récolte du mil.

  1. À partir du cycle minimum de la variété (catalogue officiel), l'agriculteur vérifie si le grain
     est dur (stades laiteux, pâteux puis dur : ISRA).
  2. Grain dur : séchage sur pied de 15 à 30 jours (FAO, pratique au Sénégal).
  3. Coupe quand il ne pleut pas, puis séchage des épis 7 à 15 jours, 13 % d'humidité au plus (FAO).
"""
from datetime import date, timedelta

from .regles import _date, _fr, bilan_eau

MIL = {
    "avance_annonce_jours": 10,   # « la récolte approche » : même choix que pour l'arachide
    "sur_pied_max_jours": 30,     # FAO (Sénégal) : 15 à 30 jours de séchage sur pied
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


def evaluer_recolte_mil(semis, cycle_min, cycle_max, pluie_aujourdhui, wrsi=None, aujourdhui=None):
    semis = _date(semis)
    auj = _date(aujourdhui) if aujourdhui is not None else date.today()
    verification = semis + timedelta(days=cycle_min)
    limite = semis + timedelta(days=cycle_max + MIL["sur_pied_max_jours"])
    reste = (verification - auj).days
    connue = pluie_aujourdhui is not None
    pluie = connue and pluie_aujourdhui >= MIL["pluie_jour_mm"]

    if reste > MIL["avance_annonce_jours"]:
        statut, niveau = "croissance", "info"
        message = f"Vérification de la maturité du mil à partir du {_fr(verification)}."
    elif reste > 0:
        statut, niveau = "approche", "info"
        message = (f"La récolte approche : vérifiez si le grain est dur à partir du {_fr(verification)} "
                   f"(dans {reste} jour{'s' if reste > 1 else ''}).")
    elif auj <= limite:
        statut = "maturite"
        message = "Votre mil est peut-être mûr : écrasez quelques grains pour vérifier qu'ils sont durs."
        if pluie:
            niveau = "attention"
            message += " Il pleut aujourd'hui : ne coupez pas."
        elif not connue:
            niveau = "attention"
            message += " Vérifiez la météo avant de couper."
        else:
            niveau = "bon"
            message += " S'il est mûr et séché sur pied, vous pouvez couper un jour sans pluie."
    else:
        statut, niveau = "retard", "attention"
        message = (f"Le cycle et les 30 jours de séchage sur pied sont dépassés depuis le {_fr(limite)}. "
                   "Si le grain est dur et les épis secs, coupez au prochain jour sans pluie.")

    return {
        "culture": "mil",
        "statut": statut,
        "niveau": niveau,
        "date_maturite": verification.isoformat(),
        "jours_avant_maturite": max(0, reste),
        "jours_depuis_maturite": max(0, -reste),
        "pluie": {"annoncee": bool(pluie), "prevision_complete": connue,
                  "premier_jour_pluvieux": auj.isoformat() if pluie else None},
        "eau": bilan_eau(wrsi),
        "test_maturite": TEST,
        "regle": dict(MIL),
        "message": message,
    }
