from datetime import date, timedelta

from django.test import SimpleTestCase

from .config import RECOLTE
from .regles import bilan_eau, classe_wrsi, controle_pluie, evaluer_recolte

SEMIS = date(2026, 7, 1)        # cycle de 90 jours : maturité le 29 septembre
MATURITE = date(2026, 9, 29)


def prevoir(debut, mms):
    return [{"date": (debut + timedelta(days=k)).isoformat(), "mm": mm}
            for k, mm in enumerate(mms)]


def evaluer(jour, pluie_auj=0.0, mms=(0.0, 0.0, 0.0), wrsi=None):
    return evaluer_recolte(SEMIS, 90, pluie_auj, prevoir(jour + timedelta(days=1), mms),
                           wrsi=wrsi, aujourdhui=jour)


class TestStatut(SimpleTestCase):
    def test_croissance(self):
        r = evaluer(date(2026, 8, 15))
        self.assertEqual(r["statut"], "croissance")
        self.assertEqual(r["date_maturite"], "2026-09-29")

    def test_limites_de_l_approche(self):
        self.assertEqual(evaluer(date(2026, 9, 18))["statut"], "croissance")
        self.assertEqual(evaluer(date(2026, 9, 19))["statut"], "approche")   # 10 jours avant
        self.assertEqual(evaluer(date(2026, 9, 28))["statut"], "approche")
        self.assertEqual(evaluer(MATURITE)["statut"], "maturite")            # jour de maturité

    def test_compteurs(self):
        r = evaluer(date(2026, 9, 25))
        self.assertEqual(r["jours_avant_maturite"], 4)
        r = evaluer(date(2026, 10, 4))
        self.assertEqual(r["jours_depuis_maturite"], 5)
        self.assertEqual(r["jours_avant_maturite"], 0)

    def test_approche_annonce_le_test(self):
        r = evaluer(date(2026, 9, 25))
        self.assertIn("intérieur de la coque", r["message"])
        self.assertEqual(r["test_maturite"]["seuil_pct"], 70)


class TestMaturite(SimpleTestCase):
    def test_bon_moment(self):
        r = evaluer(MATURITE, wrsi=0.90)
        self.assertEqual(r["niveau"], "bon")
        self.assertIn("Bon moment", r["message"])
        self.assertIn("intérieur de la coque", r["message"])

    def test_bon_moment_sans_bilan_hydrique(self):
        r = evaluer(MATURITE, wrsi=None)
        self.assertEqual(r["niveau"], "bon")
        self.assertFalse(r["eau"]["disponible"])

    def test_pluie_aujourdhui(self):
        r = evaluer(MATURITE, pluie_auj=3.0)
        self.assertEqual(r["niveau"], "attention")
        self.assertTrue(r["pluie"]["annoncee"])
        self.assertEqual(r["pluie"]["premier_jour_pluvieux"], "2026-09-29")

    def test_pluie_dans_trois_jours(self):
        r = evaluer(MATURITE, mms=(0.0, 0.0, 12.0))
        self.assertTrue(r["pluie"]["annoncee"])
        self.assertEqual(r["pluie"]["premier_jour_pluvieux"], "2026-10-02")
        self.assertIn("2 octobre", r["message"])
        self.assertIn("Attendez un créneau sec", r["message"])

    def test_pluie_au_dela_de_4_jours_ne_compte_pas(self):
        r = evaluer_recolte(SEMIS, 90, 0.0, prevoir(date(2026, 9, 30), [0, 0, 0, 20]),
                            aujourdhui=MATURITE)
        self.assertFalse(r["pluie"]["annoncee"])
        self.assertEqual(r["niveau"], "bon")

    def test_pluie_juste_sous_le_seuil(self):
        seuil = RECOLTE["pluie_jour_mm"]
        self.assertEqual(evaluer(MATURITE, mms=(seuil - 0.1, 0.0, 0.0))["niveau"], "bon")
        self.assertEqual(evaluer(MATURITE, mms=(seuil, 0.0, 0.0))["niveau"], "attention")

    def test_prevision_incomplete_jamais_bon(self):
        r = evaluer_recolte(SEMIS, 90, 0.0, prevoir(date(2026, 9, 30), [0.0]), aujourdhui=MATURITE)
        self.assertFalse(r["pluie"]["prevision_complete"])
        self.assertEqual(r["niveau"], "attention")
        self.assertIn("vérifiez la météo", r["message"])

    def test_pluie_inconnue_jamais_seche(self):
        r = evaluer_recolte(SEMIS, 90, None, prevoir(date(2026, 9, 30), [0.0, 0.0, 0.0]),
                            aujourdhui=MATURITE)
        self.assertFalse(r["pluie"]["prevision_complete"])
        self.assertNotEqual(r["niveau"], "bon")

    def test_manque_d_eau_ne_bloque_pas_l_alerte(self):
        r = evaluer(MATURITE, wrsi=0.60)
        self.assertEqual(r["statut"], "maturite")
        self.assertEqual(r["niveau"], "attention")
        self.assertFalse(r["eau"]["suffisante"])
        self.assertIn("ne retardez pas la récolte", r["message"])
        self.assertIn("aflatoxine", r["message"])

    def test_manque_d_eau_et_pluie(self):
        r = evaluer(MATURITE, mms=(15.0, 0.0, 0.0), wrsi=0.60)
        self.assertIn("Attendez un créneau sec", r["message"])
        self.assertIn("aflatoxine", r["message"])

    def test_retard_apres_maturite(self):
        r = evaluer(date(2026, 10, 15), wrsi=0.90)
        self.assertEqual(r["statut"], "retard")
        self.assertEqual(r["jours_depuis_maturite"], 16)


class TestRetard(SimpleTestCase):
    def test_limites_du_retard(self):
        n, f = RECOLTE["retard_jours"], RECOLTE["fin_campagne_jours"]
        self.assertEqual(evaluer(MATURITE + timedelta(days=n))["statut"], "maturite")
        self.assertEqual(evaluer(MATURITE + timedelta(days=n + 1))["statut"], "retard")
        self.assertEqual(evaluer(MATURITE + timedelta(days=f))["statut"], "retard")
        self.assertEqual(evaluer(MATURITE + timedelta(days=f + 1))["statut"], "campagne_terminee")

    def test_retard_jamais_bon_moment(self):
        r = evaluer(date(2026, 10, 15), wrsi=0.90)
        self.assertEqual(r["niveau"], "attention")
        self.assertNotIn("Bon moment", r["message"])
        self.assertIn("en retard de 16 jours", r["message"])
        self.assertIn("aflatoxine", r["message"])

    def test_retard_avec_pluie_annoncee(self):
        r = evaluer(date(2026, 10, 15), mms=(12.0, 0.0, 0.0))
        self.assertIn("premier créneau sec", r["message"])

    def test_campagne_terminee_le_cas_de_decembre(self):
        # Semis du 1er juillet, cycle de 90 jours, consulté le 16 décembre
        r = evaluer(date(2026, 12, 16), wrsi=0.90)
        self.assertEqual(r["statut"], "campagne_terminee")
        self.assertNotEqual(r["niveau"], "bon")
        self.assertNotIn("Bon moment", r["message"])
        self.assertIn("campagne est sans doute terminée", r["message"])
        self.assertEqual(r["jours_depuis_maturite"], 78)

    def test_regle_expose_les_seuils(self):
        r = evaluer(MATURITE)
        self.assertEqual(r["regle"]["retard_jours"], RECOLTE["retard_jours"])
        self.assertEqual(r["regle"]["fin_campagne_jours"], RECOLTE["fin_campagne_jours"])


class TestEau(SimpleTestCase):
    def test_classes_fews_net(self):
        attendu = {0.40: "échec", 0.50: "mauvais", 0.59: "mauvais", 0.60: "médiocre",
                   0.79: "médiocre", 0.80: "moyen", 0.94: "moyen", 0.95: "bon",
                   0.98: "bon", 0.99: "très bon", 1.0: "très bon"}
        for wrsi, classe in attendu.items():
            self.assertEqual(classe_wrsi(wrsi), classe, wrsi)

    def test_seuil_assez_d_eau(self):
        self.assertTrue(bilan_eau(RECOLTE["wrsi_suffisant"])["suffisante"])
        self.assertFalse(bilan_eau(RECOLTE["wrsi_suffisant"] - 0.01)["suffisante"])

    def test_bilan_indisponible(self):
        self.assertIsNone(bilan_eau(None)["suffisante"])

    def test_controle_pluie_compte_n_jours(self):
        r = controle_pluie(0.0, prevoir(date(2026, 9, 30), [0, 0, 0, 0]), MATURITE)
        self.assertEqual(r["jours_connus"], RECOLTE["sechage_jours"])
        self.assertTrue(r["complet"])