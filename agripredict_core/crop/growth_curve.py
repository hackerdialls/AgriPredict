"""
Reconstruction des courbes de croissance par splines quadratiques C¹.

Module qui couple les splines quadratiques avec les modèles de croissance
pour générer des courbes lisses à partir de mesures terrain éparses.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from agripredict_core.numerics.splines_quadratiques import SplineQuadratique, interpoler_croissance
from agripredict_core.crop.growth_models import (
    modele_logistique, modele_gompertz, obtenir_parametres
)


class CourbesCroissance:
    """
    Reconstructeur de courbes de croissance à partir de mesures de terrain.

    Utilise deux approches complémentaires :
        1. Spline quadratique C¹ : interpolation pure, fidèle aux mesures
        2. Modèle paramétrique (logistique/Gompertz) : extrapolation biologiquement cohérente

    Usage :
        courbe = CourbesCroissance("mais", jours=[0,30,60,90,120], biomasse=[0,500,2500,4200,4400])
        courbe.ajuster()
        valeur_j45 = courbe.predire(45)
        courbe.rapport()
    """

    def __init__(
        self,
        culture: str,
        jours_mesures: list[float],
        biomasse_mesures: list[float],
    ):
        self.culture = culture.lower()
        self.jours_mesures = jours_mesures
        self.biomasse_mesures = biomasse_mesures
        self._spline: SplineQuadratique | None = None
        self._params_modele: list[float] | None = None
        self._modele_nom: str = ""
        self._r2_spline: float = 0.0
        self._r2_modele: float = 0.0

    def ajuster_spline(self) -> SplineQuadratique:
        """Construit le spline quadratique C¹ sur les mesures."""
        ref = obtenir_parametres(self.culture)
        # Dérivée initiale estimée : taux de croissance initial ≈ 0
        self._spline = SplineQuadratique(self.jours_mesures, self.biomasse_mesures)
        return self._spline

    def predire_spline(self, jours: list[float]) -> list[float]:
        """Évalue le spline aux jours demandés."""
        if self._spline is None:
            self.ajuster_spline()
        return self._spline.evaluer_multiple(jours)

    def predire(self, jour: float) -> float:
        """Prédit la biomasse au jour `jour` par spline."""
        if self._spline is None:
            self.ajuster_spline()
        return self._spline(jour)

    def rapport(self) -> dict:
        """Rapport synthétique sur la courbe de croissance."""
        if self._spline is None:
            self.ajuster_spline()

        ref = obtenir_parametres(self.culture)
        duree = ref["duree_jours"]
        jours_eval = list(range(0, duree + 1, 5))
        valeurs_spline = self.predire_spline(jours_eval)

        # Rendement prédit à maturité
        rendement_final = self.predire(duree)

        # Taux de croissance max (via spline)
        taux_max = max(
            self._spline.derivee(j) for j in range(1, duree)
        )

        return {
            "culture": self.culture,
            "n_mesures": len(self.jours_mesures),
            "rendement_final_kg_ha": rendement_final,
            "taux_max_kg_ha_j": taux_max,
            "jours_eval": jours_eval,
            "valeurs_spline": valeurs_spline,
            "coefficients": self._spline.coefficients(),
            "continuite_c1": self._spline.verifier_continuite_c1(),
        }
