from pathlib import Path
from unittest import skipUnless
from unittest.mock import patch

import pandas as pd
from django.test import SimpleTestCase
from rest_framework.test import APIRequestFactory

from . import fenetre
from .views import FenetreSemisView

BASE = Path(__file__).resolve().parent.parent
CSV_PLUIE = BASE / "pluies_kaolack_chirps.csv"


def annee_serie(annee=2001, defaut=0.0, periodes=()):
    """Série journalière du 1er mai au 31 décembre. `periodes` : (début, fin, mm) "MM-JJ"."""
    idx = pd.date_range(f"{annee}-05-01", f"{annee}-12-31", freq="D")
    s = pd.Series(defaut, index=idx, dtype="float64")
    for debut, fin, mm in periodes:
        s[f"{annee}-{debut}":f"{annee}-{fin}"] = mm
    return s


def pluvieuse_jusqu_au(fin, annee=2001):
    """5 mm tous les jours jusqu'à `fin`, puis aucune pluie."""
    return annee_serie(annee, 0.0, [("05-01", fin, 5.0)])


class TestFinDeSaison(SimpleTestCase):
    def test_derniere_pluie_avant_la_pause(self):
        fin = fenetre.fin_de_saison(pluvieuse_jusqu_au("10-10"), 2001)
        self.assertEqual(fin, pd.Timestamp("2001-10-10"))

    def test_pause_commencee_avant_le_15_septembre_ignoree(self):
        # sec du 1er au 22 septembre (pause qui débute avant le 15), pluie jusqu'au 5 octobre
        p = annee_serie(2001, 0.0, [("05-01", "08-31", 5.0), ("09-23", "10-05", 5.0)])
        self.assertEqual(fenetre.fin_de_saison(p, 2001), pd.Timestamp("2001-10-05"))

    def test_pause_de_19_jours_ne_suffit_pas(self):
        # 19 jours secs puis une pluie, puis la vraie pause
        p = annee_serie(2001, 0.0, [("05-01", "09-30", 5.0), ("10-20", "10-20", 5.0)])
        self.assertEqual(fenetre.fin_de_saison(p, 2001), pd.Timestamp("2001-10-20"))

    def test_aucune_pause_leve_une_erreur(self):
        with self.assertRaises(ValueError):
            fenetre.fin_de_saison(annee_serie(2001, 5.0), 2001)

    def test_jour_manquant_leve_une_erreur(self):
        p = pluvieuse_jusqu_au("10-10").drop(pd.Timestamp("2001-07-04"))
        with self.assertRaises(ValueError):
            fenetre.fin_de_saison(p, 2001)

    def test_valeur_absente_leve_une_erreur(self):
        p = pluvieuse_jusqu_au("10-10")
        p["2001-07-04"] = float("nan")
        with self.assertRaises(ValueError):
            fenetre.fin_de_saison(p, 2001)


class TestReussite(SimpleTestCase):
    def reussit(self, serie, date, cycle=90):
        return bool(fenetre.reussites_annee(serie, 2001, cycle, [date])[0])

    def test_pause_de_20_jours_apres_le_semis_est_un_faux_depart(self):
        p = annee_serie(2001, 5.0)
        p["2001-06-21":"2001-07-10"] = 0.0          # 20 jours secs
        p["2001-10-11":] = 0.0                       # fin de saison le 10 octobre
        self.assertFalse(self.reussit(p, "06-20"))

    def test_pause_de_19_jours_n_est_pas_un_faux_depart(self):
        p = annee_serie(2001, 5.0)
        p["2001-06-21":"2001-07-09"] = 0.0          # 19 jours secs
        p["2001-10-11":] = 0.0
        self.assertTrue(self.reussit(p, "06-20"))

    def test_pause_qui_deborde_des_30_jours_ne_compte_pas(self):
        # semis le 20 juin : la fenêtre va jusqu'au 20 juillet.
        p = annee_serie(2001, 5.0)
        p["2001-10-11":] = 0.0
        p["2001-07-02":"2001-07-21"] = 0.0          # 20 jours, finit le 21 juillet : déborde
        self.assertTrue(self.reussit(p, "06-20"))
        q = annee_serie(2001, 5.0)
        q["2001-10-11":] = 0.0
        q["2001-07-01":"2001-07-20"] = 0.0          # 20 jours, finit le 20 juillet : tient
        self.assertFalse(self.reussit(q, "06-20"))

    def test_fermeture_du_semis(self):
        p = pluvieuse_jusqu_au("10-10")             # fin de saison : 10 octobre
        self.assertTrue(self.reussit(p, "07-10", 90))    # 10 juillet + 90 j = 8 octobre
        self.assertFalse(self.reussit(p, "07-20", 90))   # 20 juillet + 90 j = 18 octobre


class TestTaux(SimpleTestCase):
    def test_taux_sur_deux_annees(self):
        a = pluvieuse_jusqu_au("10-10", 2001)       # fin de saison : 10 octobre
        b = pluvieuse_jusqu_au("09-20", 2002)       # fin de saison : 20 septembre
        pluie = pd.concat([a, b])
        # semis le 20 juin, cycle de 100 jours : 28 septembre
        taux = fenetre.taux_par_date(pluie, 100, [2001, 2002], ["06-20"])
        self.assertEqual(taux["06-20"], 0.5)


class TestClassement(SimpleTestCase):
    def test_limites_des_seuils(self):
        self.assertEqual(fenetre.classer_date(0.95), "ideale")
        self.assertEqual(fenetre.classer_date(0.949), "tolerable")
        self.assertEqual(fenetre.classer_date(0.80), "tolerable")
        self.assertEqual(fenetre.classer_date(0.799), "non_conseille")

    def test_intervalles(self):
        dates = ["06-01", "06-02", "06-03", "06-04", "06-05", "06-06", "06-07"]
        taux = pd.Series([0.70, 0.80, 0.90, 0.95, 0.99, 0.90, 0.50], index=dates)
        f = fenetre.fenetres(taux)
        self.assertEqual(f["ideale"], [["06-04", "06-05"]])
        self.assertEqual(f["tolerable"], [["06-02", "06-03"], ["06-06", "06-06"]])


class TestEpuisement(SimpleTestCase):
    def et0_constante(self, mm=5.0):
        return annee_serie(2001, mm)

    def test_date_d_epuisement(self):
        # réserve = 88 mm/m x 0,25 m = 22 mm, pleine à la fin de saison (10 octobre).
        # Ensuite perte de 0,6 x 5 = 3 mm/j : 22 -> 1 mm après 7 jours, nul le 8e jour.
        d = fenetre.date_epuisement(pluvieuse_jusqu_au("10-10"), self.et0_constante(), 2001, 88.0, 0.6)
        self.assertEqual(d, pd.Timestamp("2001-10-18"))

    def test_kc_plus_fort_epuise_plus_tot(self):
        p, e = pluvieuse_jusqu_au("10-10"), self.et0_constante()
        tard = fenetre.date_epuisement(p, e, 2001, 88.0, 0.55)
        tot = fenetre.date_epuisement(p, e, 2001, 88.0, 0.80)
        self.assertLess(tot, tard)

    def test_sol_plus_reserve_epuise_plus_tard(self):
        p, e = pluvieuse_jusqu_au("10-10"), self.et0_constante()
        self.assertLess(fenetre.date_epuisement(p, e, 2001, 88.0, 0.6),
                        fenetre.date_epuisement(p, e, 2001, 146.7, 0.6))

    def test_et0_manquante_leve_une_erreur(self):
        e = self.et0_constante()
        e["2001-08-01"] = float("nan")
        with self.assertRaises(ValueError):
            fenetre.date_epuisement(pluvieuse_jusqu_au("10-10"), e, 2001, 88.0, 0.6)


@skipUnless(CSV_PLUIE.exists(), "pluies_kaolack_chirps.csv absent")
class TestReferenceChirps(SimpleTestCase):
    """Résultats de l'étude (CHIRPS, 1984-2025, seuils 95 % et 80 %) : le moteur doit les retrouver."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.pluie = pd.read_csv(CSV_PLUIE, index_col=0, parse_dates=True)["pluie_mm"]

    def test_fin_de_saison_2022_2023_2024(self):
        fins = {a: fenetre.fin_de_saison(self.pluie, a).strftime("%m-%d") for a in (2022, 2023, 2024)}
        self.assertEqual(fins, {2022: "10-25", 2023: "10-14", 2024: "10-31"})

    def test_fenetre_fleur11_90_jours(self):
        taux = fenetre.taux_par_date(self.pluie, 90, range(1984, 2026))
        f = fenetre.fenetres(taux)
        self.assertEqual(f["ideale"][-1], ["06-19", "07-06"])
        self.assertEqual(f["tolerable"][-1], ["07-07", "07-16"])


class TestVue(SimpleTestCase):
    MODELE = {
        "meta": {"annees": [1984, 2025]},
        "epuisement": {"sableux": {"mediane": "10-29"}},
        "varietes": {"fleur11_90": {
            "libelle": "Fleur 11 (90 j)", "cycle_jours": 90,
            "ideale": [["06-19", "07-06"]], "tolerable": [["07-07", "07-16"]],
            "taux": {"06-25": 100.0, "07-10": 88.1, "07-25": 40.0}}},
    }

    def appeler(self, query=""):
        req = APIRequestFactory().get("/api/alerte/fenetre/" + query)
        with patch("alerte_debut.views.charger_modele", return_value=self.MODELE):
            return FenetreSemisView.as_view()(req)

    def test_liste_des_varietes(self):
        r = self.appeler()
        self.assertEqual(r.data["varietes"], {"fleur11_90": "Fleur 11 (90 j)"})

    def test_variete_inconnue(self):
        self.assertEqual(self.appeler("?variete=xx").status_code, 404)

    def test_classes_du_jour(self):
        for jour, classe in (("06-25", "ideale"), ("07-10", "tolerable"), ("07-25", "non_conseille")):
            r = self.appeler(f"?variete=fleur11_90&date={jour}")
            self.assertEqual(r.data["aujourdhui"]["classe"], classe)

    def test_hors_periode(self):
        r = self.appeler("?variete=fleur11_90&date=12-01")
        self.assertEqual(r.data["aujourdhui"]["classe"], "hors_periode_etudiee")

    def test_fichier_absent(self):
        req = APIRequestFactory().get("/api/alerte/fenetre/")
        with patch("alerte_debut.views.charger_modele", side_effect=FileNotFoundError):
            self.assertEqual(FenetreSemisView.as_view()(req).status_code, 503)