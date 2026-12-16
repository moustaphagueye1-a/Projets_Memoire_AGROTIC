from datetime import date, timedelta
from unittest.mock import patch

from django.core.cache import cache
from django.test import SimpleTestCase
from rest_framework.test import APIRequestFactory, force_authenticate

from . import suivi
from .views import PausesView, VarietesView

AUJOURDHUI = date(2026, 8, 15)


class Personne:
    is_authenticated = True


def fausse_meteo(url, lat, lon, **periode):
    if "start_date" in periode:
        d, fin = date.fromisoformat(periode["start_date"]), date.fromisoformat(periode["end_date"])
    else:
        d = AUJOURDHUI - timedelta(days=periode["past_days"])
        fin = AUJOURDHUI + timedelta(days=periode["forecast_days"] - 1)
    jours = {}
    while d <= fin:
        jours[d] = (6.0, 4.5)
        d += timedelta(days=1)
    return jours


class TestApi(SimpleTestCase):
    def setUp(self):
        cache.clear()

    def appeler(self, vue=PausesView, **params):
        requete = APIRequestFactory().get("/api/pauses/", params)
        force_authenticate(requete, user=Personne())
        with patch("pauses_seches.views.date") as d, \
             patch.object(suivi, "_lire", fausse_meteo), \
             patch.object(suivi, "curve_number", return_value=(68, "GCN250")), \
             patch.object(suivi.zone, "appeler",
                          return_value={"ok": True, "reserve_utile": 88, "reserve_source": "CIRAD"}):
            d.today.return_value = AUJOURDHUI
            d.side_effect = lambda *a: date(*a)
            d.fromisoformat.side_effect = date.fromisoformat
            return vue.as_view()(requete)

    def valides(self, **autres):
        return {"lat": 14.15, "lon": -16.07, "variete": "55-33", "semis": "2026-07-10", **autres}

    def test_suivi_en_cours(self):
        r = self.appeler(**self.valides()).data
        self.assertTrue(r["ok"])
        self.assertEqual((r["cycle"], r["situation"]["jas"]), (80, 36))
        self.assertEqual(r["alerte"]["etat"], "aucune")
        self.assertEqual(sum(j["prevision"] for j in r["jours"]), 5)

    def test_cycle_termine(self):
        r = self.appeler(**self.valides(semis="2025-07-01")).data
        self.assertEqual(r["alerte"]["etat"], "cycle_termine")
        self.assertIsNone(r["situation"])

    def test_saisies_refusees(self):
        for faux in ({"variete": "inconnue"}, {"semis": "2026-09-01"}, {"semis": "2026-03-01"},
                     {"semis": "x"}, {"lat": "a"}):
            self.assertEqual(self.appeler(**self.valides(**faux)).status_code, 400, faux)

    def test_liste_des_varietes(self):
        self.assertEqual(len(self.appeler(VarietesView).data["varietes"]), 19)

    def test_connexion_obligatoire(self):
        r = PausesView.as_view()(APIRequestFactory().get("/api/pauses/"))
        self.assertIn(r.status_code, (401, 403))
