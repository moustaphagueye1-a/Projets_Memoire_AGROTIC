"""Paramètres de l'alerte de récolte (arachide).

Chaque valeur indique sa source, ou « choix de décision » / « hypothèse » à valider.
"""
# Un seul « jour sec » pour tout le projet (définition ANACIM, voir alerte_debut)
from alerte_debut.config import JOUR_SEC_MM

RECOLTE = {
    # Maturité indicative = semis + cycle de la variété (catalogue ISRA 2012). Choix de décision :
    "avance_annonce_jours": 10,       # « la récolte approche » 10 jours avant la maturité
    # Jours secs voulus à partir de l'arrachage : CIRAD (Martin et al. 1999), 10 à 12 %
    # d'humidité en moins de quatre jours après le déterrage des gousses.
    "sechage_jours": 4,
    # Hypothèse : un jour est pluvieux dès qu'il atteint la limite d'un « jour sec » du projet.
    "pluie_jour_mm": JOUR_SEC_MM,
    # Choix de décision, à valider : « assez d'eau » = WRSI d'au moins 0,80 (début de la classe
    # « moyen » de FEWS NET). Classes FEWS NET : < 0,50 échec, 0,50-0,60 mauvais, 0,60-0,80
    # médiocre, 0,80-0,95 moyen, 0,95-0,99 bon, >= 0,99 très bon.
    "wrsi_suffisant": 0.80,
    # Test de maturité annoncé à l'agriculteur. Méthode (couleur de l'intérieur des coques) :
    # Clavel et al. 2013 (CIRAD, ISRA, Asprodeb), Cahiers Agricultures 22(3) ; l'article ne chiffre
    # pas de seuil. Seuil de 70 à 80 % : IFDC, fiche « Itinéraire technique de l'arachide ».
    "test_maturite": {
        "nom": "Test de la couleur de l'intérieur des coques",
        "consigne": ("Arrachez quelques plants à plusieurs endroits du champ et ouvrez les gousses. "
                     "Si 70 à 80 % ont l'intérieur de la coque brunâtre, elles sont mûres."),
        "seuil_pct": 70,
    },
}

# Limites de contrôle des paramètres reçus par l'API (garde-fous, pas des règles agronomiques)
CYCLE_MIN_JOURS = 60
CYCLE_MAX_JOURS = 150