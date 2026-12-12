"""
Validation croisée — comparaison des implémentations "from scratch" du
projet (contrainte académique : Python pur) à des bibliothèques numériques
établies (numpy/scipy), utilisées ici uniquement comme **oracle de
validation**, jamais comme remplacement des algorithmes enseignés.

`numpy`/`scipy` sont déjà listés comme dépendances de la couche
application (voir requirements.txt) ; ce fichier les active pour l'usage
explicitement prévu : vérifier que les solveurs/algorithmes du cours
convergent vers la même solution qu'une implémentation de référence.
"""

import sys, os, math, pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

np = pytest.importorskip("numpy")
scipy_linalg = pytest.importorskip("scipy.linalg")
scipy_optimize = pytest.importorskip("scipy.optimize")

from agripredict_core.numerics.iterative_solvers import (
    jacobi, gauss_seidel, sor, matrice_poisson_1d, matrice_diffusion_stationnaire,
    omega_optimal_tridiagonal,
)
from agripredict_core.numerics.thomas import thomas
from agripredict_core.numerics.levenberg_marquardt import levenberg_marquardt
from agripredict_core.crop.growth_models import modele_logistique


class TestSolveursIteratifsVsNumpy:
    @pytest.mark.parametrize("n", [10, 30, 50])
    def test_jacobi_vs_numpy_poisson(self, n):
        # Jacobi est le plus lent des trois solveurs (hiérarchie SOR≤GS≤Jacobi
        # démontrée ailleurs dans le projet) : il lui faut nettement plus
        # d'itérations que GS/SOR pour atteindre la même tolérance à n=50.
        A, b = matrice_poisson_1d(n)
        x_ref = np.linalg.solve(np.array(A), np.array(b))
        res = jacobi(A, b, tolerance=1e-8, max_iterations=20000)
        assert res["converge"]
        assert np.allclose(res["solution"], x_ref, atol=1e-5)

    @pytest.mark.parametrize("n", [10, 30, 50])
    def test_gauss_seidel_vs_numpy_diffusion(self, n):
        A, b = matrice_diffusion_stationnaire(n, D=0.5, lambda_=0.1)
        x_ref = np.linalg.solve(np.array(A), np.array(b))
        res = gauss_seidel(A, b, tolerance=1e-10, max_iterations=5000)
        assert res["converge"]
        assert np.allclose(res["solution"], x_ref, atol=1e-6)

    @pytest.mark.parametrize("n", [10, 30, 50])
    def test_sor_vs_numpy_diffusion(self, n):
        A, b = matrice_diffusion_stationnaire(n, D=0.5, lambda_=0.1)
        x_ref = np.linalg.solve(np.array(A), np.array(b))
        omega = omega_optimal_tridiagonal(n)
        res = sor(A, b, omega=omega, tolerance=1e-10, max_iterations=5000)
        assert res["converge"]
        assert np.allclose(res["solution"], x_ref, atol=1e-6)


class TestThomasVsScipySolveBanded:
    @pytest.mark.parametrize("n", [5, 20, 60])
    def test_thomas_vs_solve_banded(self, n):
        A, b = matrice_diffusion_stationnaire(n, D=0.7, lambda_=0.2)

        sous_diag = [0.0] + [A[i][i - 1] for i in range(1, n)]
        diag = [A[i][i] for i in range(n)]
        sur_diag = [A[i][i + 1] for i in range(n - 1)] + [0.0]

        x_thomas = thomas(sous_diag, diag, sur_diag, b)

        # Format bande attendu par scipy.linalg.solve_banded : (1, 1) ci-dessous
        ab = np.zeros((3, n))
        ab[0, 1:] = sur_diag[:-1]
        ab[1, :] = diag
        ab[2, :-1] = sous_diag[1:]
        x_scipy = scipy_linalg.solve_banded((1, 1), ab, np.array(b))

        assert np.allclose(x_thomas, x_scipy, atol=1e-8)


class TestLevenbergMarquardtVsScipyCurveFit:
    def test_calibration_logistique_vs_curve_fit(self):
        # Données synthétiques générées à partir d'une logistique connue
        vrai_params = [4500.0, 0.08, 55.0]
        x_data = [0, 15, 30, 45, 60, 75, 90, 105, 120]
        y_data = [modele_logistique(x, vrai_params) for x in x_data]

        res_lm = levenberg_marquardt(
            modele_logistique, x_data, y_data,
            params_init=[3000.0, 0.05, 60.0],
            bornes_inf=[1000.0, 0.01, 20.0],
            bornes_sup=[8000.0, 0.30, 100.0],
        )

        def f_scipy(x, L, k, t0):
            return L / (1.0 + np.exp(-k * (x - t0)))

        popt, _ = scipy_optimize.curve_fit(
            f_scipy, x_data, y_data, p0=[3000.0, 0.05, 60.0], maxfev=5000,
        )

        # Les deux optimiseurs doivent converger vers des rendements ajustés
        # quasi identiques (comparer les paramètres bruts est plus fragile,
        # la logistique étant faiblement identifiable près de la solution).
        y_lm = [modele_logistique(x, res_lm["params_opt"]) for x in x_data]
        y_scipy = [f_scipy(x, *popt) for x in x_data]
        assert np.allclose(y_lm, y_scipy, rtol=1e-2)
        assert res_lm["r2"] > 0.999
