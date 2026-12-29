from django.test import SimpleTestCase

from .rendement import bilan_rendement, message_alerte


class RendementTests(SimpleTestCase):
    def test_perte_estimee_par_la_relation_fao(self):
        self.assertEqual(bilan_rendement("mais", 0.75, True)["perte_pct"], 31)       # 1,25 x 25 %
        self.assertEqual(bilan_rendement("arachide", 0.75, True)["perte_pct"], 18)   # 0,70 x 25 %
        self.assertIn("aucune perte", bilan_rendement("arachide", 1.0, True)["message"])

    def test_hors_du_domaine_de_validite(self):
        self.assertIsNotNone(bilan_rendement("arachide", 0.5, True)["perte_pct"])
        self.assertIsNone(bilan_rendement("arachide", 0.49, True)["perte_pct"])

    def test_aucun_stress_jusqu_ici(self):
        a = {"etat": "aucune", "periode_sensible": False, "message": "Rien de prévu."}
        self.assertIn("jusqu'ici", message_alerte("mil", a, True))
        self.assertEqual(message_alerte("mil", a, False), a["message"])

    def test_aucune_indication(self):
        self.assertIsNone(bilan_rendement("mil", 0.5, True))
        self.assertIsNone(bilan_rendement("arachide", None, True))
        self.assertIsNone(bilan_rendement("arachide", 0.5, False))

    def test_alerte_en_periode_sensible_seulement(self):
        a = {"etat": "alerte", "periode_sensible": True,
             "message": "La plante manque d'eau. La plante est en période sensible."}
        self.assertIn("fortement", message_alerte("arachide", a))
        self.assertEqual(message_alerte("mil", a), a["message"])
        a["periode_sensible"] = False
        self.assertEqual(message_alerte("arachide", a), a["message"])
