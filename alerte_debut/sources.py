from datetime import date, timedelta

import pandas as pd
import requests
from django.core.cache import cache

from .config import KAOLACK, SAISON

ARCHIVE = "https://archive-api.open-meteo.com/v1/archive"
FORECAST = "https://api.open-meteo.com/v1/forecast"
MARGE_JOURS = 10  # derniers jours pris dans l'API de prévision (délai de l'archive)


def _params(lat=KAOLACK["lat"], lon=KAOLACK["lon"]):
    return {"latitude": lat, "longitude": lon,
            "daily": "precipitation_sum", "timezone": "Africa/Dakar"}


def _vers_serie(data: dict) -> pd.Series:
    d = data["daily"]
    s = pd.Series(d["precipitation_sum"], index=pd.to_datetime(d["time"]),
                  dtype="float64")
    return s.dropna()


def pluies_historique(debut: str, fin: str, lat=KAOLACK["lat"], lon=KAOLACK["lon"]) -> pd.Series:
    """Archive ERA5 : debut et fin au format YYYY-MM-DD. Kaolack par défaut."""
    r = requests.get(ARCHIVE, params={**_params(lat, lon), "start_date": debut,
                                      "end_date": fin}, timeout=60)
    r.raise_for_status()
    return _vers_serie(r.json())


def pluies_recentes(lat=KAOLACK["lat"], lon=KAOLACK["lon"]) -> pd.Series:
    """Pluies du 1er mai à hier (archive + derniers jours de l'API prévision)."""
    cle = f"pluies_recentes_{lat:.2f}_{lon:.2f}"
    s = cache.get(cle)
    if s is not None:
        return s

    aujourdhui = date.today()
    debut = date.fromisoformat(f"{aujourdhui.year}-{SAISON['debut_recherche']}")
    fin_archive = aujourdhui - timedelta(days=MARGE_JOURS)

    morceaux = []
    if fin_archive >= debut:
        morceaux.append(pluies_historique(debut.isoformat(), fin_archive.isoformat(), lat, lon))

    r = requests.get(FORECAST, params={**_params(lat, lon), "past_days": MARGE_JOURS,
                                       "forecast_days": 1}, timeout=60)
    r.raise_for_status()
    recent = _vers_serie(r.json())
    recent = recent[recent.index < pd.Timestamp(aujourdhui)]  # sans aujourd'hui
    morceaux.append(recent)

    s = pd.concat(morceaux)
    s = s[~s.index.duplicated(keep="first")].sort_index()
    cache.set(cle, s, 6 * 3600)  # 6 h
    return s