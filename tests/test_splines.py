"""
Tests unitaires — Splines quadratiques C¹.
"""

import sys, os, math, pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agripredict_core.numerics.splines_quadratiques import SplineQuadratique, interpoler_croissance


class TestSplineQuadratique:
    def setup_method(self):
        self.xs = [0.0, 1.0, 2.0, 3.0, 4.0]
        self.ys = [0.0, 1.0, 0.0, 1.0, 0.0]
        self.spl = SplineQuadratique(self.xs, self.ys)

    def test_interpolation_noeuds(self):
        for xi, yi in zip(self.xs, self.ys):
            assert abs(self.spl(xi) - yi) < 1e-10, f"S({xi}) = {self.spl(xi)} ≠ {yi}"

    def test_erreur_interpolation_nulle(self):
        err = self.spl.erreur_interpolation()
        assert err < 1e-10

    def test_continuite_c1(self):
        assert self.spl.verifier_continuite_c1()

    def test_domaine_extrapolation(self):
        # Hors domaine : pas de crash
        val = self.spl(-1.0)
        assert isinstance(val, float)
        val2 = self.spl(10.0)
        assert isinstance(val2, float)

    def test_derivee_noeud_0(self):
        # Dérivée au premier nœud = derivee_gauche = 0 (défaut)
        d = self.spl.derivee(0.0)
        assert abs(d) < 1e-10

    def test_nb_morceaux(self):
        coefs = self.spl.coefficients()
        assert len(coefs) == len(self.xs) - 1

    def test_valeurs_negatives_autorisees(self):
        xs2 = [0.0, 1.0, 2.0]
        ys2 = [-5.0, 3.0, -2.0]
        spl2 = SplineQuadratique(xs2, ys2)
        assert abs(spl2(0.0) - (-5.0)) < 1e-10
        assert abs(spl2(2.0) - (-2.0)) < 1e-10

    def test_evaluer_multiple(self):
        pts = [0.5, 1.5, 2.5]
        vals = self.spl.evaluer_multiple(pts)
        assert len(vals) == 3
        for v in vals:
            assert isinstance(v, float)

    def test_repr(self):
        r = repr(self.spl)
        assert "SplineQuadratique" in r
        assert "n_noeuds=5" in r

    def test_xs_non_croissants_raise(self):
        with pytest.raises(ValueError):
            SplineQuadratique([0.0, 2.0, 1.0], [0.0, 1.0, 0.5])

    def test_longueurs_incoherentes_raise(self):
        with pytest.raises(ValueError):
            SplineQuadratique([0.0, 1.0], [0.0, 1.0, 2.0])

    def test_trop_peu_de_points_raise(self):
        with pytest.raises(ValueError):
            SplineQuadratique([0.0], [1.0])


class TestInterpolerCroissance:
    def test_interpolation_mais(self):
        jours = [0.0, 30.0, 60.0, 90.0, 120.0]
        biomasse = [0.0, 500.0, 2500.0, 4200.0, 4400.0]
        valeurs, spl = interpoler_croissance(jours, biomasse, [15.0, 45.0, 75.0])
        assert len(valeurs) == 3
        assert all(v >= 0 for v in valeurs)
        assert isinstance(spl, SplineQuadratique)

    def test_continuite_croissance(self):
        jours = [0.0, 40.0, 80.0, 120.0]
        biomasse = [0.0, 1200.0, 3800.0, 4500.0]
        _, spl = interpoler_croissance(jours, biomasse, [])
        assert spl.verifier_continuite_c1()
