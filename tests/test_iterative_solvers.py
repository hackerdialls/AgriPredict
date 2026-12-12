"""
Tests unitaires — Solveurs itératifs (Jacobi, Gauss-Seidel, SOR).
Objectifs : vérifier la convergence, la précision, et la hiérarchie de vitesse.
"""

import sys, os, math, pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agripredict_core.numerics.iterative_solvers import (
    jacobi, gauss_seidel, sor, comparer_solveurs,
    matrice_poisson_1d, omega_optimal_tridiagonal,
    matrice_diffusion_sol, matrice_diffusion_stationnaire,
)

TOLERANCE = 1e-8


# ── Système de test 3×3 simple ──────────────────────────────────────────────
A_SIMPLE = [
    [4.0, -1.0, 0.0],
    [-1.0, 4.0, -1.0],
    [0.0, -1.0, 4.0],
]
B_SIMPLE = [3.0, 2.0, 3.0]
SOLUTION_EXACTE = [1.0, 1.0, 1.0]  # solution analytique vérifiée


class TestJacobi:
    def test_convergence_systeme_simple(self):
        res = jacobi(A_SIMPLE, B_SIMPLE, tolerance=TOLERANCE)
        assert res["converge"], "Jacobi doit converger sur ce système diagonalement dominant"

    def test_precision_solution(self):
        res = jacobi(A_SIMPLE, B_SIMPLE, tolerance=1e-12)
        for i in range(len(SOLUTION_EXACTE)):
            assert abs(res["solution"][i] - SOLUTION_EXACTE[i]) < 1e-8, \
                f"Composante {i} incorrecte : {res['solution'][i]} ≠ {SOLUTION_EXACTE[i]}"

    def test_residus_decroissants(self):
        res = jacobi(A_SIMPLE, B_SIMPLE, tolerance=TOLERANCE)
        residus = res["residus"]
        # Vérifier tendance globale décroissante (pas nécessairement monotone)
        assert residus[-1] < residus[0], "Le résidu final doit être < résidu initial"

    def test_retour_dict_complet(self):
        res = jacobi(A_SIMPLE, B_SIMPLE)
        assert "solution" in res
        assert "residus" in res
        assert "iterations" in res
        assert "converge" in res
        assert "temps_s" in res
        assert "methode" in res

    def test_methode_name(self):
        res = jacobi(A_SIMPLE, B_SIMPLE)
        assert res["methode"] == "Jacobi"

    def test_poisson_10x10(self):
        A, b = matrice_poisson_1d(10)
        res = jacobi(A, b, tolerance=1e-8, max_iterations=5000)
        assert res["converge"], "Jacobi doit converger sur Poisson 10×10"
        # Vérification résidu vrai ‖Ax-b‖
        n = 10
        for i in range(n):
            ax_i = sum(A[i][j] * res["solution"][j] for j in range(n))
            assert abs(ax_i - b[i]) < 1e-5, f"Résidu trop grand en i={i}"

    def test_pivot_nul_raise(self):
        A_singular = [[0.0, 1.0], [1.0, 0.0]]
        b = [1.0, 1.0]
        with pytest.raises(ZeroDivisionError):
            jacobi(A_singular, b)


class TestGaussSeidel:
    def test_convergence(self):
        res = gauss_seidel(A_SIMPLE, B_SIMPLE, tolerance=TOLERANCE)
        assert res["converge"]

    def test_precision(self):
        res = gauss_seidel(A_SIMPLE, B_SIMPLE, tolerance=1e-12)
        for i in range(3):
            assert abs(res["solution"][i] - SOLUTION_EXACTE[i]) < 1e-8

    def test_plus_rapide_que_jacobi(self):
        A, b = matrice_poisson_1d(20)
        res_j = jacobi(A, b, tolerance=1e-8, max_iterations=3000)
        res_gs = gauss_seidel(A, b, tolerance=1e-8, max_iterations=3000)
        assert res_gs["iterations"] <= res_j["iterations"], \
            f"GS ({res_gs['iterations']}) doit converger en moins d'itérations que Jacobi ({res_j['iterations']})"

    def test_methode_name(self):
        res = gauss_seidel(A_SIMPLE, B_SIMPLE)
        assert res["methode"] == "Gauss-Seidel"

    def test_grand_systeme(self):
        A, b = matrice_poisson_1d(50)
        res = gauss_seidel(A, b, tolerance=1e-8, max_iterations=5000)
        assert res["converge"]


class TestSOR:
    def test_convergence_omega_optimal(self):
        n = 20
        A, b = matrice_poisson_1d(n)
        omega = omega_optimal_tridiagonal(n)
        res = sor(A, b, omega=omega, tolerance=TOLERANCE)
        assert res["converge"]

    def test_precision(self):
        res = sor(A_SIMPLE, B_SIMPLE, omega=1.2, tolerance=1e-12)
        for i in range(3):
            assert abs(res["solution"][i] - SOLUTION_EXACTE[i]) < 1e-8

    def test_plus_rapide_que_gs(self):
        n = 30
        A, b = matrice_poisson_1d(n)
        omega_opt = omega_optimal_tridiagonal(n)
        res_gs = gauss_seidel(A, b, tolerance=1e-10, max_iterations=3000)
        res_sor = sor(A, b, omega=omega_opt, tolerance=1e-10, max_iterations=3000)
        assert res_sor["iterations"] < res_gs["iterations"], \
            f"SOR ({res_sor['iterations']}) doit battre GS ({res_gs['iterations']})"

    def test_omega_invalide_raise(self):
        with pytest.raises(ValueError):
            sor(A_SIMPLE, B_SIMPLE, omega=2.5)
        with pytest.raises(ValueError):
            sor(A_SIMPLE, B_SIMPLE, omega=0.0)

    def test_omega_un_equivalent_gs(self):
        res_gs = gauss_seidel(A_SIMPLE, B_SIMPLE, tolerance=1e-10)
        res_sor_1 = sor(A_SIMPLE, B_SIMPLE, omega=1.0, tolerance=1e-10)
        # ω=1 → SOR ≡ Gauss-Seidel, convergence en même nb d'itérations
        for i in range(3):
            assert abs(res_sor_1["solution"][i] - res_gs["solution"][i]) < 1e-8

    def test_omega_key_in_result(self):
        res = sor(A_SIMPLE, B_SIMPLE, omega=1.5)
        assert "omega" in res
        assert abs(res["omega"] - 1.5) < 1e-10


class TestOmegaOptimal:
    def test_omega_dans_intervalle(self):
        for n in [5, 10, 20, 50, 100]:
            omega = omega_optimal_tridiagonal(n)
            assert 1.0 < omega < 2.0, f"ω_opt={omega} hors de ]1,2[ pour n={n}"

    def test_omega_augmente_avec_n(self):
        o10 = omega_optimal_tridiagonal(10)
        o100 = omega_optimal_tridiagonal(100)
        assert o100 > o10, "ω_opt doit augmenter avec n"


class TestComparerSolveurs:
    def test_retourne_trois_methodes(self):
        A, b = matrice_poisson_1d(10)
        res = comparer_solveurs(A, b)
        assert "Jacobi" in res
        assert "Gauss-Seidel" in res
        assert "SOR" in res
        assert "meta" in res

    def test_hierarchie_vitesse(self):
        n = 30
        A, b = matrice_poisson_1d(n)
        res = comparer_solveurs(A, b, tolerance=1e-10)
        it_j = res["Jacobi"]["iterations"]
        it_gs = res["Gauss-Seidel"]["iterations"]
        it_sor = res["SOR"]["iterations"]
        assert it_sor <= it_gs <= it_j, \
            f"Hiérarchie attendue SOR≤GS≤Jacobi, obtenu : SOR={it_sor}, GS={it_gs}, J={it_j}"

    def test_residu_vrai_present(self):
        A, b = matrice_poisson_1d(10)
        res = comparer_solveurs(A, b)
        for methode in ["Jacobi", "Gauss-Seidel", "SOR"]:
            assert "residu_vrai" in res[methode]
            assert res[methode]["residu_vrai"] < 1e-5


class TestMatriceDiffusionStationnaire:
    def test_diagonale_dominante(self):
        A, b = matrice_diffusion_stationnaire(20, D=0.5, lambda_=0.1)
        n = len(A)
        for i in range(n):
            hors_diag = sum(abs(A[i][j]) for j in range(n) if j != i)
            assert abs(A[i][i]) > hors_diag, f"Ligne {i} non strictement dominante"

    def test_lambda_non_positif_leve_erreur(self):
        with pytest.raises(ValueError):
            matrice_diffusion_stationnaire(10, lambda_=0.0)
        with pytest.raises(ValueError):
            matrice_diffusion_stationnaire(10, lambda_=-0.1)

    def test_coherence_entre_solveurs(self):
        A, b = matrice_diffusion_stationnaire(15, D=0.5, lambda_=0.1, source=1.0)
        n = 15
        omega = omega_optimal_tridiagonal(n)
        res_j = jacobi(A, b, tolerance=1e-10, max_iterations=5000)
        res_gs = gauss_seidel(A, b, tolerance=1e-10, max_iterations=5000)
        res_sor = sor(A, b, omega=omega, tolerance=1e-10, max_iterations=5000)
        for i in range(n):
            assert abs(res_j["solution"][i] - res_gs["solution"][i]) < 1e-6
            assert abs(res_j["solution"][i] - res_sor["solution"][i]) < 1e-6
