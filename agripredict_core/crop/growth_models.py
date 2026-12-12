"""
Modèles mathématiques de croissance des cultures.

Modèles sigmoïdaux implémentés :
    - Logistique    : croissance symétrique autour du point d'inflexion
    - Gompertz      : croissance asymétrique (inflexion plus tôt)
    - Richards (β)  : généralisation flexible des deux précédents

Ces modèles sont calibrés par Levenberg-Marquardt sur des données terrain.
"""

import math


# ─────────────────────────────────────────────────────────────────────────────
# Modèle logistique (Verhulst 1838)
# ─────────────────────────────────────────────────────────────────────────────

def modele_logistique(t: float, params: list[float]) -> float:
    """
    Modèle logistique de croissance.

    f(t; L, k, t0) = L / (1 + exp(-k·(t - t0)))

    Args:
        t      : Temps (jours depuis plantation).
        params : [L, k, t0]
            L  : capacité limite (rendement max, kg/ha)
            k  : taux de croissance intrinsèque (1/jour)
            t0 : temps au point d'inflexion (jours)

    Returns:
        Biomasse ou rendement estimé.
    """
    L, k, t0 = params
    exponent = -k * (t - t0)
    # Protection contre overflow
    if exponent > 500:
        return 0.0
    if exponent < -500:
        return L
    return L / (1.0 + math.exp(exponent))


def taux_croissance_logistique(t: float, params: list[float]) -> float:
    """Dérivée df/dt du modèle logistique (taux de croissance instantané)."""
    L, k, t0 = params
    y = modele_logistique(t, params)
    return k * y * (1.0 - y / L)


# ─────────────────────────────────────────────────────────────────────────────
# Modèle de Gompertz (1825)
# ─────────────────────────────────────────────────────────────────────────────

def modele_gompertz(t: float, params: list[float]) -> float:
    """
    Modèle de Gompertz.

    f(t; a, b, c) = a · exp(-b · exp(-c·t))

    Args:
        params : [a, b, c]
            a  : asymptote supérieure (rendement max)
            b  : déplacement horizontal (b > 0)
            c  : taux de croissance (c > 0)

    Propriétés :
        - Point d'inflexion à t* = ln(b)/c
        - Valeur à l'inflexion : a/e ≈ 0.368·a
        - Croissance asymétrique (décélère plus lentement que le logistique)
    """
    a, b, c = params
    if b <= 0 or c <= 0:
        return float("nan")
    exp_inner = -b * math.exp(-c * t)
    if exp_inner < -500:
        return a
    return a * math.exp(exp_inner)


def taux_croissance_gompertz(t: float, params: list[float]) -> float:
    """Dérivée df/dt du modèle de Gompertz."""
    a, b, c = params
    y = modele_gompertz(t, params)
    return y * b * c * math.exp(-c * t)


# ─────────────────────────────────────────────────────────────────────────────
# Modèle de Richards (généralisation)
# ─────────────────────────────────────────────────────────────────────────────

def modele_richards(t: float, params: list[float]) -> float:
    """
    Modèle de Richards (Von Bertalanffy généralisé).

    f(t; L, k, t0, nu) = L / (1 + nu·exp(-k·(t-t0)))^(1/nu)

    Cas particuliers :
        nu → 0 : Gompertz
        nu  = 1 : Logistique standard

    Args:
        params : [L, k, t0, nu]
            nu : paramètre d'asymétrie (nu > 0)
    """
    L, k, t0, nu = params
    if nu <= 0:
        return float("nan")
    arg = 1.0 + nu * math.exp(-k * (t - t0))
    if arg <= 0:
        return L
    return L / (arg ** (1.0 / nu))


# ─────────────────────────────────────────────────────────────────────────────
# Paramètres de référence par culture (Côte d'Ivoire)
# ─────────────────────────────────────────────────────────────────────────────

PARAMETRES_REFERENCE = {
    "mais": {
        "modele": "logistique",
        "params_init": [4500.0, 0.08, 55.0],   # [rendement_max, k, t_inflexion]
        "bornes_inf": [1000.0, 0.01, 20.0],
        "bornes_sup": [8000.0, 0.30, 100.0],
        "duree_jours": 120,
        "gdd_requis": 2700,
        "unite": "kg/ha grain sec",
    },
    "manioc": {
        "modele": "gompertz",
        "params_init": [25000.0, 3.0, 0.015],  # [asymptote, b, c]
        "bornes_inf": [5000.0, 0.5, 0.003],
        "bornes_sup": [40000.0, 10.0, 0.06],
        "duree_jours": 270,
        "gdd_requis": 5000,
        "unite": "kg/ha tubercules frais",
    },
    "riz": {
        "modele": "logistique",
        "params_init": [5500.0, 0.07, 60.0],
        "bornes_inf": [2000.0, 0.02, 30.0],
        "bornes_sup": [9000.0, 0.25, 100.0],
        "duree_jours": 120,
        "gdd_requis": 2800,
        "unite": "kg/ha grain sec",
    },
    "igname": {
        "modele": "gompertz",
        "params_init": [20000.0, 4.0, 0.012],
        "bornes_inf": [5000.0, 1.0, 0.003],
        "bornes_sup": [35000.0, 10.0, 0.05],
        "duree_jours": 240,
        "gdd_requis": 4500,
        "unite": "kg/ha tubercules frais",
    },
    "cacao": {
        "modele": "logistique",
        "params_init": [1500.0, 0.04, 100.0],
        "bornes_inf": [300.0, 0.01, 50.0],
        "bornes_sup": [3000.0, 0.15, 200.0],
        "duree_jours": 180,
        "gdd_requis": 4000,
        "unite": "kg/ha fèves sèches",
    },
    "cafe": {
        "modele": "logistique",
        "params_init": [1200.0, 0.035, 90.0],
        "bornes_inf": [200.0, 0.01, 40.0],
        "bornes_sup": [2500.0, 0.12, 160.0],
        "duree_jours": 150,
        "gdd_requis": 3500,
        "unite": "kg/ha cerises sèches",
    },
}


def obtenir_parametres(culture: str) -> dict:
    """Retourne les paramètres de référence pour une culture donnée."""
    culture_lower = culture.lower()
    if culture_lower not in PARAMETRES_REFERENCE:
        cultures_dispo = list(PARAMETRES_REFERENCE.keys())
        raise ValueError(
            f"Culture '{culture}' non reconnue. Cultures disponibles : {cultures_dispo}"
        )
    return PARAMETRES_REFERENCE[culture_lower]
