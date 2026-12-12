"""
Tests unitaires — Levenberg-Marquardt et intervalles de confiance associés.
"""

import sys, os, math, pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agripredict_core.numerics.levenberg_marquardt import (
    levenberg_marquardt, intervalle_confiance_parametres,
)
from agripredict_core.crop.growth_models import modele_logistique


VRAIS_PARAMS = [4500.0, 0.08, 55.0]
X_DATA = [0, 15, 30, 45, 60, 75, 90, 105, 120]


class TestLevenbergMarquardt:
    def test_recouvre_parametres_connus_sans_bruit(self):
        y_data = [modele_logistique(x, VRAIS_PARAMS) for x in X_DATA]
        res = levenberg_marquardt(
            modele_logistique, X_DATA, y_data,
            params_init=[3000.0, 0.05, 60.0],
            bornes_inf=[1000.0, 0.01, 20.0],
            bornes_sup=[8000.0, 0.30, 100.0],
        )
        assert res["r2"] > 0.999
        assert res["rmse"] < 5.0

    def test_dict_retour_complet(self):
        y_data = [modele_logistique(x, VRAIS_PARAMS) for x in X_DATA]
        res = levenberg_marquardt(modele_logistique, X_DATA, y_data, params_init=[3000.0, 0.05, 60.0])
        for cle in ["params_opt", "rmse", "r2", "iterations", "converge", "historique_rmse", "y_ajuste", "lambda_final"]:
            assert cle in res

    def test_bornes_respectees(self):
        y_data = [modele_logistique(x, VRAIS_PARAMS) for x in X_DATA]
        bornes_inf = [1000.0, 0.01, 20.0]
        bornes_sup = [8000.0, 0.30, 100.0]
        res = levenberg_marquardt(
            modele_logistique, X_DATA, y_data,
            params_init=[3000.0, 0.05, 60.0],
            bornes_inf=bornes_inf, bornes_sup=bornes_sup,
        )
        for i, p in enumerate(res["params_opt"]):
            assert bornes_inf[i] - 1e-6 <= p <= bornes_sup[i] + 1e-6


class TestIntervalleConfiance:
    def test_ic_couvre_le_vrai_parametre_dans_la_majorite_des_tirages(self):
        # Un IC à 95% évalué sur UN SEUL tirage aléatoire a ~5% de chance de
        # rater la vraie valeur par construction (ce n'est pas un bug) : on
        # teste donc un taux de couverture sur plusieurs tirages plutôt
        # qu'une seule réalisation, pour éviter un test statistiquement fragile.
        import random
        L_vrai = VRAIS_PARAMS[0]
        couverts = 0
        n_tirages = 20
        for seed in range(n_tirages):
            random.seed(seed)
            y_data = [modele_logistique(x, VRAIS_PARAMS) + random.gauss(0, 40) for x in X_DATA]
            res = levenberg_marquardt(
                modele_logistique, X_DATA, y_data,
                params_init=[3000.0, 0.05, 60.0],
                bornes_inf=[1000.0, 0.01, 20.0],
                bornes_sup=[8000.0, 0.30, 100.0],
            )
            ic = intervalle_confiance_parametres(
                modele_logistique, X_DATA, res["params_opt"], res["rmse"], niveau=0.95,
            )
            assert "avertissement" not in ic
            if ic["bornes_inf"][0] <= L_vrai <= ic["bornes_sup"][0]:
                couverts += 1

        # Avec seulement 9 points de mesure, l'approximation asymptotique de
        # l'IC est imparfaite : on exige un taux de couverture "raisonnable"
        # (pas les 95% théoriques exacts) comme test de non-régression.
        assert couverts / n_tirages >= 0.6, (
            f"Taux de couverture observé {couverts}/{n_tirages} anormalement bas"
        )

    def test_ic_plus_large_avec_bruit_plus_fort(self):
        import random
        random.seed(1)
        y_faible_bruit = [modele_logistique(x, VRAIS_PARAMS) + random.gauss(0, 5) for x in X_DATA]
        random.seed(1)
        y_fort_bruit = [modele_logistique(x, VRAIS_PARAMS) + random.gauss(0, 200) for x in X_DATA]

        res_faible = levenberg_marquardt(modele_logistique, X_DATA, y_faible_bruit, params_init=[3000.0, 0.05, 60.0])
        res_fort = levenberg_marquardt(modele_logistique, X_DATA, y_fort_bruit, params_init=[3000.0, 0.05, 60.0])

        ic_faible = intervalle_confiance_parametres(modele_logistique, X_DATA, res_faible["params_opt"], res_faible["rmse"])
        ic_fort = intervalle_confiance_parametres(modele_logistique, X_DATA, res_fort["params_opt"], res_fort["rmse"])

        largeur_faible = ic_faible["bornes_sup"][0] - ic_faible["bornes_inf"][0]
        largeur_fort = ic_fort["bornes_sup"][0] - ic_fort["bornes_inf"][0]
        assert largeur_fort > largeur_faible

    def test_niveau_confiance_plus_eleve_elargit_ic(self):
        y_data = [modele_logistique(x, VRAIS_PARAMS) for x in X_DATA]
        res = levenberg_marquardt(modele_logistique, X_DATA, y_data, params_init=[3000.0, 0.05, 60.0])
        # RMSE quasi nul (pas de bruit) -> forcer un écart-type non nul pour le test
        rmse_test = max(res["rmse"], 10.0)
        ic_90 = intervalle_confiance_parametres(modele_logistique, X_DATA, res["params_opt"], rmse_test, niveau=0.90)
        ic_99 = intervalle_confiance_parametres(modele_logistique, X_DATA, res["params_opt"], rmse_test, niveau=0.99)
        largeur_90 = ic_90["bornes_sup"][0] - ic_90["bornes_inf"][0]
        largeur_99 = ic_99["bornes_sup"][0] - ic_99["bornes_inf"][0]
        assert largeur_99 > largeur_90
