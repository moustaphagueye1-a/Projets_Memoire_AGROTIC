"""Tests du maïs : paramètres, période sensible, chargement des variétés, classement par zone, API."""
from datetime import date, timedelta

from django.test import SimpleTestCase, TestCase

from . import cultures, pauses

MAIS = cultures.CULTURES["mais"]


class ParametresMais(SimpleTestCase):
    def test_stades_a_l_echelle_du_cycle(self):
        self.assertEqual(pauses.fins_stades(80, MAIS), [13, 35, 61, 80])
        self.assertEqual(pauses.fins_stades(100, MAIS), [16, 44, 76, 100])

    def test_kc(self):
        self.assertAlmostEqual(pauses.kc_du_jour(5, 80, MAIS), 0.30)
        self.assertAlmostEqual(pauses.kc_du_jour(50, 80, MAIS), 1.20)
        self.assertAlmostEqual(pauses.kc_du_jour(80, 80, MAIS), 0.60)

    def test_racines(self):
        self.assertAlmostEqual(pauses.profondeur_racines(0, 80, MAIS), 0.30)
        self.assertAlmostEqual(pauses.profondeur_racines(70, 80, MAIS), 1.00)

    def test_periode_sensible_est_la_mi_saison(self):
        attendu = {"Xéewel Gi": (36, 61), "Noor 96": (36, 61), "Doo Mer": (36, 61), "Sooror": (36, 61),
                   "Gaaw Na": (36, 61), "Jaboot": (43, 72), "Goor Yomboul": (45, 76), "Yaayi Séex": (45, 76)}
        for nom, periode in attendu.items():
            self.assertEqual(cultures.periode_sensible("mais", nom), periode, nom)

    def test_la_floraison_de_noor_96_tombe_dans_la_periode_sensible(self):
        debut, fin = cultures.periode_sensible("mais", "Noor 96")
        self.assertTrue(debut <= 48 and 54 <= fin)  # floraison femelle de l'Early Thaï : 48 à 54 jours

    def test_variete_inconnue(self):
        with self.assertRaises(ValueError):
            cultures.periode_sensible("mais", "inconnue")

    def test_catalogue_json(self):
        v = {x["nom"]: x for x in cultures.varietes("mais")}
        self.assertEqual(len(v), 8)
        self.assertEqual((v["Jaboot"]["cycle_min"], v["Jaboot"]["cycle_max"], v["Jaboot"]["hauteur_cm"]), (90, 95, 200))
        self.assertTrue(all(x["floraison_50"] is None for x in v.values()))  # vide dans le catalogue officiel


class BilanMais(SimpleTestCase):
    def test_bilan_et_alerte_avec_les_parametres_du_maïs(self):
        semis = date(2026, 7, 1)
        debut = date(2026, 5, 1)
        fin = semis + timedelta(days=80)
        dates = [debut + timedelta(days=i) for i in range((fin - debut).days + 1)]
        jours = pauses.bilan({d: 0.0 for d in dates}, {d: 5.0 for d in dates}, semis, 80, 100, 68, MAIS)
        a = pauses.evaluer_alerte(jours, semis + timedelta(days=50), semis, 80, MAIS,
                                  cultures.periode_sensible("mais", "Noor 96"))
        self.assertEqual(a["etat"], "alerte")
        self.assertTrue(a["periode_sensible"])


class ChargementMais(TestCase):
    def test_migration_charge_les_8_varietes_sans_toucher_aux_autres_cultures(self):
        from exploitation.models import Variete
        self.assertEqual(Variete.objects.filter(culture__code="mais").count(), 8)
        self.assertEqual(Variete.objects.get(nom="Jaboot").cycle_max, 95)
        self.assertEqual(Variete.objects.get(nom="Xéewel Gi").cycle_min, 75)
        self.assertEqual(Variete.objects.filter(culture__code="mil").count(), 7)
        self.assertEqual(Variete.objects.filter(culture__code="arachide").count(), 19)


class MaisDeBoutEnBout(TestCase):
    """Campagne de maïs créée par l'API, puis routes /api/pauses/ et /api/recolte/ (météo simulée)."""

    def setUp(self):
        from django.contrib.auth import get_user_model
        from rest_framework.test import APIClient
        from exploitation.models import Parcelle, Variete
        u = get_user_model().objects.create_user(email="ma@test.sn", password="x" * 12, prenom="M", nom="A",
                                                 telephone="+221770000002")
        self.client = APIClient()
        self.client.force_authenticate(u)
        self.parcelle = Parcelle.objects.create(utilisateur=u, nom="P", latitude=14.15, longitude=-16.07)
        self.noor = Variete.objects.get(nom="Noor 96")
        self.semis = date.today() - timedelta(days=60)
        if self.semis < date(self.semis.year, 5, 1):
            self.skipTest("hors saison : le semis simulé tomberait avant le 1er mai")

    def creer(self):
        r = self.client.post("/api/exploitation/campagnes/", {
            "parcelle": self.parcelle.id, "variete": self.noor.id, "date_semis": self.semis.isoformat()})
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(r.data["culture"], "mais")
        self.assertEqual(r.data["cycle_jours"], 80)
        return r.data["id"]

    def test_pauses_utilise_les_parametres_du_mais(self):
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
        self.assertEqual(r.data["culture"], "mais")
        self.assertEqual(r.data["periode_sensible"], [36, 61])
        self.assertLessEqual(r.data["situation"]["racines_m"], 1.0)

    def test_recolte_du_mais_utilise_la_regle_des_cereales(self):
        from unittest.mock import patch
        from alerte_recolte import views
        idc = self.creer()
        reponses = {"pluviometrie": {"ok": True, "pluie_jour": 0.0}, "meteo": {"ok": True, "previsions": []}}
        with patch.object(views, "appeler", side_effect=lambda n, lat, lon: reponses[n]), \
             patch.object(views.RecolteView, "_wrsi", return_value=None):
            r = self.client.get(f"/api/recolte/?campagne={idc}")
        self.assertEqual(r.status_code, 200, r.data)
        self.assertTrue(r.data["ok"], r.data)
        self.assertIn("statut", r.data)
        self.assertNotIn("gousse", str(r.data).lower())  # aucune règle de l'arachide reprise


class AdaptationMais(TestCase):
    """Classement des variétés de maïs pour une parcelle (route varietes/adaptees/?culture=mais)."""

    def setUp(self):
        from django.contrib.auth import get_user_model
        from rest_framework.test import APIClient
        from exploitation.models import Parcelle
        u = get_user_model().objects.create_user(email="mb@test.sn", password="x" * 12, prenom="A", nom="B",
                                                 telephone="+221770000003")
        self.client = APIClient()
        self.client.force_authenticate(u)
        self.parcelle = Parcelle.objects.create(utilisateur=u, nom="P", latitude=14.15, longitude=-16.07)

    def lire(self, culture):
        r = self.client.get(f"/api/exploitation/varietes/adaptees/?parcelle={self.parcelle.id}&culture={culture}")
        self.assertEqual(r.status_code, 200, r.data)
        return {v["nom"]: v for v in r.data["varietes"]}

    def test_huit_varietes_avec_fenetre_de_semis(self):
        mais = self.lire("mais")
        self.assertEqual(len(mais), 8)
        self.assertTrue(all(v["culture"] == "mais" for v in mais.values()))
        self.assertTrue(all(v["dernier_semis"] for v in mais.values()))  # cycles 80, 95 et 100 j couverts
        self.assertIsNone(mais["Jaboot"]["floraison_50"])
        self.assertEqual(mais["Jaboot"]["hauteur_cm"], 200)

    def test_rendement_et_zones_du_catalogue(self):
        mais = self.lire("mais")
        self.assertEqual(mais["Jaboot"]["rendement_t_ha"], 4.0)    # 3 – 4 t/ha
        self.assertEqual(mais["Doo Mer"]["rendement_t_ha"], 2.5)   # 2,5 t/ha
        self.assertEqual(mais["Gaaw Na"]["zone_statut"], "citee")  # Fatick, Kaolack
        self.assertIn("Kaolack", " ".join(mais["Gaaw Na"]["raisons"]))

    def test_autres_cultures_inchangees(self):
        self.assertEqual(len(self.lire("arachide")), 19)
        self.assertEqual(len(self.lire("mil")), 7)
        r = self.client.get(f"/api/exploitation/varietes/adaptees/?parcelle={self.parcelle.id}&culture=riz")
        self.assertEqual(r.status_code, 400)
