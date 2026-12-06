SAISON = {"debut_recherche": "05-01", "fin_recherche": "09-30"}
JOUR_SEC_MM = 1  # un jour est sec si pluie < 1 mm

PROFILS = {
    "anacim":    {"cumul_mm": 20, "jours_cumul": 3, "sequence_seche": 20, "fenetre_jours": 30},
    "sivakumar": {"cumul_mm": 20, "jours_cumul": 3, "sequence_seche": 7,  "fenetre_jours": 30},
}
PROFIL_ACTIF = "anacim"

KAOLACK = {"lat": 14.15, "lon": -16.07}  # approximatif