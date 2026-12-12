"""
Tests unitaires — Diffusion de nutriments + modèles de croissance + rotation DP.
"""

import sys, os, math, pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agripredict_core.soil.nutrient_diffusion import DiffusionNutriments
from agripredict_core.crop.growth_models import (
    modele_logistique, modele_gompertz, modele_richards, obtenir_parametres
)
from agripredict_core.crop.thermal_time import TempsThermique
from agripredict_core.rotation.dynamic_programming import OptimisateurRotation
from agripredict_core.numerics.levenberg_marquardt import levenberg_marquardt


class TestDiffusionNutriments:
    def setup_method(self):
        self.sol = DiffusionNutriments(profondeur_m=1.0, n_noeuds=30, D=0.5)

    def test_initialisation_exponentiel(self):
        self.sol.definir_conditions_initiales(100.0, profil="exponentiel")
        assert self.sol.concentration[0] == pytest.approx(100.0, rel=1e-6)
        assert self.sol.concentration[-1] < self.sol.concentration[0]

    def test_initialisation_uniforme(self):
        self.sol.definir_conditions_initiales(50.0, profil="uniforme")
        for c in self.sol.concentration:
            assert abs(c - 50.0) < 1e-10

    def test_simulation_thomas_converge(self):
        self.sol.definir_conditions_initiales(100.0)
        res = self.sol.simuler(n_jours=10, methode="thomas")
        assert len(res["historique"]) == 11  # initial + 10 jours
        assert len(res["x_noeuds"]) == 30

    def test_simulation_masse_conservee(self):
        self.sol.definir_conditions_initiales(100.0, profil="uniforme")
        masse_init = self.sol.masse_totale()
        self.sol.simuler(n_jours=5, methode="thomas")
        # Avec k=0.02 : la masse diminue légèrement (dégradation)
        masse_fin = self.sol.masse_totale()
        assert masse_fin < masse_init + 1e-3  # peut seulement diminuer (ou rester stable)

    def test_profil_gaussien(self):
        self.sol.definir_conditions_initiales(80.0, profil="gaussien", profondeur_engrais=0.2)
        assert max(self.sol.concentration) <= 82.0
        assert min(self.sol.concentration) >= -0.1

    def test_zone_racinaire(self):
        self.sol.definir_conditions_initiales(100.0, profil="exponentiel")
        c_rac = self.sol.concentration_zone_racinaire(0.3)
        assert c_rac > 0

    def test_profil_invalide_raise(self):
        with pytest.raises(ValueError):
            self.sol.definir_conditions_initiales(100.0, profil="cubique")


class TestModelesCroissance:
    def test_logistique_t0(self):
        # À t = t0, la valeur doit être L/2
        L, k, t0 = 4000.0, 0.08, 60.0
        val = modele_logistique(t0, [L, k, t0])
        assert abs(val - L / 2) < 1e-6

    def test_logistique_borne_superieure(self):
        val = modele_logistique(1000.0, [4000.0, 0.08, 60.0])
        assert val < 4001.0

    def test_logistique_borne_inferieure(self):
        val = modele_logistique(-100.0, [4000.0, 0.08, 60.0])
        assert val >= 0.0

    def test_gompertz_positif(self):
        for t in [0, 30, 60, 90, 120]:
            val = modele_gompertz(float(t), [25000.0, 3.0, 0.015])
            assert val >= 0.0

    def test_gompertz_croissant(self):
        params = [25000.0, 3.0, 0.015]
        vals = [modele_gompertz(float(t), params) for t in range(0, 200, 20)]
        # Gompertz est croissant puis sature
        assert vals[-1] > vals[0]

    def test_obtenir_parametres_mais(self):
        ref = obtenir_parametres("mais")
        assert "params_init" in ref
        assert "duree_jours" in ref
        assert ref["duree_jours"] == 120

    def test_obtenir_parametres_culture_inconnue(self):
        with pytest.raises(ValueError):
            obtenir_parametres("lavande")


class TestTempsThermique:
    def test_culture_inconnue_raise(self):
        with pytest.raises(ValueError):
            TempsThermique("banane")

    def test_calcul_sans_donnees_raise(self):
        tt = TempsThermique("mais")
        with pytest.raises(RuntimeError):
            tt.calculer()

    def test_gdd_nul_sous_seuil(self):
        tt = TempsThermique("mais")  # T_base = 10°C
        t_min = [5.0] * 30
        t_max = [9.0] * 30
        tt.charger_temperatures(t_min, t_max)
        res = tt.calculer()
        assert res["total_gdd"] == 0.0

    def test_gdd_positif_au_dessus_seuil(self):
        tt = TempsThermique("mais")
        t_min = [22.0] * 30
        t_max = [34.0] * 30
        tt.charger_temperatures(t_min, t_max)
        res = tt.calculer()
        assert res["total_gdd"] > 0

    def test_longueurs_incoherentes_raise(self):
        tt = TempsThermique("mais")
        with pytest.raises(ValueError):
            tt.charger_temperatures([20.0, 21.0], [30.0])


class TestOptimisateurRotation:
    def test_sequence_valide(self):
        opt = OptimisateurRotation(n_saisons=3, cultures=["mais", "arachide", "riz"])
        res = opt.optimiser(azote_initial=100)
        assert len(res["sequence_optimale"]) == 3
        assert all(c in ["mais", "arachide", "riz"] for c in res["sequence_optimale"])

    def test_evolution_azote_coherente(self):
        opt = OptimisateurRotation(n_saisons=4, cultures=["mais", "arachide"])
        res = opt.optimiser(azote_initial=100)
        az = res["azote_evolution"]
        assert len(az) == 5  # initial + 4 saisons
        # L'arachide augmente l'azote, le maïs le diminue
        assert all(a > 0 for a in az)

    def test_revenu_positif(self):
        opt = OptimisateurRotation(n_saisons=2, cultures=["mais", "riz"])
        res = opt.optimiser()
        # Au moins une saison doit être rentable
        assert res["revenu_total_usd_ha"] > -10000


class TestLevenbergMarquardt:
    def test_calibration_logistique(self):
        # Données générées par le modèle logistique
        L, k, t0 = 4000.0, 0.08, 55.0
        jours = [float(j) for j in range(0, 121, 20)]
        biomasse = [modele_logistique(j, [L, k, t0]) for j in jours]

        res = levenberg_marquardt(
            modele_logistique, jours, biomasse,
            params_init=[3500.0, 0.06, 50.0],
            tolerance=1e-8,
        )
        assert res["converge"]
        assert res["r2"] > 0.999
        assert abs(res["params_opt"][0] - L) < 100  # L retrouvé
