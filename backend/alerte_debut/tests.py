from datetime import date
from unittest.mock import patch

import pandas as pd
from django.test import SimpleTestCase
from rest_framework.test import APIRequestFactory

from .regles import evaluer
from .views import AlerteSemisView


def serie(valeurs, debut="2026-05-01"):
    idx = pd.date_range(debut, periods=len(valeurs), freq="D")
    return pd.Series(valeurs, index=idx, dtype="float64")


class TestRegles(SimpleTestCase):
    def test_attente(self):
        r = evaluer(serie([0] * 40))
        self.assertEqual(r["etat"], "attente")
        self.assertIsNone(r["debut"])

    def test_semis_possible(self):
        r = evaluer(serie([0] * 10 + [25] + [2] * 10))
        self.assertEqual(r["etat"], "semis_possible")
        self.assertEqual(r["debut"], "2026-05-11")

    def test_saison_confirmee(self):
        r = evaluer(serie([0] * 10 + [25] + [2] * 35))
        self.assertEqual(r["etat"], "saison_confirmee")

    def test_faux_depart(self):
        r = evaluer(serie([0] * 10 + [25] + [0] * 25))
        self.assertEqual(r["etat"], "faux_depart")
        self.assertEqual(r["faux_departs"], ["2026-05-11"])

    def test_faux_depart_puis_vrai_debut(self):
        r = evaluer(serie([0] * 5 + [25] + [0] * 22 + [30] + [2] * 35))
        self.assertEqual(r["faux_departs"], ["2026-05-06"])
        self.assertEqual(r["debut"], "2026-05-29")
        self.assertEqual(r["etat"], "saison_confirmee")

    def test_profils_differents(self):
        # pause de 10 jours : acceptée par ANACIM (20 j), faux départ pour Sivakumar (7 j)
        p = serie([0] * 5 + [25] + [0] * 10 + [2] * 30)
        self.assertEqual(evaluer(p, "anacim")["etat"], "saison_confirmee")
        self.assertEqual(evaluer(p, "sivakumar")["etat"], "faux_depart")


class TestVue(SimpleTestCase):
    def appeler(self, jour, pluies=None):
        req = APIRequestFactory().get("/api/alerte/semis/")
        with patch("alerte_debut.views.date") as d, \
             patch("alerte_debut.views.pluies_recentes", return_value=pluies):
            d.today.return_value = jour
            return AlerteSemisView.as_view()(req).data

    def test_hors_saison(self):
        self.assertEqual(self.appeler(date(2026, 11, 24))["etat"], "hors_saison")

    def test_en_saison(self):
        data = self.appeler(date(2026, 6, 15), serie([0] * 10 + [25] + [2] * 10))
        self.assertEqual(data["etat"], "semis_possible")