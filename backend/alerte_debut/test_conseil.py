from django.test import SimpleTestCase

from .conseil import conseiller

MODELE = {"par_cycle": {"90": {
    "ideale": [["05-01", "07-06"]], "tolerable": [["07-07", "07-16"]],
    "taux": {"07-01": 100.0, "07-10": 88.1, "07-25": 40.0}}}}


class TestConseil(SimpleTestCase):
    def conseil(self, etat, jour="07-01", cycle=90):
        return conseiller(etat, cycle, jour, MODELE)

    def test_attendre_sans_pluie_utile(self):
        r = self.conseil("attente")
        self.assertEqual((r["code"], r["score"], r["dernier_semis"]), ("attendre", None, "07-16"))

    def test_classes_selon_le_score(self):
        for jour, code in (("07-01", "ideale"), ("07-10", "tolerable"), ("07-25", "trop_tard")):
            self.assertEqual(self.conseil("semis_possible", jour)["code"], code)

    def test_a_confirmer_avant_30_jours(self):
        self.assertIn("À confirmer", self.conseil("semis_possible")["message"])
        self.assertNotIn("À confirmer", self.conseil("saison_confirmee")["message"])

    def test_faux_depart(self):
        self.assertEqual(self.conseil("faux_depart")["code"], "faux_depart")

    def test_cycle_inconnu_ou_hors_saison(self):
        self.assertIsNone(self.conseil("semis_possible", cycle=77))
        self.assertIsNone(self.conseil("hors_saison"))
