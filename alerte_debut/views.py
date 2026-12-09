import json
from datetime import date
from functools import lru_cache
from pathlib import Path

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .config import SAISON
from .fenetre import classer_date
from .regles import evaluer
from .sources import pluies_recentes

FICHIER_FENETRES = Path(__file__).resolve().parent / "fenetres_kaolack.json"


class AlerteSemisView(APIView):
    def get(self, request):
        today = date.today()
        mmdd = today.strftime("%m-%d")
        if not SAISON["debut_recherche"] <= mmdd <= SAISON["fin_recherche"]:
            return Response({"etat": "hors_saison"})
        p = pluies_recentes()[f"{today.year}-{SAISON['debut_recherche']}":]
        return Response(evaluer(p))


@lru_cache(maxsize=1)
def charger_modele():
    """Lit le fichier produit par generer_fenetres.py (levée FileNotFoundError s'il manque)."""
    with open(FICHIER_FENETRES, encoding="utf-8") as f:
        return json.load(f)


class FenetreSemisView(APIView):
    """Fenêtre de semis d'une variété : idéale, tolérable, état d'aujourd'hui, épuisement du stock.

    GET /api/alerte/fenetre/                      -> liste des variétés
    GET /api/alerte/fenetre/?variete=fleur11_90   -> fenêtre et état du jour
    Paramètre facultatif : date=MM-JJ (par défaut aujourd'hui).
    """

    def get(self, request):
        try:
            modele = charger_modele()
        except FileNotFoundError:
            return Response({"detail": "Fenêtres non générées : lancer generer_fenetres.py."},
                            status=status.HTTP_503_SERVICE_UNAVAILABLE)
        cle = request.query_params.get("variete")
        if not cle:
            return Response({"varietes": {k: v["libelle"] for k, v in modele["varietes"].items()}})
        if cle not in modele["varietes"]:
            return Response({"detail": f"Variété inconnue : {cle}.",
                             "varietes": list(modele["varietes"])},
                            status=status.HTTP_404_NOT_FOUND)
        v = modele["varietes"][cle]
        jour = request.query_params.get("date") or date.today().strftime("%m-%d")
        taux = v["taux"].get(jour)
        aujourdhui = ({"date": jour, "classe": "hors_periode_etudiee", "taux": None} if taux is None
                      else {"date": jour, "classe": classer_date(taux / 100), "taux": taux})
        return Response({
            "variete": cle, "libelle": v["libelle"], "cycle_jours": v["cycle_jours"],
            "ideale": v["ideale"], "tolerable": v["tolerable"],
            "aujourdhui": aujourdhui,
            "epuisement": modele["epuisement"],
            "meta": modele["meta"],
        })