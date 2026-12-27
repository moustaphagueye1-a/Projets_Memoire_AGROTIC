SAISON = {"debut_recherche": "05-01", "fin_recherche": "09-30"}
JOUR_SEC_MM = 1  # un jour est sec si pluie < 1 mm

# cumul_mm : la pluie doit DÉPASSER ce seuil (GTP/ANACIM : « supérieure à 20 mm »).
PROFILS = {
    "anacim":    {"cumul_mm": 20, "jours_cumul": 3, "sequence_seche": 20, "fenetre_jours": 30},
    "sivakumar": {"cumul_mm": 20, "jours_cumul": 3, "sequence_seche": 7,  "fenetre_jours": 30},
}
PROFIL_ACTIF = "anacim"

KAOLACK = {"lat": 14.15, "lon": -16.07}  # approximatif

# ---------------------------------------------------------------------------
# Modèle de fenêtre de semis (arachide, Kaolack)
# ---------------------------------------------------------------------------
# Fin de saison : GTP/ANACIM 2024, p. 16 (légende de la figure 8) : dernière pluie > 1 mm
# suivie d'une pause d'au moins deux décades, à partir du 15 septembre.
# La clause « dans les trente jours qui suivent » est ambiguë : elle n'est pas appliquée.
FIN_SAISON = {"debut": "09-15", "pause_jours": 20}

# Choix de décision (non issus d'une source) : part des années où le cycle a le temps de finir.
SEUILS_CONSEIL = {"ideale": 0.95, "tolerable": 0.80}

# Période étudiée et dates de semis testées (jour-mois).
ANNEES_ETUDE = (1984, 2026)   # ET0 disponible dès 1984 (rayonnement NASA POWER)
# La série d'une année doit aller sans trou jusqu'à cette date au moins : la saison est alors finie.
DONNEES_JUSQU_AU = "11-30"
DATES_SEMIS = ("05-01", "09-30")  # mêmes bornes que la recherche du début de saison

# Cycles : base de données variétale (ISRA). Clé -> (libellé, durée en jours).
VARIETES = {
    "fleur11_90": ("Fleur 11 (90 j)", 90),
    "fleur11_95": ("Fleur 11 (95 j)", 95),
    "7333_105": ("73-33 (105 j)", 105),
    "7333_110": ("73-33 (110 j)", 110),
    # Mil : cycle haut du catalogue officiel
    "mil_85": ("Mil IBV 8004, ISMI 9507, Gawane (85 j)", 85),
    "mil_90": ("Mil IBV 8001 (90 j)", 90),
    "mil_95": ("Mil Souna 3, IBMV 8402, Thialack 2 (95 j)", 95),
    # Maïs : cycle haut du catalogue officiel
    "mais_80": ("Maïs Xéewel Gi, Noor 96, Doo Mer, Sooror, Gaaw Na (80 j)", 80),
    "mais_95": ("Maïs Jaboot (95 j)", 95),
    "mais_100": ("Maïs Goor Yomboul, Yaayi Séex (100 j)", 100),
    # Sorgho : cycle du catalogue officiel (une seule valeur par variété)
    "sorgho_90": ("Sorgho CE 151-262, CE 180-33 (90 j)", 90),
    "sorgho_100": ("Sorgho CE 145-66, CE 196-7-2-1 (100 j)", 100),
    "sorgho_105": ("Sorgho Faourou, Darou (105 j)", 105),
    "sorgho_110": ("Sorgho F2-20, Nguinthe, Nganda (110 j)", 110),
}

# Stock d'eau du sol (information « date d'épuisement »).
#  - réserve utile : carte CIRAD (Lavarenne et Leroux 2024) + iSDAsoil, valeur centrale
#  - couche : FAO, profondeur racinaire au stade initial
#  - Kc ini 0,4 et Kc fin 0,60 : FAO-56, tableau 12
#  - stock initial nul au 1er mai : hypothèse
#  - ruissellement : SCS-CN (TR-55), CN 68 (valeur GCN250 la plus fréquente près de Kaolack)
STOCK = {
    "ru_mm_par_m": {"sableux": 88.0, "fin": 146.7},
    "couche_m": 0.25,
    "kc_ini": 0.4,
    "kc_fin": 0.60,
    "stock_initial_mm": 0.0,
    "curve_number": 68,
}

# Fichiers de données et de sortie.
FICHIERS = {
    "pluie": "pluies_kaolack_chirps.csv",
    "et0": "et0_kaolack.csv",
    "fenetres": "alerte_debut/fenetres_kaolack.json",
}