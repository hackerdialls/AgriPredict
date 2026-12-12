"""
Calibration des modèles de croissance par Levenberg-Marquardt.
"""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from agripredict_core.numerics.levenberg_marquardt import levenberg_marquardt
from agripredict_core.crop.growth_models import (
    modele_logistique, modele_gompertz, modele_richards, obtenir_parametres
)


def calibrer_modele_croissance(
    culture: str,
    jours_mesures: list[float],
    biomasse_mesures: list[float],
    modele: str | None = None,
) -> dict:
    """
    Calibre un modèle de croissance sur des données terrain par LM.

    Args:
        culture          : Nom de la culture (mais, riz, manioc, ...).
        jours_mesures    : Jours depuis la plantation.
        biomasse_mesures : Biomasse ou rendement mesurés (kg/ha).
        modele           : 'logistique' | 'gompertz' | 'richards' (auto si None).

    Returns:
        dict avec paramètres optimaux, RMSE, R², courbe ajustée.
    """
    ref = obtenir_parametres(culture)
    modele = modele or ref["modele"]

    if modele == "logistique":
        f_model = modele_logistique
    elif modele == "gompertz":
        f_model = modele_gompertz
    elif modele == "richards":
        f_model = modele_richards
    else:
        raise ValueError(f"Modèle inconnu : '{modele}'")

    resultats_lm = levenberg_marquardt(
        f_model=f_model,
        x_data=jours_mesures,
        y_data=biomasse_mesures,
        params_init=ref["params_init"],
        bornes_inf=ref["bornes_inf"],
        bornes_sup=ref["bornes_sup"],
        tolerance=1e-8,
        max_iterations=500,
    )

    # Génération de la courbe ajustée complète
    duree = ref["duree_jours"]
    jours_courbe = [float(j) for j in range(0, duree + 1)]
    params_opt = resultats_lm["params_opt"]
    courbe_ajustee = [f_model(j, params_opt) for j in jours_courbe]

    return {
        "culture": culture,
        "modele": modele,
        "params_opt": params_opt,
        "rmse": resultats_lm["rmse"],
        "r2": resultats_lm["r2"],
        "iterations_lm": resultats_lm["iterations"],
        "converge": resultats_lm["converge"],
        "historique_rmse": resultats_lm["historique_rmse"],
        "jours_courbe": jours_courbe,
        "courbe_ajustee": courbe_ajustee,
        "jours_mesures": jours_mesures,
        "biomasse_mesures": biomasse_mesures,
    }
