from unittest.mock import patch

from django.test import TestCase
from rest_framework.test import APIClient

from accounts.models import Utilisateur
from exploitation.models import Parcelle

CONTOUR = [[-16.07, 14.15], [-16.069, 14.15], [-16.069, 14.151], [-16.07, 14.151], [-16.07, 14.15]]


class SolSurface(TestCase):
    def setUp(self):
        self.moi = Utilisateur.objects.create_user(email="a@exemple.sn", password="mot-de-passe-1234",
                                                   nom="Diop", prenom="Awa", telephone="+221770000001")
        self.api = APIClient()
        self.api.force_authenticate(self.moi)

    def test_parcelle_tracee_sol_moyenne_sur_la_surface(self):
        p = Parcelle.objects.create(utilisateur=self.moi, nom="C", latitude=14.15, longitude=-16.07, contour=CONTOUR)
        with patch("alerte_debut.views.sol_parcelle", return_value={"ok": True, "surface": {"pixels": 12}}) as f:
            r = self.api.get("/api/donnees/sol/", {"lat": 14.15, "lon": -16.07, "parcelle": p.id})
        self.assertEqual(r.json()["surface"]["pixels"], 12)
        f.assert_called_once()

    def test_sans_contour_ou_parcelle_d_un_autre_on_garde_le_point(self):
        sans = Parcelle.objects.create(utilisateur=self.moi, nom="S", latitude=14.15, longitude=-16.07)
        autre = Utilisateur.objects.create_user(email="b@exemple.sn", password="mot-de-passe-1234",
                                                nom="Fall", prenom="Ali", telephone="+221770000002")
        q = Parcelle.objects.create(utilisateur=autre, nom="Q", latitude=14.15, longitude=-16.07, contour=CONTOUR)
        for ident in (sans.id, q.id):
            with patch("alerte_debut.views.sol_parcelle") as f, patch("alerte_debut.views.appeler", return_value={"ok": True}):
                r = self.api.get("/api/donnees/sol/", {"lat": 14.15, "lon": -16.07, "parcelle": ident})
            self.assertEqual(r.json(), {"ok": True})
            f.assert_not_called()

    def test_panne_earth_engine_repli_sur_le_point_central(self):
        from alerte_debut import zone
        from django.core.cache import cache
        cache.clear()
        with patch.object(zone, "_sol_isdasoil", side_effect=RuntimeError("EE")), \
             patch.object(zone, "appeler", return_value={"ok": True, "point": True}):
            self.assertEqual(zone.sol_parcelle(CONTOUR, 14.15, -16.07), {"ok": True, "point": True})
