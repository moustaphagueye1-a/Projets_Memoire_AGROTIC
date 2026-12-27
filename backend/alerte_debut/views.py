import json
from datetime import date
from functools import lru_cache
from pathlib import Path

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .config import SAISON
from .conseil import conseiller
from .fenetre import classer_date
from .parcelle import modele_pour
from .regles import evaluer
from .sources import pluies_recentes
from .zone import DONNEES, FONCTIONS, appeler, donnees_zone, sol_parcelle


class AlerteSemisView(APIView):
    def get(self, request):
        today = date.today()
        mmdd = today.strftime("%m-%d")
        if not SAISON["debut_recherche"] <= mmdd <= SAISON["fin_recherche"]:
            return Response({"etat": "hors_saison"})
        p = pluies_recentes()[f"{today.year}-{SAISON['debut_recherche']}":]
        return Response(evaluer(p))


def _position(request):
    """(lat, lon) de la requête, ou une réponse d'erreur 400."""
    try:
        lat = float(request.query_params["lat"])
        lon = float(request.query_params["lon"])
    except (KeyError, ValueError):
        return Response({"detail": "Les paramètres lat et lon sont obligatoires."},
                        status=status.HTTP_400_BAD_REQUEST)
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):  # refuse aussi NaN et l'infini
        return Response({"detail": "Position invalide."}, status=status.HTTP_400_BAD_REQUEST)
    return lat, lon


class ZoneView(APIView):
    """GET /api/zone/?lat=14.15&lon=-16.07 : toutes les données d'un coup (ancienne route, conservée)."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        position = _position(request)
        if isinstance(position, Response):
            return position
        return Response(donnees_zone(*position))


class AppelView(APIView):
    """Une seule donnée ou fonction à la fois, appelée seulement quand l'écran en a besoin."""
    permission_classes = [IsAuthenticated]
    catalogue = {}

    def get(self, request, nom):
        if nom not in self.catalogue:
            return Response({"detail": f"« {nom} » n'existe pas."}, status=status.HTTP_404_NOT_FOUND)
        position = _position(request)
        if isinstance(position, Response):
            return position
        return Response(appeler(nom, *position))


class DonneeView(AppelView):
    """GET /api/donnees/<meteo|pluviometrie|sol|nasa>/?lat=..&lon=.. : donnée générale.

    Pour le sol, ?parcelle=<id> : si cette parcelle (la vôtre) a un contour, le sol est la moyenne sur sa surface.
    """
    catalogue = DONNEES

    def get(self, request, nom):
        ident = request.query_params.get("parcelle", "")
        if nom == "sol" and ident.isdigit():
            from exploitation.models import Parcelle
            parcelle = Parcelle.objects.filter(utilisateur=request.user, pk=int(ident)).first()
            if parcelle is not None and parcelle.contour:
                return Response(sol_parcelle(parcelle.contour, round(parcelle.latitude, 2), round(parcelle.longitude, 2)))
        return super().get(request, nom)


class FonctionView(AppelView):
    """GET /api/fonctions/<semis>/?lat=..&lon=.. : fonction, qui appelle elle-même ses données.

    Pour le semis, ?cycle=<jours> ajoute le conseil et le score de la date du jour, calculés à la position demandée.
    """
    catalogue = FONCTIONS

    def get(self, request, nom):
        reponse = super().get(request, nom)
        cycle = request.query_params.get("cycle", "")
        if (nom == "semis" and cycle.isdigit() and reponse.status_code == 200 and reponse.data.get("ok")
                and reponse.data["etat"] != "hors_saison"):
            modele, origine = modele_pour(*_position(request))
            if modele:
                conseil = conseiller(reponse.data["etat"], int(cycle), date.today().strftime("%m-%d"), modele,
                                     jours_manquants=reponse.data.get("jours_manquants", 0))
                if conseil:
                    reponse.data = {**reponse.data, "conseil": {**conseil, "origine": origine}}
        return reponse


FICHIER_FENETRES = Path(__file__).resolve().parent / "fenetres_kaolack.json"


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