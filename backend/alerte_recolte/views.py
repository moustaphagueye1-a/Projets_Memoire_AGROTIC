import logging
from datetime import date, timedelta

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from alerte_debut.views import charger_modele
from alerte_debut.zone import appeler  # météo et pluviométrie d'une position (avec cache)
from exploitation.acces import campagne_de, position_de
from pauses_seches import suivi

from .config import CYCLE_MAX_JOURS, CYCLE_MIN_JOURS
from .regles import evaluer_recolte
from .regles_cereales import CEREALES, evaluer_recolte_cereale
from .rendement import bilan_rendement
from .regles_mil import evaluer_recolte_mil

log = logging.getLogger(__name__)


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
    """GET /api/recolte/?campagne=<id> : statut de la récolte et conseil pour une campagne enregistrée.

    Position, date de semis, cycle et variété viennent de la campagne en base ; le WRSI vient du bilan
    hydrique (pauses sèches). Ancien mode, sans base : ?lat=..&lon=..&semis=AAAA-MM-JJ&cycle=90
    (+ &variete=<nom du catalogue> pour obtenir le WRSI).
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        campagne = None
        culture = "arachide"
        if "campagne" in request.query_params:
            campagne = campagne_de(request)
            if isinstance(campagne, Response):
                return campagne
            position, semis, cycle = position_de(campagne), campagne.date_semis, campagne.cycle_jours
            variete = campagne.variete.nom
            culture = campagne.variete.culture.code
        else:
            position = _position(request)
            if isinstance(position, Response):
                return position
            try:
                semis = date.fromisoformat(request.query_params["semis"])
                cycle = int(request.query_params["cycle"])
            except (KeyError, ValueError):
                return Response({"detail": "Les paramètres semis (AAAA-MM-JJ) et cycle (jours) "
                                           "sont obligatoires."}, status=status.HTTP_400_BAD_REQUEST)
            variete = request.query_params.get("variete")
        if semis > date.today() or not CYCLE_MIN_JOURS <= cycle <= CYCLE_MAX_JOURS:
            return Response({"detail": f"Date de semis dans le futur ou cycle hors limites "
                                       f"({CYCLE_MIN_JOURS} à {CYCLE_MAX_JOURS} jours)."},
                            status=status.HTTP_400_BAD_REQUEST)
        pluvio = appeler("pluviometrie", *position)
        meteo = appeler("meteo", *position)
        if not (pluvio.get("ok") and meteo.get("ok")):
            return Response({"ok": False, "erreur": "Météo indisponible pour le moment."})
        wrsi = self._wrsi(campagne, variete, position, semis, cycle, culture)
        if culture == "mil":
            resultat = evaluer_recolte_mil(semis, min(campagne.variete.cycle_min, cycle), cycle,
                                           pluvio["pluie_jour"], wrsi=wrsi)
        elif culture in CEREALES:
            resultat = evaluer_recolte_cereale(culture, semis, cycle, pluvio["pluie_jour"], wrsi=wrsi)
        else:
            resultat = evaluer_recolte(semis, cycle, pluvio["pluie_jour"], meteo["previsions"], wrsi=wrsi)
        rendement = bilan_rendement(culture, wrsi, date.today() >= semis + timedelta(days=cycle))
        return Response({"ok": True, **resultat, "rendement": rendement, "eau_sol": self._eau_sol(culture)})

    @staticmethod
    def _eau_sol(culture):
        """Date habituelle d'épuisement de l'eau du sol à Kaolack (information), ou None.
        Calculée avec les coefficients de l'arachide : rien pour les autres cultures."""
        if culture != "arachide":
            return None
        try:
            epuisement = charger_modele()["epuisement"]
        except (FileNotFoundError, KeyError):
            return None
        return {sol: epuisement[sol]["mediane"] for sol in ("sableux", "fin")}

    @staticmethod
    def _wrsi(campagne, variete, position, semis, cycle, culture):
        """WRSI de la campagne, ou None : sans variété connue ou si le bilan hydrique est indisponible,
        la récolte donne quand même son conseil, sans la condition sur l'eau."""
        if campagne is not None and campagne.statut == "terminee" and campagne.wrsi_final is not None:
            return campagne.wrsi_final
        if not variete:
            return None
        try:
            contour = {"contour": campagne.parcelle.contour} if campagne is not None and campagne.parcelle.contour else {}
            return suivi.wrsi_campagne(*position, variete, semis, cycle, date.today(), culture=culture, **contour)
        except Exception:  # panne de données : on ne bloque jamais le conseil de récolte
            log.exception("WRSI indisponible")
            return None