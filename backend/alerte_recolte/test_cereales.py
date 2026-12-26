from datetime import date, timedelta

from django.test import SimpleTestCase

from .regles_cereales import evaluer_recolte_cereale

SEMIS = date(2026, 7, 1)


def _r(culture, jours, pluie=0):
    return evaluer_recolte_cereale(culture, SEMIS, 90, pluie, aujourdhui=SEMIS + timedelta(days=jours))


class RecolteCerealeTests(SimpleTestCase):
    def test_statuts(self):
        for jours, statut in ((50, "croissance"), (85, "approche"), (90, "maturite"), (120, "maturite"), (121, "retard")):
            self.assertEqual(_r("mais", jours)["statut"], statut)

    def test_signes_propres_a_chaque_culture(self):
        self.assertIn("point noir", _r("mais", 90)["message"])
        self.assertNotIn("point noir", _r("sorgho", 90)["message"])

    def test_pluie_ou_meteo_inconnue(self):
        self.assertIn("ne coupez pas", _r("sorgho", 90, 5)["message"])
        self.assertIn("Vérifiez la météo", _r("sorgho", 90, None)["message"])
