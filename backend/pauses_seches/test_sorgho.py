"""Tests du sorgho : paramètres, période sensible, chargement des variétés, classement par zone, API."""
from datetime import date, timedelta

from django.test import SimpleTestCase, TestCase

from . import cultures, pauses

SORGHO = cultures.CULTURES["sorgho"]


class ParametresSorgho(SimpleTestCase):
    def test_stades_a_l_echelle_du_cycle(self):
        self.assertEqual(pauses.fins_stades(90, SORGHO), [14, 40, 68, 90])
        self.assertEqual(pauses.fins_stades(105, SORGHO), [17, 46, 80, 105])

    def test_kc(self):
        self.assertAlmostEqual(pauses.kc_du_jour(5, 90, SORGHO), 0.30)
        self.assertAlmostEqual(pauses.kc_du_jour(50, 90, SORGHO), 1.05)
        self.assertAlmostEqual(pauses.kc_du_jour(90, 90, SORGHO), 0.55)

    def test_racines(self):
        self.assertAlmostEqual(pauses.profondeur_racines(0, 90, SORGHO), 0.20)
        self.assertAlmostEqual(pauses.profondeur_racines(80, 90, SORGHO), 2.00)

    def test_fraction_d_epuisement(self):
        self.assertAlmostEqual(SORGHO.p, 0.55)

    def test_periode_sensible_est_la_mi_saison(self):
        attendu = {"CE 151-262": (41, 68), "CE 180-33": (41, 68), "CE 145-66": (45, 76), "CE 196-7-2-1": (45, 76),
                   "Faourou": (47, 80), "Darou": (47, 80), "F2-20": (49, 84), "Nguinthe": (49, 84),
                   "Nganda": (49, 84)}
        for nom, periode in attendu.items():
            self.assertEqual(cultures.periode_sensible("sorgho", nom), periode, nom)

    def test_jour_des_50_pour_cent_de_panicules_et_mi_saison(self):
        """La mi-saison FAO (proportionnelle au cycle) contient le jour des 50 % de panicules du catalogue,
        sauf pour deux variétés dont la floraison est tardive par rapport au cycle : limite connue du choix
        « période sensible = mi-saison »."""
        hors = {}
        for v in cultures.varietes("sorgho"):
            debut, fin = cultures.periode_sensible("sorgho", v["nom"])
            jour = int(v["floraison_50"])
            if not debut <= jour <= fin:
                hors[v["nom"]] = (jour, (debut, fin))
        self.assertEqual(hors, {"CE 180-33": (70, (41, 68)), "F2-20": (85, (49, 84))})

    def test_variete_inconnue(self):
        with self.assertRaises(ValueError):
            cultures.periode_sensible("sorgho", "inconnue")

    def test_catalogue_json(self):
        v = {x["nom"]: x for x in cultures.varietes("sorgho")}
        self.assertEqual(len(v), 9)
        self.assertEqual((v["Faourou"]["cycle_min"], v["Faourou"]["cycle_max"]), (105, 105))
        self.assertEqual((v["CE 151-262"]["cycle_max"], v["F2-20"]["cycle_max"]), (90, 110))
        self.assertEqual(v["CE 180-33"]["hauteur_cm"], 200)  # intervalle 180 – 200 cm : valeur haute
        self.assertTrue(all(x["resistance_secheresse"] is None for x in v.values()))  # absente du catalogue


class BilanSorgho(SimpleTestCase):
    def test_bilan_et_alerte_avec_les_parametres_du_sorgho(self):
        semis = date(2026, 7, 1)
        debut = date(2026, 5, 1)
        fin = semis + timedelta(days=90)
        dates = [debut + timedelta(days=i) for i in range((fin - debut).days + 1)]
        jours = pauses.bilan({d: 0.0 for d in dates}, {d: 5.0 for d in dates}, semis, 90, 100, 68, SORGHO)
        a = pauses.evaluer_alerte(jours, semis + timedelta(days=50), semis, 90, SORGHO,
                                  cultures.periode_sensible("sorgho", "CE 151-262"))
        self.assertEqual(a["etat"], "alerte")
        self.assertTrue(a["periode_sensible"])


class ChargementSorgho(TestCase):
    def test_migration_charge_les_9_varietes_sans_toucher_aux_autres_cultures(self):
        from exploitation.models import Variete
        self.assertEqual(Variete.objects.filter(culture__code="sorgho").count(), 9)
        self.assertEqual(Variete.objects.get(nom="Faourou").cycle_max, 105)
        self.assertEqual(Variete.objects.get(nom="CE 151-262").cycle_min, 90)
        self.assertEqual(Variete.objects.filter(culture__code="mais").count(), 8)
        self.assertEqual(Variete.objects.filter(culture__code="mil").count(), 7)
        self.assertEqual(Variete.objects.filter(culture__code="arachide").count(), 19)


class SorghoDeBoutEnBout(TestCase):
    """Campagne de sorgho créée par l'API, puis routes /api/pauses/ et /api/recolte/ (météo simulée)."""

    def setUp(self):
        from django.contrib.auth import get_user_model
        from rest_framework.test import APIClient
        from exploitation.models import Parcelle, Variete
        u = get_user_model().objects.create_user(email="so@test.sn", password="x" * 12, prenom="S", nom="O",
                                                 telephone="+221770000004")
        self.client = APIClient()
        self.client.force_authenticate(u)
        self.parcelle = Parcelle.objects.create(utilisateur=u, nom="P", latitude=14.15, longitude=-16.07)
        self.faourou = Variete.objects.get(nom="Faourou")
        self.semis = date.today() - timedelta(days=60)
        if self.semis < date(self.semis.year, 5, 1):
            self.skipTest("hors saison : le semis simulé tomberait avant le 1er mai")

    def creer(self):
        r = self.client.post("/api/exploitation/campagnes/", {
            "parcelle": self.parcelle.id, "variete": self.faourou.id, "date_semis": self.semis.isoformat()})
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(r.data["culture"], "sorgho")
        self.assertEqual(r.data["cycle_jours"], 105)
        return r.data["id"]

    def test_pauses_utilise_les_parametres_du_sorgho(self):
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
        self.assertEqual(r.data["culture"], "sorgho")
        self.assertEqual(r.data["periode_sensible"], [47, 80])
        self.assertLessEqual(r.data["situation"]["racines_m"], 2.0)

    def test_recolte_du_sorgho_utilise_la_regle_des_cereales(self):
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


class AdaptationSorgho(TestCase):
    """Classement des variétés de sorgho pour une parcelle (route varietes/adaptees/?culture=sorgho)."""

    def setUp(self):
        from django.contrib.auth import get_user_model
        from rest_framework.test import APIClient
        from exploitation.models import Parcelle
        u = get_user_model().objects.create_user(email="sb@test.sn", password="x" * 12, prenom="A", nom="B",
                                                 telephone="+221770000005")
        self.client = APIClient()
        self.client.force_authenticate(u)
        self.parcelle = Parcelle.objects.create(utilisateur=u, nom="P", latitude=14.15, longitude=-16.07)

    def lire(self, culture):
        r = self.client.get(f"/api/exploitation/varietes/adaptees/?parcelle={self.parcelle.id}&culture={culture}")
        self.assertEqual(r.status_code, 200, r.data)
        return {v["nom"]: v for v in r.data["varietes"]}

    def test_neuf_varietes_avec_fenetre_de_semis(self):
        sorgho = self.lire("sorgho")
        self.assertEqual(len(sorgho), 9)
        self.assertTrue(all(v["culture"] == "sorgho" for v in sorgho.values()))
        self.assertTrue(all(v["dernier_semis"] for v in sorgho.values()))  # cycles 90, 100, 105 et 110 j couverts
        self.assertEqual(sorgho["Faourou"]["floraison_50"], "70")
        self.assertEqual(sorgho["Faourou"]["photosensibilite"], "Absente")
        self.assertEqual(sorgho["Faourou"]["hauteur_cm"], 175)

    def test_rendement_pris_en_culture_pluviale(self):
        sorgho = self.lire("sorgho")
        self.assertEqual(sorgho["CE 151-262"]["rendement_t_ha"], 4.3)  # « Irriguée 5 – 6,5 ; Pluviale 2 – 4,3 »
        self.assertEqual(sorgho["F2-20"]["rendement_t_ha"], 5.3)       # 3 – 5,3 t/ha
        self.assertEqual(sorgho["Nguinthe"]["rendement_t_ha"], 3.0)    # 2 – 3 t/ha

    def test_zones_en_millimetres_de_pluie_donc_non_precisees(self):
        sorgho = self.lire("sorgho")
        self.assertTrue(all(v["zone_statut"] == "non_precisee" for v in sorgho.values()))
        self.assertIn("600 et 800 mm", sorgho["Faourou"]["zones"])

    def test_autres_cultures_inchangees(self):
        self.assertEqual(len(self.lire("arachide")), 19)
        self.assertEqual(len(self.lire("mil")), 7)
        self.assertEqual(len(self.lire("mais")), 8)
        r = self.client.get(f"/api/exploitation/varietes/adaptees/?parcelle={self.parcelle.id}&culture=riz")
        self.assertEqual(r.status_code, 400)
