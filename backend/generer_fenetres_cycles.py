"""Calcule, pour chaque cycle du catalogue d'arachide, les fenêtres de semis à Kaolack.

À lancer depuis le dossier backend :  python generer_fenetres_cycles.py
Mêmes règles et mêmes pluies que generer_fenetres.py (le cycle finit avant la fin de saison), appliquées aux
cycles de toutes les variétés du catalogue et non plus aux quatre cycles de l'étude de départ.
Lit : pluies_kaolack_chirps.csv, pauses_seches/varietes_arachide.json, varietes_mil.json, varietes_mais.json et varietes_sorgho.json. Écrit : exploitation/fenetres_par_cycle.json
"""
import json

import pandas as pd

from alerte_debut.config import ANNEES_ETUDE, FICHIERS
from alerte_debut.fenetre import dates_semis, fenetres, taux_par_date

if __name__ == "__main__":
    pluie = pd.read_csv(FICHIERS["pluie"], index_col=0, parse_dates=True)["pluie_mm"]
    catalogue = json.load(open("pauses_seches/varietes_arachide.json", encoding="utf-8"))["varietes"]
    catalogue += json.load(open("pauses_seches/varietes_mil.json", encoding="utf-8"))["varietes"]  # la règle de semis est la même
    catalogue += json.load(open("pauses_seches/varietes_mais.json", encoding="utf-8"))["varietes"]  # idem pour le maïs
    catalogue += json.load(open("pauses_seches/varietes_sorgho.json", encoding="utf-8"))["varietes"]  # idem pour le sorgho
    annees = range(ANNEES_ETUDE[0], ANNEES_ETUDE[1] + 1)
    par_cycle = {}
    for cycle in sorted({v["cycle_max"] for v in catalogue}):
        taux = taux_par_date(pluie, cycle, annees, dates_semis())
        par_cycle[str(cycle)] = {**fenetres(taux), "taux": {d: round(float(t) * 100, 1) for d, t in taux.items()}}
    with open("exploitation/fenetres_par_cycle.json", "w", encoding="utf-8") as f:
        json.dump({"lieu": "Kaolack", "annees": list(ANNEES_ETUDE), "par_cycle": par_cycle},
                  f, ensure_ascii=False, indent=1)
    print("Écrit : exploitation/fenetres_par_cycle.json")