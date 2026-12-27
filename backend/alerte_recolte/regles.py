"""Règles de l'alerte de récolte.

Deux moments :
  1. avant la fin du cycle : « dans N jours, votre culture atteindra son cycle » (annonce 10 jours
     avant, choix de décision) ;
  2. cycle atteint (semis + cycle de la variété) : eau reçue d'après l'estimation (WRSI), jours sans
     pluie prévus, et vérification de la maturité sur le terrain.
Il n'y a ni « retard » ni « campagne terminée » : le message reste jusqu'à ce que l'agriculteur
termine sa campagne.
"""
from datetime import date, timedelta

from .config import RECOLTE

MOIS = ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août",
        "septembre", "octobre", "novembre", "décembre")

# Classes FEWS NET du WRSI : (borne haute exclue, nom)
CLASSES_WRSI = ((0.50, "échec"), (0.60, "mauvais"), (0.80, "médiocre"),
                (0.95, "moyen"), (0.99, "bon"))


def _fr(jour):
    return f"{jour.day} {MOIS[jour.month - 1]}"


def _date(valeur):
    return valeur if isinstance(valeur, date) else date.fromisoformat(valeur)


def classe_wrsi(wrsi):
    """Classe de campagne (FEWS NET) d'un WRSI entre 0 et 1."""
    for borne, nom in CLASSES_WRSI:
        if wrsi < borne:
            return nom
    return "très bon"


def bilan_eau(wrsi):
    """État de l'eau reçue pendant le cycle. wrsi=None : bilan hydrique indisponible."""
    if wrsi is None:
        return {"disponible": False, "wrsi": None, "classe": None, "suffisante": None}
    return {"disponible": True, "wrsi": round(float(wrsi), 2), "classe": classe_wrsi(wrsi),
            "suffisante": wrsi >= RECOLTE["wrsi_suffisant"]}


def controle_pluie(pluie_aujourdhui, previsions, aujourdhui, n=None):
    """Pluie sur les `n` jours (défaut : `sechage_jours`) à partir d'aujourd'hui (compris).

    previsions : jours à venir, [{"date": "AAAA-MM-JJ", "mm": ...}]. Un jour dont la pluie n'est
    pas connue n'est jamais considéré comme sec : « complet » reste False.
    « jours_secs » : jours secs connus à la suite à partir d'aujourd'hui, sur toute la prévision.
    """
    n, seuil = n or RECOLTE["sechage_jours"], RECOLTE["pluie_jour_mm"]
    par_jour = {_date(p["date"]): p["mm"] for p in previsions}
    par_jour[aujourdhui] = pluie_aujourdhui
    connus = [(d, mm) for d, mm in sorted(par_jour.items())
              if aujourdhui <= d < aujourdhui + timedelta(days=n) and mm is not None]
    pluvieux = [d for d, mm in connus if mm >= seuil]
    secs = 0
    while True:
        mm = par_jour.get(aujourdhui + timedelta(days=secs))
        if mm is None or mm >= seuil:
            break
        secs += 1
    return {"jours_connus": len(connus), "complet": len(connus) == n, "jours_secs": secs,
            "pluie_annoncee": bool(pluvieux),
            "premier_jour_pluvieux": pluvieux[0] if pluvieux else None}


def message_avant_cycle(reste, fin_cycle):
    """(statut, message) avant la fin du cycle."""
    if reste > RECOLTE["avance_annonce_jours"]:
        return "croissance", f"Votre culture atteindra son cycle le {_fr(fin_cycle)}."
    return "approche", (f"Dans {reste} jour{'s' if reste > 1 else ''}, le {_fr(fin_cycle)}, votre culture "
                        f"atteindra son cycle. Préparez-vous à vérifier sa maturité.")


def message_cycle_atteint(pluie, eau, aujourdhui, arachide=False):
    """(niveau, message) une fois le cycle atteint. pluie : résultat de controle_pluie."""
    message = "Votre culture a atteint son cycle."
    manque = eau["suffisante"] is False
    if eau["suffisante"]:
        message += " D'après notre estimation, elle a reçu assez d'eau."
    elif manque:
        message += " D'après notre estimation, elle a manqué d'eau."
        if arachide:
            message += " Cela augmente le risque d'aflatoxine : ne tardez pas."
    if pluie["pluie_annoncee"]:
        jour = pluie["premier_jour_pluvieux"]
        debut = "Il pleut aujourd'hui" if jour == aujourdhui else f"De la pluie est prévue le {_fr(jour)}"
        return "attention", f"{message} {debut} : vérifiez votre culture et attendez un temps sec."
    if not pluie["complet"]:
        return "attention", f"{message} Les prévisions sont incomplètes : vérifiez la météo avant de récolter."
    x = pluie["jours_secs"]
    message += (f" Aucune pluie n'est prévue pendant {x} jour{'s' if x > 1 else ''}. Vérifiez sur le terrain ; "
                f"si elle est mûre, récoltez dans cet intervalle.")
    return ("attention" if manque else "bon"), message


def resultat_recolte(statut, niveau, message, fin_cycle, reste, pluie, eau, test, regle):
    """Forme commune de la réponse, pour toutes les cultures."""
    premier = pluie["premier_jour_pluvieux"]
    return {
        "statut": statut,
        "niveau": niveau,
        "date_maturite": fin_cycle.isoformat(),
        "jours_avant_maturite": max(0, reste),
        "jours_depuis_maturite": max(0, -reste),
        "pluie": {"annoncee": pluie["pluie_annoncee"], "prevision_complete": pluie["complet"],
                  "premier_jour_pluvieux": premier.isoformat() if premier else None},
        "eau": eau,
        "test_maturite": test,
        "regle": regle,
        "message": message,
    }


def evaluer_recolte(semis, cycle, pluie_aujourdhui, previsions, wrsi=None, aujourdhui=None):
    """Statut de la récolte de l'arachide et message du jour.

    semis : date de semis réelle. cycle : durée de la variété (jours).
    pluie_aujourdhui : pluie du jour (mm). previsions : jours à venir (voir controle_pluie).
    wrsi : indice de satisfaction des besoins en eau de la campagne (0 à 1), ou None.
    Statuts : croissance, approche, maturite.
    """
    semis = _date(semis)
    auj = _date(aujourdhui) if aujourdhui is not None else date.today()
    fin_cycle = semis + timedelta(days=cycle)
    reste = (fin_cycle - auj).days
    eau = bilan_eau(wrsi)
    pluie = controle_pluie(pluie_aujourdhui, previsions, auj)
    if reste > 0:
        niveau = "info"
        statut, message = message_avant_cycle(reste, fin_cycle)
    else:
        statut = "maturite"
        niveau, message = message_cycle_atteint(pluie, eau, auj, arachide=True)
    regle = {k: RECOLTE[k] for k in ("sechage_jours", "pluie_jour_mm", "wrsi_suffisant",
                                     "avance_annonce_jours")}
    return resultat_recolte(statut, niveau, message, fin_cycle, reste, pluie, eau,
                            RECOLTE["test_maturite"], regle)
