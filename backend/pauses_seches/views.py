from datetime import date

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from . import suivi


def _refus(message):
    return Response({"detail": message}, status=status.HTTP_400_BAD_REQUEST)


def _position(request):
    """(lat, lon) de la requête, ou une réponse d'erreur 400."""
    try:
        lat = float(request.query_params["lat"])
        lon = float(request.query_params["lon"])
    except (KeyError, ValueError):
        return _refus("Les paramètres lat et lon sont obligatoires.")
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):  # refuse aussi NaN et l'infini
        return _refus("Position invalide.")
    return lat, lon


class VarietesView(APIView):
    """GET /api/pauses/varietes/ : variétés d'arachide du catalogue officiel."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response({"varietes": suivi.varietes()})


class PausesView(APIView):
    """GET /api/pauses/?lat=..&lon=..&variete=55-33&semis=2026-07-01 : suivi des pauses sèches."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        position = _position(request)
        if isinstance(position, Response):
            return position
        variete = next((v for v in suivi.varietes()
                        if v["nom"] == request.query_params.get("variete")), None)
        if variete is None:
            return _refus("Choisissez une variété de la liste.")
        aujourdhui = date.today()
        try:
            semis = date.fromisoformat(request.query_params.get("semis", ""))
        except ValueError:
            return _refus("La date de semis est obligatoire (AAAA-MM-JJ).")
        if semis > aujourdhui:
            return _refus("La date de semis ne peut pas être dans le futur.")
        if semis.year < 1984 or semis < date(semis.year, 5, 1):
            return _refus("La date de semis doit être après le 1er mai (à partir de 1984).")
        lat, lon = (round(x, 3) for x in position)
        try:
            return Response(suivi.suivre(lat, lon, variete, semis, aujourdhui))
        except suivi.Indisponible as erreur:
            return Response({"ok": False, "erreur": str(erreur)})
