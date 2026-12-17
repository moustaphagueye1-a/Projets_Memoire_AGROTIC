from datetime import date, timedelta
from unittest import TestCase

from . import pauses

SEMIS, CYCLE = date(2026, 7, 1), 90
RECOLTE = SEMIS + timedelta(days=CYCLE)


def bilan(pluie_mm, fin_pluie=None):
    """Bilan du 1er mai à la récolte + 5 jours ; il pleut tous les 3 jours (pluie_mm) jusqu'à fin_pluie."""
    pluie, et0 = {}, {}
    jour = date(2026, 5, 1)
    while jour <= RECOLTE + timedelta(days=5):
        pleut = (jour - date(2026, 5, 1)).days % 3 == 0 and (fin_pluie is None or jour <= fin_pluie)
        pluie[jour], et0[jour] = (pluie_mm if pleut else 0.0), 5.5
        jour += timedelta(days=1)
    return pauses.bilan(pluie, et0, SEMIS, CYCLE, 85.0, 68)


class TestWrsi(TestCase):
    def test_culture_toujours_arrosee(self):
        r = pauses.wrsi(bilan(20.0), SEMIS, CYCLE, SEMIS + timedelta(days=60))
        self.assertEqual(r["valeur"], 1.0)
        self.assertEqual(r["jours"], 61)  # du semis à aujourd'hui, les deux jours compris

    def test_secheresse_donne_un_wrsi_bas(self):
        r = pauses.wrsi(bilan(20.0, fin_pluie=SEMIS + timedelta(days=15)), SEMIS, CYCLE, SEMIS + timedelta(days=80))
        self.assertLess(r["valeur"], 0.7)
        self.assertGreater(r["valeur"], 0.0)

    def test_plus_la_secheresse_dure_plus_le_wrsi_baisse(self):
        court = pauses.wrsi(bilan(20.0, fin_pluie=SEMIS + timedelta(days=50)), SEMIS, CYCLE, RECOLTE)
        long = pauses.wrsi(bilan(20.0, fin_pluie=SEMIS + timedelta(days=15)), SEMIS, CYCLE, RECOLTE)
        self.assertLess(long["valeur"], court["valeur"])

    def test_les_previsions_ne_comptent_pas(self):
        jours = bilan(20.0)
        r = pauses.wrsi(jours, SEMIS, CYCLE, SEMIS + timedelta(days=30))
        self.assertEqual(r["au"], (SEMIS + timedelta(days=30)).isoformat())
        self.assertEqual(r["jours"], 31)

    def test_apres_la_recolte_le_calcul_s_arrete_au_dernier_jour_du_cycle(self):
        r = pauses.wrsi(bilan(20.0), SEMIS, CYCLE, RECOLTE + timedelta(days=60))
        self.assertEqual(r["au"], RECOLTE.isoformat())
        self.assertEqual(r["jours"], CYCLE + 1)

    def test_avant_le_semis_pas_de_valeur(self):
        r = pauses.wrsi(bilan(20.0), SEMIS, CYCLE, SEMIS - timedelta(days=1))
        self.assertIsNone(r["valeur"])
        self.assertEqual(r["jours"], 0)