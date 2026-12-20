from datetime import date

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from exploitation.acces import campagne_de, position_de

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
    """GET /api/pauses/?campagne=<id> : suivi des pauses sèches d'une campagne enregistrée.

    Ancien mode, sans base : ?lat=..&lon=..&variete=55-33&semis=2026-07-01.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        aujourdhui = date.today()
        contour = {}  # contour de la parcelle : sol et CN moyennés sur sa surface (rien si elle n'est pas tracée)
        if "campagne" in request.query_params:
            campagne = campagne_de(request)
            if isinstance(campagne, Response):
                return campagne
            lat, lon = position_de(campagne)
            variete = {"nom": campagne.variete.nom, "cycle_max": campagne.cycle_jours,
                       "culture": campagne.variete.culture.code}
            semis = campagne.date_semis
            if campagne.parcelle.contour:
                contour = {"contour": campagne.parcelle.contour}
        else:
            position = _position(request)
            if isinstance(position, Response):
                return position
            variete = next((v for v in suivi.varietes()
                            if v["nom"] == request.query_params.get("variete")), None)
            if variete is None:
                return _refus("Choisissez une variété de la liste.")
            try:
                semis = date.fromisoformat(request.query_params.get("semis", ""))
            except ValueError:
                return _refus("La date de semis est obligatoire (AAAA-MM-JJ).")
            lat, lon = (round(x, 3) for x in position)
        if semis > aujourdhui:
            return _refus("La date de semis ne peut pas être dans le futur.")
        if semis.year < 1984 or semis < date(semis.year, 5, 1):
            return _refus("La date de semis doit être après le 1er mai (à partir de 1984).")
        try:
            return Response(suivi.suivre(lat, lon, variete, semis, aujourdhui, **contour))
        except suivi.Indisponible as erreur:
            return Response({"ok": False, "erreur": str(erreur)})