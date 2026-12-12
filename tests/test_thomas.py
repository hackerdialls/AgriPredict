"""
Tests unitaires — Algorithme de Thomas (solveur tridiagonal O(n)).
"""

import sys, os, math, pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agripredict_core.numerics.thomas import thomas, thomas_depuis_matrice, verifier_tridiagonale


class TestThomas:
    def test_systeme_simple_3x3(self):
        sous = [0.0, -1.0, -1.0]
        diag = [2.0, 2.0, 2.0]
        supra = [-1.0, -1.0, 0.0]
        b = [1.0, 0.0, 1.0]
        x = thomas(sous, diag, supra, b)
        assert len(x) == 3
        # Vérification Ax = b
        for i in range(3):
            ax = diag[i] * x[i]
            if i > 0: ax += sous[i] * x[i-1]
            if i < 2: ax += supra[i] * x[i+1]
            assert abs(ax - b[i]) < 1e-10, f"Résidu trop grand en i={i}"

    def test_solution_analytique_poisson(self):
        # -u'' = 1, u(0)=u(1)=0 → u(x) = x(1-x)/2
        n = 20
        h = 1.0 / (n + 1)
        sous = [0.0] * n       # longueur n, premier élément ignoré
        diag = [2.0 / h**2] * n
        supra = [0.0] * n      # longueur n, dernier élément ignoré
        for i in range(1, n):
            sous[i] = -1.0 / h**2
        for i in range(n - 1):
            supra[i] = -1.0 / h**2
        b = [1.0] * n
        x = thomas(sous, diag, supra, b)
        for i in range(n):
            xi = (i + 1) * h
            u_exact = xi * (1 - xi) / 2
            assert abs(x[i] - u_exact) < 1e-8, f"Erreur en x={xi:.3f}: {x[i]:.6f} ≠ {u_exact:.6f}"

    def test_longueurs_incoherentes_raise(self):
        with pytest.raises(ValueError):
            thomas([0.0, -1.0], [2.0, 2.0, 2.0], [-1.0, 0.0], [1.0, 0.0, 1.0])

    def test_pivot_nul_raise(self):
        sous = [0.0, -1.0]
        diag = [0.0, 2.0]   # pivot nul !
        supra = [-1.0, 0.0]
        with pytest.raises(ZeroDivisionError):
            thomas(sous, diag, supra, [1.0, 1.0])

    def test_grand_systeme_100(self):
        n = 100
        sous = [0.0] + [-1.0] * (n - 1)
        diag = [2.0] * n
        supra = [-1.0] * (n - 1) + [0.0]
        b = [1.0] * n
        x = thomas(sous, diag, supra, b)
        assert len(x) == n
        # Vérification résidu
        for i in range(n):
            ax = diag[i] * x[i]
            if i > 0: ax += sous[i] * x[i-1]
            if i < n-1: ax += supra[i] * x[i+1]
            assert abs(ax - b[i]) < 1e-8

    def test_thomas_depuis_matrice(self):
        A = [[2.0, -1.0, 0.0], [-1.0, 2.0, -1.0], [0.0, -1.0, 2.0]]
        b = [1.0, 0.0, 1.0]
        x = thomas_depuis_matrice(A, b)
        for i in range(3):
            ax = sum(A[i][j] * x[j] for j in range(3))
            assert abs(ax - b[i]) < 1e-10

    def test_verifier_tridiagonale_vrai(self):
        A = [[2.0, -1.0, 0.0], [-1.0, 2.0, -1.0], [0.0, -1.0, 2.0]]
        assert verifier_tridiagonale(A) is True

    def test_verifier_tridiagonale_faux(self):
        A = [[2.0, -1.0, 1.0], [-1.0, 2.0, -1.0], [0.0, -1.0, 2.0]]
        assert verifier_tridiagonale(A) is False
