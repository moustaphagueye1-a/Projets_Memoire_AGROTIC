from datetime import date, timedelta
from unittest.mock import MagicMock, patch

from django.test import SimpleTestCase

from . import zone


def _meteo(pluies):
    """_meteo avec une réponse simulée : 14 jours passés, aujourd'hui, 3 prévisions."""
    jours = [(date.today() + timedelta(days=i)).isoformat() for i in range(-14, 4)]
    daily = {k: [0] * 18 for k in ("temperature_2m_max", "temperature_2m_min",
                                   "weather_code", "precipitation_probability_max")}
    daily.update(time=jours, precipitation_sum=pluies)
    js = {"daily": daily, "current": {"time": date.today().isoformat() + "T12:00", "temperature_2m": 30,
          "relative_humidity_2m": 50, "weather_code": 0, "wind_speed_10m": 5}}
    with patch.object(zone.requests, "get", return_value=MagicMock(json=lambda: js)):
        return zone._meteo(14.15, -16.07)


class PluieManquanteTests(SimpleTestCase):
    def test_prevision_absente_reste_vide(self):
        m = _meteo([0] * 14 + [None] * 4)
        self.assertIsNone(m["pluie_jour"])
        self.assertEqual([p["mm"] for p in m["previsions"]], [None] * 3)

    def test_jour_inconnu_arrete_le_comptage(self):
        m = _meteo([5] * 10 + [None, 0, 0, 0] + [0] * 4)
        self.assertEqual((m["jours_secs"], m["jours_secs_incomplets"]), (3, True))
        self.assertEqual((m["pluie_14j"], m["jours_manquants"]), (50, 1))

    def test_aucune_donnee_ne_donne_pas_zero(self):
        self.assertIsNone(_meteo([None] * 18)["pluie_14j"])
