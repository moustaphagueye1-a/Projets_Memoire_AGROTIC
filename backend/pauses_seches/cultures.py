"""Paramètres du bilan hydrique propres à chaque culture. Ni Django, ni réseau."""
import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Parametres:
    code: str
    stades: tuple       # durées FAO-56 (tableau 11), mises à l'échelle du cycle de la variété
    kc_ini: float       # FAO-56, tableau 12
    kc_mi: float
    kc_fin: float
    z_min: float        # m, FAO-56, annexe 8
    z_max: float        # m, FAO-56, tableau 22
    p: float            # FAO-56, tableau 22


CULTURES = {
    # Stades : FAO-56, ligne « Afrique de l'Ouest » (130 jours)
    "arachide": Parametres("arachide", (25, 35, 45, 25), 0.40, 1.15, 0.60, 0.20, 1.00, 0.50),
    # Stades : FAO-56, ligne « Pakistan » (105 jours), faute de ligne Afrique de l'Ouest.
    # Racines : haut de l'intervalle FAO (1 à 2 m), culture pluviale.
    "mil": Parametres("mil", (15, 25, 40, 25), 0.30, 1.00, 0.30, 0.20, 2.00, 0.55),
}
ARACHIDE = CULTURES["arachide"]
PERIODE_SENSIBLE_ARACHIDE = (30, 70)  # jours après semis (Cirad)


def varietes(code):
    fichier = Path(__file__).resolve().parent / f"varietes_{code}.json"
    return json.loads(fichier.read_text(encoding="utf-8"))["varietes"]


def periode_sensible(code, variete):
    """(premier, dernier) jour après semis de la période sensible."""
    if code == "arachide":
        return PERIODE_SENSIBLE_ARACHIDE
    if code == "mil":
        # Floraison (50 %) de la variété, donnée par le catalogue officiel : un seul jour,
        # aucune source ne donne la largeur de la fenêtre.
        for v in varietes("mil"):
            if v["nom"] == variete and v.get("floraison_50"):
                jour = int(v["floraison_50"])
                return (jour, jour)
        raise ValueError(f"Floraison inconnue pour la variété de mil « {variete} ».")
    raise ValueError(f"Culture non prise en charge : {code}")
