from datetime import date
from pathlib import Path
from unittest.mock import patch

import pandas as pd
from django.core.cache import cache
from django.test import SimpleTestCase, override_settings
from rest_framework.test import APIRequestFactory, force_authenticate

from exploitation import adaptation

from .conseil import etude
from .parcelle import calculer, carre, modele_pour
from .views import FonctionView

CSV = Path(__file__).resolve().parent.parent / "pluies_kaolack_chirps.csv"
NIORO = (13.75, -15.80)
LOIN = (16.03, -16.49)  # Saint-Louis


def pluie_kaolack():
    return pd.read_csv(CSV, index_col=0, parse_dates=True)["pluie_mm"]


@override_settings(FENETRE_PARCELLE=True)
class ParcelleTests(SimpleTestCase):
    def setUp(self):
        cache.clear()

    def test_meme_calcul_que_l_etude_enregistree(self):
        self.assertEqual(calculer(pluie_kaolack())["par_cycle"], etude()["par_cycle"])

    def test_deux_parcelles_voisines_partagent_le_carre(self):
        self.assertEqual(carre(13.76, -15.79), carre(13.79, -15.76))
        self.assertNotEqual(carre(13.76, -15.79), carre(13.81, -15.79))

    def test_parcelle_calculee_une_seule_fois(self):
        with patch("alerte_debut.parcelle.pluies_chirps", return_value=pluie_kaolack()) as f:
            modele, origine = modele_pour(13.76, -15.79)
            modele_pour(13.79, -15.76)
        self.assertEqual(origine, "parcelle")
        self.assertIn("90", modele["par_cycle"])
        self.assertEqual(f.call_count, 1)

    def test_earth_engine_en_panne(self):
        with patch("alerte_debut.parcelle.pluies_chirps", side_effect=RuntimeError("panne")) as f:
            self.assertEqual(modele_pour(14.15, -16.07), (etude(), "kaolack"))
            self.assertEqual(modele_pour(*NIORO), (None, None))
            self.assertEqual(modele_pour(*NIORO), (None, None))
        self.assertEqual(f.call_count, 2)  # la panne n'est pas retentée aussitôt

    def test_serie_incomplete_refusee(self):
        with patch("alerte_debut.parcelle.pluies_chirps", return_value=pluie_kaolack()[:"2000-12-31"]):
            self.assertEqual(modele_pour(*NIORO), (None, None))

    def test_loin_de_la_region_rien_n_est_telecharge(self):
        with patch("alerte_debut.parcelle.pluies_chirps") as f:
            self.assertEqual(modele_pour(*LOIN), (None, None))
        f.assert_not_called()

    def test_le_conseil_de_semis_suit_la_parcelle(self):
        requete = APIRequestFactory().get("/api/fonctions/semis/?lat=13.75&lon=-15.80&cycle=90")
        force_authenticate(requete, user=type("U", (), {"is_authenticated": True, "pk": 1})())
        semis = {"ok": True, "etat": "attente", "jours_manquants": 0}
        with patch("alerte_debut.parcelle.pluies_chirps", return_value=pluie_kaolack()), \
             patch("alerte_debut.views.appeler", return_value=semis), patch("alerte_debut.views.date") as d:
            d.today.return_value = date(2026, 7, 1)
            reponse = FonctionView.as_view()(requete, nom="semis")
        self.assertEqual(reponse.data["conseil"]["origine"], "parcelle")
        self.assertEqual(reponse.data["conseil"]["dernier_semis"], "07-16")

    def test_varietes_classees_a_nioro(self):
        variete = {"nom": "Essai", "culture": "arachide", "cycle_max": 90, "zones": "",
                   "resistance_secheresse": "absente"}
        with patch("alerte_debut.parcelle.pluies_chirps", return_value=pluie_kaolack()):
            r = adaptation.classer(*NIORO, [variete])
        self.assertEqual((r["zone"]["nom"], r["zone"]["origine_pluies"]), ("Kaolack", "parcelle"))
        self.assertTrue(r["varietes"][0]["raisons"][-1].startswith("Pour votre parcelle"))
