"""
Temps thermique — calcul des degrés-jours de croissance (GDD).

Le temps thermique (ou somme thermique) est la principale variable de contrôle
de la phénologie des cultures tropicales. Il intègre la température effective
au-dessus du seuil de base sur toute la période de culture.

GDD_total = ∫_t0^tf max(0, T(t) − T_base) dt

L'intégration utilise la règle de Simpson composite pour une précision optimale.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from agripredict_core.numerics.simpson import accumulation_thermique, integrer_serie_temporelle


SEUILS_CULTURES = {
    "mais":   {"t_base": 10.0, "t_max": 40.0, "gdd_requis": 2700, "stades": [200, 700, 1500, 2500, 2700]},
    "riz":    {"t_base": 10.0, "t_max": 40.0, "gdd_requis": 2800, "stades": [300, 900, 1800, 2600, 2800]},
    "manioc": {"t_base": 15.0, "t_max": 40.0, "gdd_requis": 5000, "stades": [500, 1500, 3000, 4500, 5000]},
    "igname": {"t_base": 15.0, "t_max": 38.0, "gdd_requis": 4500, "stades": [400, 1200, 2500, 4000, 4500]},
    "cacao":  {"t_base": 12.0, "t_max": 38.0, "gdd_requis": 4000, "stades": [300, 1000, 2000, 3500, 4000]},
    "cafe":   {"t_base": 12.0, "t_max": 36.0, "gdd_requis": 3500, "stades": [250, 900, 1800, 3000, 3500]},
}

NOMS_STADES = ["Germination", "Végétation", "Floraison", "Fructification", "Maturité"]


class TempsThermique:
    """
    Calcul et analyse du temps thermique pour une culture donnée.

    Usage :
        tt = TempsThermique("mais")
        tt.charger_temperatures(t_min_list, t_max_list)
        resultats = tt.calculer()
        stade = tt.stade_phenologique(resultats["total_gdd"])
    """

    def __init__(self, culture: str):
        if culture.lower() not in SEUILS_CULTURES:
            raise ValueError(
                f"Culture '{culture}' non reconnue. "
                f"Disponibles : {list(SEUILS_CULTURES.keys())}"
            )
        self.culture = culture.lower()
        self.seuils = SEUILS_CULTURES[self.culture]
        self._t_min: list[float] = []
        self._t_max: list[float] = []

    def charger_temperatures(
        self,
        temperatures_min: list[float],
        temperatures_max: list[float],
    ) -> None:
        """
        Charge les séries temporelles de températures (une valeur par jour).

        Args:
            temperatures_min : Températures minimales journalières (°C).
            temperatures_max : Températures maximales journalières (°C).
        """
        if len(temperatures_min) != len(temperatures_max):
            raise ValueError("Les deux listes de températures doivent avoir la même longueur.")
        self._t_min = list(temperatures_min)
        self._t_max = list(temperatures_max)

    def calculer(self) -> dict:
        """
        Calcule les GDD journaliers et cumulés par la méthode de Baskerville-Emin
        intégrée avec la règle de Simpson.

        Returns:
            dict avec 'gdd_journalier', 'gdd_cumule', 'total_gdd', 'duree_jours',
                       'stade_atteint', 'progression_pct'.
        """
        if not self._t_min:
            raise RuntimeError("Chargez d'abord les températures avec charger_temperatures().")

        resultats = accumulation_thermique(
            self._t_min,
            self._t_max,
            t_base=self.seuils["t_base"],
            t_max_seuil=self.seuils["t_max"],
        )

        gdd_total = resultats["total_gdd"]
        gdd_requis = self.seuils["gdd_requis"]

        # Stade phénologique atteint
        stade_idx = 0
        for idx, seuil_stade in enumerate(self.seuils["stades"]):
            if gdd_total >= seuil_stade:
                stade_idx = idx + 1

        stade_atteint = NOMS_STADES[min(stade_idx, len(NOMS_STADES) - 1)]
        progression = min(100.0, gdd_total / gdd_requis * 100.0)

        # Estimation du jour de maturité (interpolation linéaire)
        jour_maturite = self._estimer_jour_maturite(
            resultats["gdd_cumule"], gdd_requis
        )

        return {
            **resultats,
            "gdd_requis": gdd_requis,
            "t_base": self.seuils["t_base"],
            "t_max_seuil": self.seuils["t_max"],
            "stade_atteint": stade_atteint,
            "stade_index": stade_idx,
            "progression_pct": progression,
            "jour_maturite_estime": jour_maturite,
            "culture": self.culture,
        }

    def _estimer_jour_maturite(
        self,
        gdd_cumule: list[float],
        gdd_requis: float,
    ) -> int | None:
        """Interpole le jour où le cumul GDD atteint gdd_requis."""
        for i, gdd in enumerate(gdd_cumule):
            if gdd >= gdd_requis:
                return i
        return None  # Pas encore atteint

    def stade_phenologique(self, gdd_cumule: float) -> str:
        """Retourne le stade phénologique correspondant à un cumul GDD."""
        for idx, seuil in enumerate(self.seuils["stades"]):
            if gdd_cumule < seuil:
                return NOMS_STADES[idx]
        return NOMS_STADES[-1]

    def temperature_effective(self, t_min: float, t_max: float) -> float:
        """Calcule le GDD d'une journée (méthode triangle Baskerville-Emin)."""
        import math
        t_base = self.seuils["t_base"]
        t_max_seuil = self.seuils["t_max"]
        t_min_eff = min(max(t_min, t_base), t_max_seuil)
        t_max_eff = min(t_max, t_max_seuil)
        t_moy = (t_min_eff + t_max_eff) / 2.0
        t_amp = (t_max_eff - t_min_eff) / 2.0
        if t_moy <= t_base:
            return 0.0
        if t_min_eff >= t_base:
            return t_moy - t_base
        theta = math.acos((t_base - t_moy) / (t_amp + 1e-10))
        return max(0.0, ((t_moy - t_base) * theta + t_amp * math.sin(theta)) / math.pi)
