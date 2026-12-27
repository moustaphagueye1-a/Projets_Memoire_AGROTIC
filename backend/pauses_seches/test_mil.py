"""Tests du mil : paramètres, bilan hydrique, période sensible, récolte."""
from datetime import date, timedelta

from django.test import SimpleTestCase, TestCase

from alerte_recolte.regles_mil import evaluer_recolte_mil

from . import cultures, pauses

MIL = cultures.CULTURES["mil"]
SEMIS = date(2026, 7, 1)


class ParametresMil(SimpleTestCase):
    def test_stades_a_l_echelle_du_cycle(self):
        self.assertEqual(pauses.fins_stades(95, MIL), [14, 36, 72, 95])
        self.assertEqual(pauses.fins_stades(85, MIL), [12, 32, 65, 85])

    def test_kc(self):
        self.assertAlmostEqual(pauses.kc_du_jour(5, 95, MIL), 0.30)
        self.assertAlmostEqual(pauses.kc_du_jour(50, 95, MIL), 1.00)
        self.assertAlmostEqual(pauses.kc_du_jour(95, 95, MIL), 0.30)

    def test_racines(self):
        self.assertAlmostEqual(pauses.profondeur_racines(60, 95, MIL), 2.0)

    def test_floraison_de_chaque_variete(self):
        attendu = {"Souna 3": 56, "IBV 8001": 54, "IBV 8004": 55, "IBMV 8402": 50,
                   "ISMI 9507": 60, "Gawane": 60, "Thialack 2": 70}
        for nom, jour in attendu.items():
            self.assertEqual(cultures.periode_sensible("mil", nom), (jour, jour))

    def test_variete_inconnue(self):
        with self.assertRaises(ValueError):
            cultures.periode_sensible("mil", "inconnue")


class AlerteMil(SimpleTestCase):
    def alerte(self, jas):
        debut = date(2026, 5, 1)
        fin = SEMIS + timedelta(days=95)
        dates = [debut + timedelta(days=i) for i in range((fin - debut).days + 1)]
        jours = pauses.bilan({d: 0.0 for d in dates}, {d: 5.0 for d in dates}, SEMIS, 95, 100, 68, MIL)
        return pauses.evaluer_alerte(jours, SEMIS + timedelta(days=jas), SEMIS, 95, MIL, (56, 56))

    def test_avant_floraison(self):
        a = self.alerte(20)
        self.assertFalse(a["periode_sensible"])
        self.assertIn("récupérer", a["message"])

    def test_a_la_floraison(self):
        a = self.alerte(56)
        self.assertTrue(a["periode_sensible"])
        self.assertIn("floraison", a["message"])

    def test_apres_floraison(self):
        a = self.alerte(75)
        self.assertFalse(a["periode_sensible"])
        self.assertNotIn("récupérer", a["message"])


class RecolteMil(SimpleTestCase):
    def statut(self, jas, pluie=0):
        return evaluer_recolte_mil(SEMIS, 85, pluie, aujourdhui=SEMIS + timedelta(days=jas))

    def test_statuts(self):
        for jas, attendu in ((40, "croissance"), (80, "approche"), (85, "maturite"),
                             (125, "maturite"), (126, "maturite")):
            self.assertEqual(self.statut(jas)["statut"], attendu, jas)

    def test_pluie(self):
        self.assertIn("attendez un temps sec", self.statut(90, pluie=5)["message"])

    def test_pas_de_message_arachide(self):
        for jas in (40, 80, 90, 130):
            texte = str(self.statut(jas)).lower()
            for mot in ("gousse", "aflatoxine", "arrach"):
                self.assertNotIn(mot, texte)


class ChargementMil(TestCase):
    def test_migration_charge_les_7_varietes_sans_toucher_l_arachide(self):
        from exploitation.models import Variete
        self.assertEqual(Variete.objects.filter(culture__code="mil").count(), 7)
        self.assertEqual(Variete.objects.get(nom="Souna 3").cycle_max, 95)
        self.assertEqual(Variete.objects.filter(culture__code="arachide").count(), 19)


class CampagneMilDeBoutEnBout(TestCase):
    """Campagne de mil créée par l'API, puis routes /api/pauses/ et /api/recolte/ (météo simulée)."""

    def setUp(self):
        from unittest.mock import patch
        from django.contrib.auth import get_user_model
        from rest_framework.test import APIClient
        from exploitation.models import Parcelle, Variete
        u = get_user_model().objects.create_user(email="m@test.sn", password="x" * 12, prenom="M", nom="G", telephone="+221770000000")
        self.client = APIClient()
        self.client.force_authenticate(u)
        self.parcelle = Parcelle.objects.create(utilisateur=u, nom="P", latitude=14.15, longitude=-16.07)
        self.souna = Variete.objects.get(nom="Souna 3")
        self.patch = patch
        self.semis = date.today() - timedelta(days=60)
        if self.semis < date(self.semis.year, 5, 1):
            self.skipTest("hors saison : le semis simulé tomberait avant le 1er mai")

    def creer(self):
        r = self.client.post("/api/exploitation/campagnes/", {
            "parcelle": self.parcelle.id, "variete": self.souna.id, "date_semis": self.semis.isoformat()})
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(r.data["culture"], "mil")
        self.assertEqual(r.data["cycle_jours"], 95)
        return r.data["id"]

    def test_pauses_utilise_les_parametres_du_mil(self):
        from unittest.mock import patch
        from pauses_seches import suivi
        idc = self.creer()
        debut = date(self.semis.year, 5, 1)
        fin = date.today() + timedelta(days=pauses.HORIZON_JOURS)
        n = (fin - debut).days + 1
        meteo = ({debut + timedelta(days=i): 0.0 for i in range(n)}, {debut + timedelta(days=i): 5.0 for i in range(n)})
        sol = {"ok": True, "reserve_utile": 100, "reserve_source": "test"}
        with patch.object(suivi, "meteo_saison", return_value=meteo), \
             patch.object(suivi.zone, "appeler", return_value=sol), \
             patch.object(suivi, "curve_number", return_value=(68, "test")):
            r = self.client.get(f"/api/pauses/?campagne={idc}")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.data["ok"], r.data)
        self.assertEqual(r.data["culture"], "mil")
        self.assertEqual(r.data["periode_sensible"], [56, 56])
        self.assertAlmostEqual(r.data["situation"]["racines_m"], 2.0, places=1)

    def test_recolte_du_mil(self):
        from unittest.mock import patch
        idc = self.creer()
        with patch("alerte_recolte.views.appeler", return_value={"ok": True, "pluie_jour": 0.0, "previsions": []}), \
             patch("alerte_recolte.views.suivi.wrsi_campagne", return_value=0.9):
            r = self.client.get(f"/api/recolte/?campagne={idc}")
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(r.data["culture"], "mil")
        self.assertNotIn("gousse", r.data["message"].lower())


class AdaptationMil(TestCase):
    """Classement des variétés de mil pour une parcelle (route varietes/adaptees/?culture=mil)."""

    def setUp(self):
        from django.contrib.auth import get_user_model
        from rest_framework.test import APIClient
        from exploitation.models import Parcelle
        u = get_user_model().objects.create_user(email="a@test.sn", password="x" * 12, prenom="A", nom="B",
                                                 telephone="+221770000001")
        self.client = APIClient()
        self.client.force_authenticate(u)
        self.parcelle = Parcelle.objects.create(utilisateur=u, nom="P", latitude=14.15, longitude=-16.07)

    def lire(self, culture):
        r = self.client.get(f"/api/exploitation/varietes/adaptees/?parcelle={self.parcelle.id}&culture={culture}")
        self.assertEqual(r.status_code, 200, r.data)
        return {v["nom"]: v for v in r.data["varietes"]}

    def test_sept_varietes_avec_fenetre_de_semis(self):
        mil = self.lire("mil")
        self.assertEqual(len(mil), 7)
        self.assertEqual(mil["Souna 3"]["floraison_50"], "56")
        self.assertIsNotNone(mil["IBV 8004"]["dernier_semis"])  # cycle 85 j : fenêtre calculée
        self.assertTrue(all(v["culture"] == "mil" for v in mil.values()))

    def test_rendement_potentiel_du_catalogue(self):
        mil = self.lire("mil")
        self.assertEqual(mil["Souna 3"]["rendement_t_ha"], 3.5)    # 2,4 – 3,5 t/ha
        self.assertEqual(mil["IBMV 8402"]["rendement_t_ha"], 2.0)  # 2 t/ha
        self.assertTrue(all(v["rendement_t_ha"] for v in mil.values()))

    def test_zones_du_catalogue(self):
        mil = self.lire("mil")
        self.assertIn("Kaolack", " ".join(mil["Souna 3"]["raisons"]))
        self.assertEqual(mil["Souna 3"]["zone_statut"], "citee")
        self.assertEqual(mil["IBV 8004"]["zone_statut"], "non_citee")  # Thiès, Diourbel, Louga

    def test_arachide_inchangee_et_culture_inconnue(self):
        self.assertEqual(len(self.lire("arachide")), 19)
        r = self.client.get(f"/api/exploitation/varietes/adaptees/?parcelle={self.parcelle.id}&culture=riz")
        self.assertEqual(r.status_code, 400)
