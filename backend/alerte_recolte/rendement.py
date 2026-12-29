"""Indication de l'effet du manque d'eau sur le rendement. Ni Django, ni réseau.

Ky saisonniers et par période : FAO n° 33 (Doorenbos et Kassam, 1979), repris par la FAO dans
« Yield response to water » (i2800e, chapitre 2) et la fiche FAO du sorgho.
  végétative / floraison / formation du rendement / maturation
  arachide 0,20 / 0,80 / 0,60 / 0,20 ; maïs 0,40 / 1,50 / 0,50 / 0,20 ; sorgho 0,20 / 0,55 / 0,45 / 0,20
  (sorgho : la fiche imprime « 45 », lu 0,45, à confirmer)
Mil : aucun Ky trouvé, donc aucune indication (on n'emprunte pas celui du sorgho).
Non calibré pour le Sénégal : indication seulement.
"""

KY = {"arachide": 0.70, "mais": 1.25, "sorgho": 0.90}  # cycle entier

# FAO n° 33 et n° 66 : la relation est linéaire et valable pour un manque d'eau allant jusqu'à environ 50 %.
DEFICIT_MAX = 0.5

# Alerte en cours de saison, en période sensible (Ky de floraison : 0,80 ; 1,50 ; 0,55).
# Maïs : la période sensible du modèle est toute la mi-saison, hypothèse qui peut exagérer.
ALERTES = {
    "arachide": "Stade sensible : le rendement peut être fortement touché.",
    "mais": "Stade sensible : le rendement peut être fortement touché.",
    "sorgho": "Stade sensible : le rendement peut être touché.",
}
CONSEIL = " Irriguez si vous le pouvez."


def bilan_rendement(culture, wrsi, cycle_termine):
    """{"perte_pct", "message"} en fin de cycle, ou None (mil, WRSI absent, cycle non terminé).
    perte_pct vaut None quand le manque d'eau dépasse le domaine de validité de la relation."""
    ky = KY.get(culture)
    if ky is None or wrsi is None or not cycle_termine:
        return None
    deficit = round(1 - wrsi, 4)
    if deficit > DEFICIT_MAX:
        return {"perte_pct": None,
                "message": "Fort manque d'eau : la perte de rendement ne peut pas être estimée de façon fiable."}
    perte = int(ky * deficit * 100 + 0.5)
    if deficit <= 0:
        message = "Pas de manque d'eau : aucune perte de rendement liée à l'eau."
    elif perte < 1:
        message = "Manque d'eau : perte de rendement estimée à moins de 1 %. Indication seulement, basée sur l'eau."
    else:
        message = f"Manque d'eau : perte de rendement estimée à environ {perte} %. Indication seulement, basée sur l'eau."
    return {"perte_pct": perte, "message": message}


def message_alerte(culture, alerte, sans_stress=False):
    """Message de l'alerte de pause sèche, complété si le manque d'eau touche un stade sensible."""
    if sans_stress and alerte["etat"] == "aucune":
        return f"{alerte['message']} Pas de manque d'eau jusqu'ici."
    ajout = ALERTES.get(culture)
    if ajout and alerte["etat"] in ("alerte", "attention") and alerte["periode_sensible"]:
        base = alerte["message"].replace(" La plante est en période sensible.", "")
        return f"{base} {ajout}{CONSEIL}"
    return alerte["message"]
