from datetime import date

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from alerte_debut.zone import appeler  # météo et pluviométrie d'une position (avec cache)

from .config import CYCLE_MAX_JOURS, CYCLE_MIN_JOURS
from .regles import evaluer_recolte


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


class RecolteView(APIView):
    """GET /api/recolte/?lat=..&lon=..&semis=AAAA-MM-JJ&cycle=90 : statut de la récolte et conseil.

    Le résultat dépend de la culture de l'agriculteur (date de semis, cycle) et pas seulement
    de la position : c'est pourquoi la route est à part de /api/fonctions/.
    Provisoire : semis et cycle viendront de la campagne enregistrée en base.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        position = _position(request)
        if isinstance(position, Response):
            return position
        try:
            semis = date.fromisoformat(request.query_params["semis"])
            cycle = int(request.query_params["cycle"])
        except (KeyError, ValueError):
            return Response({"detail": "Les paramètres semis (AAAA-MM-JJ) et cycle (jours) "
                                       "sont obligatoires."}, status=status.HTTP_400_BAD_REQUEST)
        if semis > date.today() or not CYCLE_MIN_JOURS <= cycle <= CYCLE_MAX_JOURS:
            return Response({"detail": f"Date de semis dans le futur ou cycle hors limites "
                                       f"({CYCLE_MIN_JOURS} à {CYCLE_MAX_JOURS} jours)."},
                            status=status.HTTP_400_BAD_REQUEST)
        pluvio = appeler("pluviometrie", *position)
        meteo = appeler("meteo", *position)
        if not (pluvio.get("ok") and meteo.get("ok")):
            return Response({"ok": False, "erreur": "Météo indisponible pour le moment."})
        # wrsi=None tant que le bilan hydrique (pauses sèches) n'est pas branché
        return Response({"ok": True, **evaluer_recolte(semis, cycle, pluvio["pluie_jour"],
                                                       meteo["previsions"], wrsi=None)})
