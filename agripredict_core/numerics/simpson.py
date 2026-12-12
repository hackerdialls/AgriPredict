"""
Intégration numérique — Règle de Simpson composite et adaptative.

Règle de Simpson composite (ordre 4, erreur O(h⁴)) :
    ∫_a^b f(x)dx ≈ (h/3)·[f(x_0) + 4f(x_1) + 2f(x_2) + 4f(x_3) + ... + f(x_n)]
    avec h = (b-a)/n et n pair.

Applications en AgriPredict :
    - Accumulation thermique (somme de températures au-dessus de T_base)
    - Calcul du rayonnement solaire cumulé
    - Intégration des courbes de croissance pour estimer la biomasse totale
    - Calcul du bilan hydrique sur une période

Référence : Burden & Faires, Numerical Analysis, §4.4
"""

import math
from typing import Callable


# ─────────────────────────────────────────────────────────────────────────────
# Règle de Simpson composite
# ─────────────────────────────────────────────────────────────────────────────

def simpson_composite(
    f: Callable[[float], float],
    a: float,
    b: float,
    n: int = 100,
) -> dict:
    """
    Intègre f sur [a, b] par la règle de Simpson composite.

    Formule :
        ∫_a^b f(x)dx ≈ (h/3)·[f(x_0) + 4Σ_{i impair} f(x_i) + 2Σ_{i pair≠0,n} f(x_i) + f(x_n)]

    Args:
        f : Fonction à intégrer (doit accepter un float, retourner un float).
        a : Borne inférieure.
        b : Borne supérieure.
        n : Nombre de sous-intervalles (doit être pair, sinon n+1 est utilisé).

    Returns:
        dict avec clés :
            valeur     (float)      — résultat de l'intégrale
            n_sous_int (int)        — nombre de sous-intervalles utilisés
            pas_h      (float)      — pas de discrétisation h
            points_x   (list[float])— nœuds utilisés
            points_y   (list[float])— f évaluée aux nœuds
            erreur_est (float)      — estimation de l'erreur (Richardson)
    """
    if a >= b:
        raise ValueError(f"Borne inférieure a={a} doit être strictement < b={b}.")
    if n < 2:
        n = 2
    if n % 2 != 0:
        n += 1  # Simpson requiert un nombre pair de sous-intervalles

    h = (b - a) / n
    points_x = [a + i * h for i in range(n + 1)]
    points_y = [f(x) for x in points_x]

    # Calcul des coefficients Simpson : 1, 4, 2, 4, 2, ..., 4, 1
    integral = points_y[0] + points_y[n]
    for i in range(1, n):
        if i % 2 == 1:
            integral += 4.0 * points_y[i]
        else:
            integral += 2.0 * points_y[i]
    integral *= h / 3.0

    # Estimation de l'erreur par Richardson (comparaison avec n/2 sous-intervalles)
    erreur_estimee = _estimer_erreur_richardson(f, a, b, n, integral)

    return {
        "valeur": integral,
        "n_sous_int": n,
        "pas_h": h,
        "points_x": points_x,
        "points_y": points_y,
        "erreur_est": erreur_estimee,
    }


def _estimer_erreur_richardson(
    f: Callable, a: float, b: float, n: int, i_fin: float
) -> float:
    """
    Estimation de l'erreur par Richardson (comparaison avec n//2 intervalles).
    Pour Simpson (ordre 4) : erreur ≈ |I_n - I_{n/2}| / 15
    """
    n_grossier = max(2, n // 2)
    if n_grossier % 2 != 0:
        n_grossier += 1
    h_gros = (b - a) / n_grossier
    integral_gros = f(a) + f(b)
    for i in range(1, n_grossier):
        coeff = 4.0 if i % 2 == 1 else 2.0
        integral_gros += coeff * f(a + i * h_gros)
    integral_gros *= h_gros / 3.0
    return abs(i_fin - integral_gros) / 15.0


# ─────────────────────────────────────────────────────────────────────────────
# Règle de Simpson sur données discrètes (températures mesurées)
# ─────────────────────────────────────────────────────────────────────────────

def simpson_discret(
    xs: list[float],
    ys: list[float],
) -> float:
    """
    Intègre une fonction définie par des paires (x_i, y_i) avec la règle de Simpson.
    Suppose que les xs sont équidistants.

    Utile pour intégrer des séries temporelles (températures journalières, etc.)

    Args:
        xs : Abscisses (équidistantes).
        ys : Ordonnées correspondantes.

    Returns:
        Valeur approchée de l'intégrale.
    """
    n = len(xs) - 1
    if n < 2:
        raise ValueError("Au moins 3 points (n=2 sous-intervalles) nécessaires.")

    if n % 2 != 0:
        # Intégration par trapèzes sur le dernier intervalle si n impair
        n_eff = n - 1
    else:
        n_eff = n

    h = xs[1] - xs[0]

    integral = ys[0] + ys[n_eff]
    for i in range(1, n_eff):
        coeff = 4.0 if i % 2 == 1 else 2.0
        integral += coeff * ys[i]
    integral *= h / 3.0

    # Compenser le dernier intervalle si n était impair
    if n % 2 != 0:
        h_last = xs[n] - xs[n - 1]
        integral += h_last / 2.0 * (ys[n - 1] + ys[n])

    return integral


# ─────────────────────────────────────────────────────────────────────────────
# Simpson adaptatif
# ─────────────────────────────────────────────────────────────────────────────

def simpson_adaptatif(
    f: Callable[[float], float],
    a: float,
    b: float,
    tolerance: float = 1e-8,
    max_profondeur: int = 50,
) -> dict:
    """
    Intégration adaptative par subdivision récursive de Simpson.

    La subdivision est arrêtée lorsque l'erreur locale estimée (Richardson)
    est inférieure à `tolerance · (b-a)/(b-a_initial)`.

    Args:
        f            : Fonction à intégrer.
        a, b         : Bornes d'intégration.
        tolerance    : Tolérance globale sur l'erreur.
        max_profondeur: Profondeur max de récursion.

    Returns:
        dict avec clés 'valeur', 'evaluations', 'profondeur_max'.
    """
    compteur = [0]

    def _simpson_recursive(a_, b_, fa, fb, fm, f_ab, profondeur):
        compteur[0] += 2
        m_gauche = (a_ + (a_ + b_) / 2) / 2
        m_droite = ((a_ + b_) / 2 + b_) / 2
        fm_gauche = f(m_gauche)
        fm_droite = f(m_droite)

        integral_gauche = (b_ - a_) / 12.0 * (fa + 4 * fm_gauche + fm)
        integral_droite = (b_ - a_) / 12.0 * (fm + 4 * fm_droite + fb)
        integral_total = integral_gauche + integral_droite

        erreur = abs(integral_total - f_ab) / 15.0

        if profondeur >= max_profondeur or erreur < tolerance * (b_ - a_):
            return integral_total

        milieu = (a_ + b_) / 2
        return (
            _simpson_recursive(a_, milieu, fa, fm, fm_gauche, integral_gauche, profondeur + 1)
            + _simpson_recursive(milieu, b_, fm, fb, fm_droite, integral_droite, profondeur + 1)
        )

    fa, fb = f(a), f(b)
    milieu = (a + b) / 2
    fm = f(milieu)
    compteur[0] = 3
    f_ab = (b - a) / 6.0 * (fa + 4 * fm + fb)

    valeur = _simpson_recursive(a, b, fa, fb, fm, f_ab, 0)

    return {
        "valeur": valeur,
        "evaluations": compteur[0],
        "profondeur_max": max_profondeur,
    }


# ─────────────────────────────────────────────────────────────────────────────
# Fonctions spécialisées pour AgriPredict
# ─────────────────────────────────────────────────────────────────────────────

def accumulation_thermique(
    temperatures_min: list[float],
    temperatures_max: list[float],
    t_base: float = 10.0,
    t_max_seuil: float = 40.0,
    pas_jours: float = 1.0,
) -> dict:
    """
    Calcule le temps thermique cumulé (degrés-jours de croissance) par Simpson.

    Modèle de température journalière sinusoïdale :
        T(t) ≈ T_moy + (T_amp/2)·sin(2π·t/24 − π/2)
    Accumulation : GDD_j = max(0, ∫_0^24 max(0, min(T(t), T_max) - T_base) dt/24)

    En pratique pour des données journalières min/max :
        GDD_j = max(0, (T_min + T_max)/2 - T_base)

    Cette fonction utilise Simpson pour intégrer une version améliorée.

    Args:
        temperatures_min : Liste des températures minimales journalières (°C).
        temperatures_max : Liste des températures maximales journalières (°C).
        t_base           : Température de base pour la croissance (°C).
        t_max_seuil      : Température maximale au-delà de laquelle la croissance s'arrête.
        pas_jours        : Pas de temps entre mesures (jours, défaut 1).

    Returns:
        dict avec 'gdd_journalier', 'gdd_cumule', 'total_gdd'.
    """
    n = len(temperatures_min)
    if len(temperatures_max) != n:
        raise ValueError("temperatures_min et temperatures_max doivent avoir la même longueur.")

    gdd_journalier = []
    for i in range(n):
        t_min = min(temperatures_min[i], t_max_seuil)
        t_max = min(temperatures_max[i], t_max_seuil)
        t_min = max(t_min, t_base)

        # Méthode sinusoïdale améliorée (Baskerville-Emin)
        t_moy = (t_min + t_max) / 2.0
        t_amp = (t_max - t_min) / 2.0

        if t_moy <= t_base:
            gdd = 0.0
        elif t_min >= t_base:
            gdd = t_moy - t_base
        else:
            # Portion de journée au-dessus de t_base
            theta = math.acos((t_base - t_moy) / (t_amp + 1e-10))
            gdd = ((t_moy - t_base) * theta + t_amp * math.sin(theta)) / math.pi

        gdd_journalier.append(max(0.0, gdd) * pas_jours)

    gdd_cumule = []
    cumul = 0.0
    for gdd in gdd_journalier:
        cumul += gdd
        gdd_cumule.append(cumul)

    return {
        "gdd_journalier": gdd_journalier,
        "gdd_cumule": gdd_cumule,
        "total_gdd": cumul,
    }


def integrer_serie_temporelle(
    valeurs: list[float],
    pas_temps: float = 1.0,
) -> float:
    """
    Intègre une série temporelle uniforme par la règle de Simpson composite.

    Args:
        valeurs   : Valeurs de la fonction aux instants 0, dt, 2dt, ...
        pas_temps : Intervalle de temps entre deux mesures.

    Returns:
        Valeur de l'intégrale approchée.
    """
    n = len(valeurs) - 1
    if n < 1:
        raise ValueError("Au moins 2 valeurs nécessaires.")
    xs = [i * pas_temps for i in range(n + 1)]
    return simpson_discret(xs, valeurs)
