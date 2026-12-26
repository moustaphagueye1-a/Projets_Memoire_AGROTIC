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

# Choix de décision, sans source, à valider : bornes des classes de perte estimée.
SEUIL_NUL = 0.05
SEUIL_MOYEN = 0.10
SEUIL_FORT = 0.25

# Alerte en cours de saison, en période sensible (Ky de floraison : 0,80 ; 1,50 ; 0,55).
# Maïs : la période sensible du modèle est toute la mi-saison, hypothèse qui peut exagérer.
ALERTES = {
    "arachide": "Stade sensible : le rendement peut être fortement touché.",
    "mais": "Stade sensible : le rendement peut être fortement touché.",
    "sorgho": "Stade sensible : le rendement peut être touché.",
}
CONSEIL = " Irriguez si vous le pouvez."


def bilan_rendement(culture, wrsi, cycle_termine):
    """{"classe", "message"} en fin de cycle, ou None (mil, WRSI absent, cycle non terminé)."""
    ky = KY.get(culture)
    if ky is None or wrsi is None or not cycle_termine:
        return None
    perte = round(ky * (1 - wrsi), 4)
    if perte < SEUIL_NUL:
        return {"classe": "nul",
                "message": "Eau suffisante : pas d'effet notable du manque d'eau sur le rendement. "
                           "Indication seulement, basée sur l'eau."}
    classe = "faible" if perte < SEUIL_MOYEN else "moyen" if perte <= SEUIL_FORT else "fort"
    return {"classe": classe,
            "message": f"Manque d'eau : effet probablement {classe} sur le rendement. "
                       "Indication seulement, basée sur l'eau."}


def message_alerte(culture, alerte, sans_stress=False):
    """Message de l'alerte de pause sèche, complété si le manque d'eau touche un stade sensible."""
    if sans_stress and alerte["etat"] == "aucune":
        return f"{alerte['message']} Pas de manque d'eau jusqu'ici."
    ajout = ALERTES.get(culture)
    if ajout and alerte["etat"] in ("alerte", "attention") and alerte["periode_sensible"]:
        base = alerte["message"].replace(" La plante est en période sensible.", "")
        return f"{base} {ajout}{CONSEIL}"
    return alerte["message"]
