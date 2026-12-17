"""Pauses sèches de l'arachide : bilan hydrique journalier FAO-56 et règle d'alerte (version 1).

Ce module ne fait que du calcul : ni Django, ni réseau. Spécification : document
« Paramètres du modèle pauses sèches ».

Unités : pluie, ET0 et réserves en mm ; profondeurs en m ; ru = réserve utile en mm par mètre.
"""
from dataclasses import dataclass
from datetime import date, timedelta

STADES_FAO = (25, 35, 45, 25)            # FAO-56, tableau 11 (130 jours)
KC_INI, KC_MI, KC_FIN = 0.40, 1.15, 0.60  # FAO-56, tableau 12
Z_MIN, Z_MAX = 0.20, 1.00                 # FAO-56, annexe 8 et tableau 22
P_TABLE = 0.50                            # FAO-56, tableau 22
HORIZON_JOURS = 5                         # délai d'alerte (choix à tester)
PERIODE_SENSIBLE = (30, 70)               # jours après semis (Cirad)

STADES = ("initial", "développement", "mi-saison", "fin de saison")


def fins_stades(cycle):
    """Dernier jour après semis de chacun des 4 stades, mis à l'échelle du cycle."""
    cumul, fins = 0, []
    for jours in STADES_FAO:
        cumul += jours
        fins.append(int(cycle * cumul / sum(STADES_FAO) + 0.5))
    return fins


def stade_du_jour(j, cycle):
    if j < 0:
        return "avant semis"
    for nom, fin in zip(STADES, fins_stades(cycle)):
        if j <= fin:
            return nom
    return "après récolte"


def kc_du_jour(j, cycle):
    """FAO-56, équation 66. Avant le semis : Kc initial (simplification)."""
    fin_ini, fin_dev, fin_mi, fin = fins_stades(cycle)
    if j <= fin_ini:
        return KC_INI
    if j <= fin_dev:
        return KC_INI + (j - fin_ini) / (fin_dev - fin_ini) * (KC_MI - KC_INI)
    if j <= fin_mi:
        return KC_MI
    return KC_MI + min(1.0, (j - fin_mi) / (fin - fin_mi)) * (KC_FIN - KC_MI)


def profondeur_racines(j, cycle):
    """FAO-56, annexe 8 : la profondeur suit le Kc jusqu'à la mi-saison, puis reste au maximum."""
    if j > fins_stades(cycle)[1]:
        return Z_MAX
    return Z_MIN + (Z_MAX - Z_MIN) * (kc_du_jour(j, cycle) - KC_INI) / (KC_MI - KC_INI)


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
    sous_racines: float  # eau stockée entre les racines et 1 m
    drainage: float      # eau perdue au-delà de 1 m


def bilan(pluie, et0, semis, cycle, ru, cn):
    """Bilan du 1er mai à la dernière date de `pluie`, réserve vide au départ.

    pluie, et0 : dictionnaires {date: mm}, sans jour manquant depuis le 1er mai.
    Renvoie la liste des Jour.
    """
    jour = date(semis.year, 5, 1)
    fin = max(pluie)
    reserve, dessous, z = 0.0, 0.0, Z_MIN
    resultat = []
    while jour <= fin:
        if pluie.get(jour) is None or et0.get(jour) is None:
            raise ValueError(f"Pluie ou ET0 manquante le {jour.isoformat()}")
        j = (jour - semis).days

        # Les racines grandissent : la nouvelle tranche apporte sa part de l'eau du dessous
        z_neuf = max(z, profondeur_racines(j, cycle))
        if z_neuf > z:
            transfert = dessous * (z_neuf - z) / (Z_MAX - z)
            reserve, dessous, z = reserve + transfert, dessous - transfert, z_neuf

        p_jour = pluie[jour]
        q = ruissellement(p_jour, cn)
        kc = kc_du_jour(j, cycle)
        etc = kc * et0[jour]
        p = min(0.8, max(0.1, P_TABLE + 0.04 * (5 - etc)))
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
            capacite = ru * (Z_MAX - z)
            if dessous > capacite:
                drainage, dessous = dessous - capacite, capacite

        resultat.append(Jour(jour, j, stade_du_jour(j, cycle), p_jour, q, kc, z, etc, eta, ks,
                             reserve, taw, seuil, dessous, drainage))
        jour += timedelta(days=1)
    return resultat


def en_periode_sensible(jas):
    return PERIODE_SENSIBLE[0] <= jas <= PERIODE_SENSIBLE[1]


def evaluer_alerte(jours, aujourdhui, semis, cycle):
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
                "jours_stress_periode_sensible": sum(en_periode_sensible(x.jas) for x in stress),
                "periode_sensible": any(en_periode_sensible(x.jas) for x in stress)}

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
    sensible = concerne is not None and en_periode_sensible(concerne.jas)
    if sensible:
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