"""
Tests unitaires — Règle de Simpson (composite et adaptative).
"""

import sys, os, math, pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agripredict_core.numerics.simpson import (
    simpson_composite, simpson_discret, simpson_adaptatif,
    accumulation_thermique, integrer_serie_temporelle,
)


class TestSimpsonComposite:
    def test_polynome_degre_3(self):
        # Simpson exact pour deg <= 3 (erreur O(h⁴) → nulle pour polynômes deg ≤ 3)
        f = lambda x: x**3
        res = simpson_composite(f, 0, 1, n=100)
        assert abs(res["valeur"] - 0.25) < 1e-10

    def test_sinus(self):
        # ∫_0^π sin(x) dx = 2
        res = simpson_composite(math.sin, 0, math.pi, n=1000)
        assert abs(res["valeur"] - 2.0) < 1e-8

    def test_exponentielle(self):
        # ∫_0^1 e^x dx = e - 1
        res = simpson_composite(math.exp, 0, 1, n=200)
        exact = math.e - 1
        assert abs(res["valeur"] - exact) < 1e-8

    def test_constante(self):
        res = simpson_composite(lambda x: 5.0, 0, 10, n=10)
        assert abs(res["valeur"] - 50.0) < 1e-10

    def test_n_impair_corrige(self):
        res = simpson_composite(math.sin, 0, math.pi, n=7)
        # n=7 → corrigé en 8
        assert res["n_sous_int"] % 2 == 0

    def test_erreur_estimee_positive(self):
        res = simpson_composite(math.exp, 0, 1, n=50)
        assert res["erreur_est"] >= 0

    def test_bornes_invalides_raise(self):
        with pytest.raises(ValueError):
            simpson_composite(math.sin, 1, 0)

    def test_dict_keys(self):
        res = simpson_composite(lambda x: x, 0, 1, n=10)
        assert "valeur" in res
        assert "pas_h" in res
        assert "points_x" in res
        assert "points_y" in res


class TestSimpsonDiscret:
    def test_valeurs_uniformes(self):
        # f(x) = 2 sur [0, 4] → intégrale = 8
        xs = [0.0, 1.0, 2.0, 3.0, 4.0]
        ys = [2.0, 2.0, 2.0, 2.0, 2.0]
        res = simpson_discret(xs, ys)
        assert abs(res - 8.0) < 1e-10

    def test_parabole(self):
        # ∫_0^2 x² dx = 8/3
        n = 100
        xs = [i * 2.0 / n for i in range(n + 1)]
        ys = [x**2 for x in xs]
        res = simpson_discret(xs, ys)
        assert abs(res - 8.0/3.0) < 1e-6


class TestSimpsonAdaptatif:
    def test_sinus(self):
        res = simpson_adaptatif(math.sin, 0, math.pi, tolerance=1e-10)
        assert abs(res["valeur"] - 2.0) < 1e-8

    def test_retourne_dict(self):
        res = simpson_adaptatif(math.exp, 0, 1)
        assert "valeur" in res
        assert "evaluations" in res


class TestAccumulationThermique:
    def test_sans_croissance(self):
        # Températures sous T_base → GDD = 0
        t_min = [5.0] * 10
        t_max = [9.0] * 10
        res = accumulation_thermique(t_min, t_max, t_base=10.0)
        assert res["total_gdd"] == 0.0

    def test_croissance_maximale(self):
        # Températures bien au-dessus de T_base
        t_min = [20.0] * 30
        t_max = [30.0] * 30
        res = accumulation_thermique(t_min, t_max, t_base=10.0)
        assert res["total_gdd"] > 0
        assert len(res["gdd_journalier"]) == 30
        assert len(res["gdd_cumule"]) == 30

    def test_cumul_croissant(self):
        t_min = [18.0] * 20
        t_max = [32.0] * 20
        res = accumulation_thermique(t_min, t_max, t_base=10.0)
        cumul = res["gdd_cumule"]
        for i in range(1, len(cumul)):
            assert cumul[i] >= cumul[i-1], "Le cumul GDD doit être croissant"

    def test_longueurs_incoherentes_raise(self):
        with pytest.raises(ValueError):
            accumulation_thermique([20.0, 20.0], [30.0, 30.0, 30.0])


class TestIntegrerSerieTemporelle:
    def test_valeurs_constantes(self):
        # 10 jours × 5°C/j = 50°C·j
        res = integrer_serie_temporelle([5.0] * 11, pas_temps=1.0)
        assert abs(res - 50.0) < 1e-8

    def test_trop_peu_raise(self):
        with pytest.raises(ValueError):
            integrer_serie_temporelle([5.0])
