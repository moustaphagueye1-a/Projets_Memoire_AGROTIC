"""Règles de l'alerte de récolte de l'arachide.

Trois conditions, tirées des règles validées (paramètres et sources dans config.RECOLTE) :
  1. le cycle de la variété est atteint (semis + cycle = date de maturité indicative) ;
  2. aucune pluie n'est annoncée pendant `sechage_jours` jours à partir d'aujourd'hui ;
  3. la culture a reçu assez d'eau pendant le cycle (WRSI du bilan hydrique).
Après la maturité, le conseil change avec le retard : « bon moment » jusqu'à `retard_jours`, puis
« en retard », puis « campagne terminée » après `fin_campagne_jours`.
La condition 3 ne bloque pas l'alerte : elle change le message, car une campagne sèche augmente
le risque d'aflatoxine (Martin et al. 1999) et l'agriculteur doit être prévenu quand même.
L'alerte annonce toujours le test sénégalais de maturité (couleur de l'intérieur des coques).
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


def controle_pluie(pluie_aujourdhui, previsions, aujourdhui):
    """Pluie sur les `sechage_jours` jours à partir d'aujourd'hui (aujourd'hui compris).

    previsions : jours à venir, [{"date": "AAAA-MM-JJ", "mm": ...}]. Un jour dont la pluie n'est
    pas connue n'est jamais considéré comme sec : « complet » reste False.
    """
    n, seuil = RECOLTE["sechage_jours"], RECOLTE["pluie_jour_mm"]
    jours = [(aujourdhui, pluie_aujourdhui)]
    jours += [(_date(p["date"]), p["mm"]) for p in previsions]
    jours = [(d, mm) for d, mm in jours if aujourdhui <= d < aujourdhui + timedelta(days=n)]
    connus = [(d, mm) for d, mm in jours if mm is not None]
    pluvieux = [d for d, mm in connus if mm >= seuil]
    return {"jours_connus": len(connus), "complet": len(connus) == n,
            "pluie_annoncee": bool(pluvieux),
            "premier_jour_pluvieux": pluvieux[0] if pluvieux else None}


def evaluer_recolte(semis, cycle, pluie_aujourdhui, previsions, wrsi=None, aujourdhui=None):
    """Statut de la récolte et conseil du jour.

    semis : date de semis réelle. cycle : durée de la variété (jours).
    pluie_aujourdhui : pluie du jour (mm). previsions : jours à venir (voir controle_pluie).
    wrsi : indice de satisfaction des besoins en eau de la campagne (0 à 1), ou None.
    Statuts : croissance, approche, maturite, retard, campagne_terminee.
    """
    semis = _date(semis)
    auj = _date(aujourdhui) if aujourdhui is not None else date.today()
    maturite = semis + timedelta(days=cycle)
    reste = (maturite - auj).days
    n = RECOLTE["sechage_jours"]
    test = RECOLTE["test_maturite"]
    eau = bilan_eau(wrsi)
    pluie = controle_pluie(pluie_aujourdhui, previsions, auj)
    manque_eau = eau["suffisante"] is False
    consigne = (f" {test['nom']} : {test['consigne']} "
                f"La récolte est conseillée à partir de {test['seuil_pct']} % de gousses mûres.")

    if reste > RECOLTE["avance_annonce_jours"]:
        statut, niveau = "croissance", "info"
        message = f"Récolte prévue à partir du {_fr(maturite)} (date indicative)."
    elif reste > 0:
        statut, niveau = "approche", "info"
        message = (f"La récolte approche : date de maturité indicative le {_fr(maturite)} "
                   f"(dans {reste} jour{'s' if reste > 1 else ''}). Préparez le contrôle de maturité.")
        message += consigne
    elif -reste > RECOLTE["fin_campagne_jours"]:
        # Très longtemps après la maturité : on ne conseille plus un « bon moment ».
        statut, niveau = "campagne_terminee", "info"
        message = (f"La campagne est sans doute terminée : la maturité indicative était le "
                   f"{_fr(maturite)}, il y a {-reste} jours. Si vous n'avez pas encore récolté, "
                   f"arrachez sans attendre et triez les gousses abîmées ; sinon, vous pouvez "
                   f"terminer la campagne.")
    elif -reste > RECOLTE["retard_jours"]:
        statut, niveau = "retard", "attention"
        message = (f"Récolte en retard de {-reste} jours (maturité indicative le {_fr(maturite)}). "
                   f"Arrachez dès que possible : chaque jour de retard augmente les pertes de "
                   f"gousses et le risque d'aflatoxine.")
        if pluie["pluie_annoncee"]:
            message += (f" De la pluie est annoncée le {_fr(pluie['premier_jour_pluvieux'])} : "
                        f"profitez du premier créneau sec.")
        elif not pluie["complet"]:
            message += " Vérifiez la météo avant d'arracher."
        message += consigne
    else:
        statut = "maturite"
        if pluie["pluie_annoncee"]:
            niveau = "attention"
            message = (f"Date de maturité atteinte, mais de la pluie est annoncée le "
                       f"{_fr(pluie['premier_jour_pluvieux'])}. Attendez un créneau sec avant d'arracher.")
            if manque_eau:
                message += (" Ne tardez pas ensuite : le manque d'eau de la campagne "
                            "augmente le risque d'aflatoxine.")
        elif not pluie["complet"]:
            niveau = "attention"
            message = (f"Date de maturité atteinte. Les prévisions ne permettent pas de confirmer "
                       f"{n} jours secs : vérifiez la météo avant d'arracher.")
        elif manque_eau:
            niveau = "attention"
            message = (f"Aucune pluie annoncée pendant {n} jours : ne retardez pas la récolte, "
                       f"le manque d'eau de la campagne augmente le risque d'aflatoxine.")
        else:
            niveau = "bon"
            message = f"Bon moment pour arracher : aucune pluie annoncée pendant {n} jours."
        message += consigne

    return {
        "statut": statut,
        "niveau": niveau,
        "date_maturite": maturite.isoformat(),
        "jours_avant_maturite": max(0, reste),
        "jours_depuis_maturite": max(0, -reste),
        "pluie": {"annoncee": pluie["pluie_annoncee"], "prevision_complete": pluie["complet"],
                  "premier_jour_pluvieux": (pluie["premier_jour_pluvieux"].isoformat()
                                            if pluie["premier_jour_pluvieux"] else None)},
        "eau": eau,
        "test_maturite": test,
        "regle": {k: RECOLTE[k] for k in ("sechage_jours", "pluie_jour_mm", "wrsi_suffisant",
                                          "avance_annonce_jours", "retard_jours",
                                          "fin_campagne_jours")},
        "message": message,
    }