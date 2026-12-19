"""Pauses sèches (arachide, mil) : bilan hydrique journalier FAO-56 et règle d'alerte (version 1).

Ce module ne fait que du calcul : ni Django, ni réseau. Spécification : document
« Paramètres du modèle pauses sèches ».

Unités : pluie, ET0 et réserves en mm ; profondeurs en m ; ru = réserve utile en mm par mètre.
"""
from dataclasses import dataclass
from datetime import date, timedelta

from .cultures import ARACHIDE, PERIODE_SENSIBLE_ARACHIDE

# Valeurs de l'arachide (culture par défaut). Les paramètres de chaque culture sont dans cultures.py.
STADES_FAO = ARACHIDE.stades
KC_INI, KC_MI, KC_FIN = ARACHIDE.kc_ini, ARACHIDE.kc_mi, ARACHIDE.kc_fin
Z_MIN, Z_MAX = ARACHIDE.z_min, ARACHIDE.z_max
P_TABLE = ARACHIDE.p
PERIODE_SENSIBLE = PERIODE_SENSIBLE_ARACHIDE
HORIZON_JOURS = 5                         # délai d'alerte (choix à tester)

STADES = ("initial", "développement", "mi-saison", "fin de saison")


def fins_stades(cycle, c=ARACHIDE):
    """Dernier jour après semis de chacun des 4 stades, mis à l'échelle du cycle."""
    cumul, fins = 0, []
    for jours in c.stades:
        cumul += jours
        fins.append(int(cycle * cumul / sum(c.stades) + 0.5))
    return fins


def stade_du_jour(j, cycle, c=ARACHIDE):
    if j < 0:
        return "avant semis"
    for nom, fin in zip(STADES, fins_stades(cycle, c)):
        if j <= fin:
            return nom
    return "après récolte"


def kc_du_jour(j, cycle, c=ARACHIDE):
    """FAO-56, équation 66. Avant le semis : Kc initial (simplification)."""
    fin_ini, fin_dev, fin_mi, fin = fins_stades(cycle, c)
    if j <= fin_ini:
        return c.kc_ini
    if j <= fin_dev:
        return c.kc_ini + (j - fin_ini) / (fin_dev - fin_ini) * (c.kc_mi - c.kc_ini)
    if j <= fin_mi:
        return c.kc_mi
    return c.kc_mi + min(1.0, (j - fin_mi) / (fin - fin_mi)) * (c.kc_fin - c.kc_mi)


def profondeur_racines(j, cycle, c=ARACHIDE):
    """FAO-56, annexe 8 : la profondeur suit le Kc jusqu'à la mi-saison, puis reste au maximum."""
    if j > fins_stades(cycle, c)[1]:
        return c.z_max
    return c.z_min + (c.z_max - c.z_min) * (kc_du_jour(j, cycle, c) - c.kc_ini) / (c.kc_mi - c.kc_ini)


def ruissellement(pluie, cn):
    """SCS-CN (TR-55) : lame ruisselée (mm) pour la pluie d'une journée."""
    s = 25400.0 / cn - 254.0
    if pluie <= 0.2 * s:
        return 0.0
    return (pluie - 0.2 * s) ** 2 / (pluie + 0.8 * s)


@dataclass
class Jour:
    date: date
    jas: int            # jours après semis (négatif avant le semis)
    stade: str
    pluie: float
    ruissellement: float
    kc: float
    racines: float      # m
    etc: float          # demande
    eta: float          # consommation réelle
    ks: float           # 1 = pas de stress (calculé avec la réserve de la veille)
    reserve: float      # réserve disponible en fin de journée
    taw: float
    seuil_stress: float  # réserve sous laquelle la plante souffre (TAW - RAW)
    sous_racines: float  # eau stockée entre les racines et leur profondeur maximale
    drainage: float      # eau perdue au-delà de la profondeur maximale des racines


def bilan(pluie, et0, semis, cycle, ru, cn, c=ARACHIDE):
    """Bilan du 1er mai à la dernière date de `pluie`, réserve vide au départ.

    pluie, et0 : dictionnaires {date: mm}, sans jour manquant depuis le 1er mai.
    Renvoie la liste des Jour.
    """
    jour = date(semis.year, 5, 1)
    fin = max(pluie)
    reserve, dessous, z = 0.0, 0.0, c.z_min
    resultat = []
    while jour <= fin:
        if pluie.get(jour) is None or et0.get(jour) is None:
            raise ValueError(f"Pluie ou ET0 manquante le {jour.isoformat()}")
        j = (jour - semis).days

        # Les racines grandissent : la nouvelle tranche apporte sa part de l'eau du dessous
        z_neuf = max(z, profondeur_racines(j, cycle, c))
        if z_neuf > z:
            transfert = dessous * (z_neuf - z) / (c.z_max - z)
            reserve, dessous, z = reserve + transfert, dessous - transfert, z_neuf

        p_jour = pluie[jour]
        q = ruissellement(p_jour, cn)
        kc = kc_du_jour(j, cycle, c)
        etc = kc * et0[jour]
        p = min(0.8, max(0.1, c.p + 0.04 * (5 - etc)))
        taw = ru * z
        seuil = taw - p * taw
        ks = 1.0 if reserve >= seuil - 1e-9 else max(0.0, reserve / seuil)

        disponible = reserve + p_jour - q
        eta = min(ks * etc, disponible)
        reserve = disponible - eta
        drainage = 0.0
        if reserve > taw:
            dessous += reserve - taw
            reserve = taw
            capacite = ru * (c.z_max - z)
            if dessous > capacite:
                drainage, dessous = dessous - capacite, capacite

        resultat.append(Jour(jour, j, stade_du_jour(j, cycle, c), p_jour, q, kc, z, etc, eta, ks,
                             reserve, taw, seuil, dessous, drainage))
        jour += timedelta(days=1)
    return resultat


def en_periode_sensible(jas, periode=PERIODE_SENSIBLE):
    return periode[0] <= jas <= periode[1]


def evaluer_alerte(jours, aujourdhui, semis, cycle, c=ARACHIDE, periode=PERIODE_SENSIBLE):
    """Règle d'alerte. `jours` va du 1er mai à aujourd'hui + les jours de prévision."""
    recolte = semis + timedelta(days=cycle)
    culture = [x for x in jours if 0 <= x.jas <= cycle]

    if aujourdhui > recolte:
        stress = [x for x in culture if x.ks < 1]
        plus_longue = courante = 0
        for x in culture:
            courante = courante + 1 if x.ks < 1 else 0
            plus_longue = max(plus_longue, courante)
        return {"etat": "cycle_termine",
                "message": "Le cycle de cette culture est terminé.",
                "jours_stress": len(stress),
                "plus_longue_sequence": plus_longue,
                "jours_stress_periode_sensible": sum(en_periode_sensible(x.jas, periode) for x in stress),
                "periode_sensible": any(en_periode_sensible(x.jas, periode) for x in stress)}

    jour = next(x for x in culture if x.date == aujourdhui)
    suite = [x for x in culture
             if aujourdhui < x.date <= aujourdhui + timedelta(days=HORIZON_JOURS)]
    prevu = next((x for x in suite if x.ks < 1), None)

    if jour.ks < 1:
        etat, message, concerne = "alerte", "La plante manque d'eau.", jour
    elif prevu:
        dans = (prevu.date - aujourdhui).days
        etat, concerne = "attention", prevu
        message = f"Manque d'eau probable dans {dans} jour{'s' if dans > 1 else ''}."
    else:
        etat, concerne = "aucune", None
        message = f"Pas de manque d'eau prévu sur {len(suite)} jours."
        if not suite:
            message = "Pas de manque d'eau aujourd'hui, dernier jour du cycle."
    sensible = concerne is not None and en_periode_sensible(concerne.jas, periode)
    if c.code == "mil":
        # Le manque d'eau peut durer : il est « en floraison » si l'un de ses jours tombe sur la floraison.
        a_venir = [x for x in [jour] + suite if x.ks < 1]
        sensible = any(en_periode_sensible(x.jas, periode) for x in a_venir)
        if sensible:
            message += " Le manque d'eau touche la floraison du mil : c'est la période la plus sensible."
        elif concerne is not None and concerne.jas < periode[0]:
            message += " Avant la floraison, le mil peut encore récupérer."
    elif sensible:
        message += " La plante est en période sensible."
    return {"etat": etat, "message": message, "periode_sensible": sensible,
            "date_stress": concerne.date.isoformat() if concerne else None,
            "previsions_disponibles": len(suite)}


def wrsi(jours, semis, cycle, aujourdhui):
    """Indice WRSI de la campagne : eau réellement consommée / eau demandée par la culture.

    WRSI = somme des ETa / somme des ETc, du semis à aujourd'hui (ou à la date de récolte prévue si le
    cycle est fini). Seuls les jours observés comptent, pas les prévisions. Entre 0 et 1 :
    1 = la culture n'a jamais manqué d'eau (classes FEWS NET dans alerte_recolte.config).
    Renvoie {"valeur", "jours", "au"} ; valeur est None tant qu'aucun jour ne compte.
    """
    fin = min(aujourdhui, semis + timedelta(days=cycle))
    retenus = [x for x in jours if semis <= x.date <= fin]
    demande = sum(x.etc for x in retenus)
    if not retenus or demande <= 0:
        return {"valeur": None, "jours": len(retenus), "au": fin.isoformat()}
    return {"valeur": round(max(0.0, min(1.0, sum(x.eta for x in retenus) / demande)), 3),
            "jours": len(retenus), "au": fin.isoformat()}