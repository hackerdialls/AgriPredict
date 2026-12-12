"""
Diffusion de nutriments dans le sol — modèle 1D et 2D.

Équation de diffusion-advection :
    ∂C/∂t = D·∂²C/∂x² − v·∂C/∂x − k·C + S(x,t)

    C : concentration du nutriment (mg/kg sol)
    D : coefficient de diffusion (cm²/jour)
    v : vitesse d'advection (lessivage) (cm/jour)
    k : taux de dégradation/absorption (1/jour)
    S : source (apport d'engrais)

Discrétisation : schéma de Crank-Nicolson (ordre 2 en temps et espace)
→ système tridiagonal à chaque pas de temps → résolu par Thomas

La version 2D (x, y) est résolue par l'opérateur splitting ADI
(Alternating Direction Implicit) : Jacobi/GS/SOR sur chaque demi-pas.
"""

import math
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from agripredict_core.numerics.thomas import thomas
from agripredict_core.numerics.iterative_solvers import gauss_seidel, sor


class DiffusionNutriments:
    """
    Simule la diffusion d'un nutriment (azote, phosphore, potassium)
    dans le profil vertical du sol sur une période donnée.

    Méthodes numériques utilisées :
        - Thomas O(n) pour le schéma implicite CN (1D)
        - Jacobi/GS/SOR disponibles comme solveurs alternatifs pour démonstration

    Exemple :
        sol = DiffusionNutriments(profondeur_m=1.0, n_noeuds=50)
        sol.definir_conditions_initiales(concentration_surface=100.0)
        resultats = sol.simuler(n_jours=30, methode="thomas")
    """

    def __init__(
        self,
        profondeur_m: float = 1.0,
        n_noeuds: int = 50,
        D: float = 0.5,
        v: float = 0.1,
        k: float = 0.02,
        nutriment: str = "Azote (N)",
    ):
        """
        Args:
            profondeur_m : Profondeur totale du sol simulé (mètres).
            n_noeuds     : Nombre de nœuds de discrétisation spatiale.
            D            : Coefficient de diffusion (cm²/j → converti en m²/j).
            v            : Vitesse d'advection (cm/j → converti en m/j).
            k            : Taux de dégradation (1/j).
            nutriment    : Nom du nutriment (pour l'affichage).
        """
        self.profondeur = profondeur_m
        self.n = n_noeuds
        self.dx = profondeur_m / (n_noeuds - 1)
        self.D = D / 10000.0  # cm²/j → m²/j
        self.v = v / 100.0    # cm/j → m/j
        self.k = k
        self.nutriment = nutriment

        # Nœuds spatiaux (m)
        self.x_noeuds = [i * self.dx for i in range(self.n)]

        # État courant de la concentration (mg/kg)
        self.concentration = [0.0] * self.n
        self.historique: list[list[float]] = []
        self.temps_jours: list[float] = []

    # ── Conditions initiales ─────────────────────────────────────────────────

    def definir_conditions_initiales(
        self,
        concentration_surface: float = 100.0,
        profil: str = "exponentiel",
        profondeur_engrais: float = 0.1,
    ) -> None:
        """
        Définit le profil initial de concentration.

        Args:
            concentration_surface : Concentration en surface (mg/kg).
            profil                : 'exponentiel' | 'uniforme' | 'gaussien'.
            profondeur_engrais    : Profondeur de la zone d'application (m).
        """
        if profil == "exponentiel":
            # Décroissance exponentielle avec la profondeur
            alpha = 3.0 / self.profondeur
            self.concentration = [
                concentration_surface * math.exp(-alpha * x)
                for x in self.x_noeuds
            ]
        elif profil == "uniforme":
            self.concentration = [concentration_surface] * self.n
        elif profil == "gaussien":
            # Pic gaussien centré à la profondeur d'application
            sigma = profondeur_engrais / 2.0
            self.concentration = [
                concentration_surface * math.exp(-0.5 * ((x - profondeur_engrais) / sigma) ** 2)
                for x in self.x_noeuds
            ]
        else:
            raise ValueError(f"Profil inconnu : '{profil}'. Choisir parmi exponentiel, uniforme, gaussien.")

        self.historique = [list(self.concentration)]
        self.temps_jours = [0.0]

    # ── Schéma de Crank-Nicolson avec Thomas ─────────────────────────────────

    def _construire_matrice_cn(
        self,
        dt: float,
        source: float = 0.0,
        c_surface: float = 0.0,
        c_fond: float = 0.0,
    ) -> tuple[list[float], list[float], list[float], list[float]]:
        """
        Construit le système tridiagonal du schéma Crank-Nicolson.

        Retourne (sous_diag, diag, sur_diag, rhs) pour Thomas.
        """
        r_D = self.D * dt / (2.0 * self.dx ** 2)
        r_v = self.v * dt / (4.0 * self.dx)
        r_k = self.k * dt / 2.0

        n = self.n
        C = self.concentration

        sous = [0.0] * n
        diag = [0.0] * n
        supra = [0.0] * n
        rhs = [0.0] * n

        for i in range(1, n - 1):
            sous[i] = -r_D + r_v
            diag[i] = 1.0 + 2.0 * r_D + r_k
            supra[i] = -r_D - r_v

            # Second membre : partie explicite CN
            rhs[i] = (
                (r_D - r_v) * C[i - 1]
                + (1.0 - 2.0 * r_D - r_k) * C[i]
                + (r_D + r_v) * C[i + 1]
                + dt * source
            )

        # Conditions aux limites (Dirichlet)
        diag[0] = 1.0
        rhs[0] = c_surface

        diag[n - 1] = 1.0
        rhs[n - 1] = c_fond

        return sous, diag, supra, rhs

    # ── Simulation principale ─────────────────────────────────────────────────

    def simuler(
        self,
        n_jours: int = 30,
        dt: float = 1.0,
        source_kg_ha_j: float = 0.0,
        c_surface: float | None = None,
        methode: str = "thomas",
        omega: float = 1.5,
    ) -> dict:
        """
        Simule la diffusion sur n_jours jours.

        Args:
            n_jours        : Durée de la simulation (jours).
            dt             : Pas de temps (jours).
            source_kg_ha_j : Apport d'engrais journalier (kg/ha/j → converti).
            c_surface      : Concentration imposée en surface (None = Neumann).
            methode        : Solveur du système tridiagonal : 'thomas' | 'sor' | 'gauss_seidel'.
            omega          : Paramètre ω pour SOR.

        Returns:
            dict avec 'historique', 'temps_jours', 'x_noeuds', 'concentrations_finale'.
        """
        # Conversion kg/ha/j → mg/kg sol (approximation : densité sol 1.3 g/cm³)
        source = source_kg_ha_j * 1000.0 / (130.0 * self.dx)

        n_pas = int(n_jours / dt)
        c_surf = c_surface if c_surface is not None else self.concentration[0]

        for pas in range(n_pas):
            sous, diag, supra, rhs = self._construire_matrice_cn(
                dt,
                source=source,
                c_surface=c_surf,
                c_fond=0.0,
            )

            if methode == "thomas":
                self.concentration = thomas(sous, diag, supra, rhs)
            elif methode == "gauss_seidel":
                # Reconstruction de la matrice dense (démo comparative)
                A_dense = self._tridiag_vers_dense(sous, diag, supra)
                res = gauss_seidel(A_dense, rhs, x0=list(self.concentration))
                self.concentration = res["solution"]
            elif methode == "sor":
                A_dense = self._tridiag_vers_dense(sous, diag, supra)
                res = sor(A_dense, rhs, omega=omega, x0=list(self.concentration))
                self.concentration = res["solution"]
            else:
                raise ValueError(f"Méthode inconnue : '{methode}'.")

            t_actuel = (pas + 1) * dt
            self.historique.append(list(self.concentration))
            self.temps_jours.append(t_actuel)

        return {
            "historique": self.historique,
            "temps_jours": self.temps_jours,
            "x_noeuds": self.x_noeuds,
            "concentration_finale": self.concentration,
            "nutriment": self.nutriment,
        }

    def _tridiag_vers_dense(
        self,
        sous: list[float],
        diag: list[float],
        supra: list[float],
    ) -> list[list[float]]:
        """Convertit un système tridiagonal en matrice dense (pour solveurs itératifs de démo)."""
        n = len(diag)
        A = [[0.0] * n for _ in range(n)]
        for i in range(n):
            A[i][i] = diag[i]
            if i > 0:
                A[i][i - 1] = sous[i]
            if i < n - 1:
                A[i][i + 1] = supra[i]
        return A

    # ── Statistiques ─────────────────────────────────────────────────────────

    def masse_totale(self, concentration: list[float] | None = None) -> float:
        """
        Calcule la masse totale de nutriment dans le profil (mg/kg·m, intégrée par trapèzes).
        """
        C = concentration if concentration is not None else self.concentration
        total = 0.0
        for i in range(len(C) - 1):
            total += (C[i] + C[i + 1]) / 2.0 * self.dx
        return total

    def concentration_zone_racinaire(
        self,
        profondeur_racines: float = 0.3,
    ) -> float:
        """Concentration moyenne dans la zone racinaire."""
        idx_max = int(profondeur_racines / self.dx)
        idx_max = min(idx_max, self.n - 1)
        if idx_max == 0:
            return self.concentration[0]
        return sum(self.concentration[:idx_max + 1]) / (idx_max + 1)
