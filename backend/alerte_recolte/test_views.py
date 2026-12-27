from datetime import date, timedelta
from types import SimpleNamespace
from unittest.mock import patch

from django.test import SimpleTestCase
from rest_framework.test import APIRequestFactory, force_authenticate

from .views import RecolteView


def prevoir(debut, mms):
    return [{"date": (debut + timedelta(days=k)).isoformat(), "mm": mm}
            for k, mm in enumerate(mms)]


class TestRecolteView(SimpleTestCase):
    def appeler_vue(self, params, meteo=None, pluvio=None, connecte=True):
        requete = APIRequestFactory().get("/api/recolte/", params)
        if connecte:
            force_authenticate(requete, user=SimpleNamespace(is_authenticated=True))
        demain = date.today() + timedelta(days=1)
        reponses = {"meteo": meteo or {"ok": True, "previsions": prevoir(demain, [0.0, 0.0, 0.0])},
                    "pluviometrie": pluvio or {"ok": True, "pluie_jour": 0.0}}
        with patch("alerte_recolte.views.appeler",
                   side_effect=lambda nom, lat, lon: reponses[nom]):
            return RecolteView.as_view()(requete)

    def base(self, **extra):
        semis = (date.today() - timedelta(days=95)).isoformat()
        return {"lat": 14.15, "lon": -16.07, "semis": semis, "cycle": 90, **extra}

    def test_reponse_complete(self):
        r = self.appeler_vue(self.base())
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["statut"], "maturite")
        self.assertEqual(r.data["niveau"], "bon")

    def test_eau_du_sol_pour_l_arachide(self):
        modele = {"epuisement": {"sableux": {"mediane": "10-30"}, "fin": {"mediane": "11-01"}}}
        with patch("alerte_recolte.views.charger_modele", return_value=modele):
            r = self.appeler_vue(self.base())
        self.assertEqual(r.data["eau_sol"], {"sableux": "10-30", "fin": "11-01"})

    def test_connexion_obligatoire(self):
        self.assertIn(self.appeler_vue(self.base(), connecte=False).status_code, (401, 403))

    def test_parametres_obligatoires(self):
        for retirer in ("lat", "semis", "cycle"):
            params = self.base()
            params.pop(retirer)
            self.assertEqual(self.appeler_vue(params).status_code, 400, retirer)

    def test_valeurs_invalides(self):
        self.assertEqual(self.appeler_vue(self.base(semis="pas-une-date")).status_code, 400)
        self.assertEqual(self.appeler_vue(self.base(cycle=10)).status_code, 400)
        self.assertEqual(self.appeler_vue(self.base(lat=95)).status_code, 400)
        futur = (date.today() + timedelta(days=3)).isoformat()
        self.assertEqual(self.appeler_vue(self.base(semis=futur)).status_code, 400)

    def test_meteo_indisponible(self):
        r = self.appeler_vue(self.base(), meteo={"ok": False, "erreur": "panne"})
        self.assertEqual(r.status_code, 200)
        self.assertFalse(r.data["ok"])
