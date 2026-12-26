from django.test import SimpleTestCase

from .rendement import bilan_rendement, message_alerte


class RendementTests(SimpleTestCase):
    def test_classes(self):
        # arachide, Ky 0,70 : pertes d'environ 7 %, 14 % et 35 %
        for wrsi, classe in ((0.90, "faible"), (0.80, "moyen"), (0.50, "fort")):
            self.assertEqual(bilan_rendement("arachide", wrsi, True)["classe"], classe)

    def test_le_mais_est_plus_sensible(self):
        self.assertEqual(bilan_rendement("mais", 0.75, True)["classe"], "fort")
        self.assertEqual(bilan_rendement("arachide", 0.75, True)["classe"], "moyen")

    def test_eau_suffisante_et_aucun_stress(self):
        self.assertEqual(bilan_rendement("arachide", 0.97, True)["classe"], "nul")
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
