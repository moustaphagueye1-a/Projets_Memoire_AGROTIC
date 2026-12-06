from datetime import date

from rest_framework.response import Response
from rest_framework.views import APIView

from .config import SAISON
from .regles import evaluer
from .sources import pluies_recentes


class AlerteSemisView(APIView):
    def get(self, request):
        today = date.today()
        mmdd = today.strftime("%m-%d")
        if not SAISON["debut_recherche"] <= mmdd <= SAISON["fin_recherche"]:
            return Response({"etat": "hors_saison"})
        p = pluies_recentes()[f"{today.year}-{SAISON['debut_recherche']}":]
        return Response(evaluer(p))