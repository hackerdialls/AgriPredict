"""
Tests unitaires — Diagnostics numériques (conditionnement, rayon spectral).
"""

import sys, os, math, pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

pytest.importorskip("numpy")

from agripredict_core.numerics.diagnostics import (
    nombre_conditionnement, rayon_spectral, matrice_iteration_jacobi,
)
from agripredict_core.numerics.iterative_solvers import matrice_poisson_1d, omega_optimal_tridiagonal


class TestNombreConditionnement:
    def test_matrice_identite_bien_conditionnee(self):
        I = [[1.0, 0.0], [0.0, 1.0]]
        assert nombre_conditionnement(I) == pytest.approx(1.0, rel=1e-6)

    def test_conditionnement_croit_avec_n_poisson(self):
        # Le laplacien discret 1D est de plus en plus mal conditionné
        # quand n augmente (κ ~ O(n²)), propriété classique et bien documentée.
        A_petit, _ = matrice_poisson_1d(10)
        A_grand, _ = matrice_poisson_1d(50)
        assert nombre_conditionnement(A_grand) > nombre_conditionnement(A_petit)


class TestRayonSpectral:
    def test_matrice_nulle_rayon_nul(self):
        M = [[0.0, 0.0], [0.0, 0.0]]
        assert rayon_spectral(M) == pytest.approx(0.0, abs=1e-12)

    def test_rayon_spectral_jacobi_inferieur_a_un_sur_poisson(self):
        # Condition nécessaire et suffisante de convergence de Jacobi.
        A, _ = matrice_poisson_1d(20)
        M_J = matrice_iteration_jacobi(A)
        assert rayon_spectral(M_J) < 1.0

    def test_rayon_spectral_jacobi_coherent_avec_formule_analytique(self):
        # ρ(M_J) = cos(π/(n+1)) pour le laplacien discret 1D tridiagonal
        # symétrique (résultat classique, cf. notebooks/02_...).
        n = 20
        A, _ = matrice_poisson_1d(n)
        M_J = matrice_iteration_jacobi(A)
        rho_numerique = rayon_spectral(M_J)
        rho_analytique = math.cos(math.pi / (n + 1))
        assert rho_numerique == pytest.approx(rho_analytique, rel=1e-6)
