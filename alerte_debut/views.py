from datetime import date

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .config import SAISON
from .regles import evaluer
from .sources import pluies_recentes
from .zone import DONNEES, FONCTIONS, appeler, donnees_zone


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
    """GET /api/donnees/<meteo|pluviometrie|sol|nasa>/?lat=..&lon=.. : donnée générale."""
    catalogue = DONNEES


class FonctionView(AppelView):
    """GET /api/fonctions/<semis>/?lat=..&lon=.. : fonction, qui appelle elle-même ses données."""
    catalogue = FONCTIONS