from django.test import TestCase

# Create your tests here.


class InscriptionConnecteTests(TestCase):
    def test_apres_inscription_l_utilisateur_est_connecte(self):
        reponse = self.client.post("/api/auth/registration/", {
            "prenom": "Awa", "nom": "Diop", "telephone": "+221771234567", "email": "awa@exemple.sn",
            "password1": "Zx9!kdlq72", "password2": "Zx9!kdlq72"}, content_type="application/json")
        self.assertEqual(reponse.status_code, 201)
        self.assertIn("access", reponse.cookies)
        self.assertEqual(self.client.get("/api/auth/user/").status_code, 200)
