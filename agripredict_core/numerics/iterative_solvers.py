"""
Solveurs itératifs pour systèmes linéaires Ax = b.

Implémentation from scratch (pure Python, sans NumPy) :
  - Jacobi          : utilise uniquement les valeurs de l'itération précédente
  - Gauss-Seidel    : exploite les valeurs mises à jour dès leur calcul (~2x plus rapide)
  - SOR             : Gauss-Seidel + sur-relaxation avec paramètre ω optimal

Référence : Burden & Faires, Numerical Analysis, 10th ed., chap. 7
"""

import time
import math


# ─────────────────────────────────────────────────────────────────────────────
# Utilitaires internes
# ─────────────────────────────────────────────────────────────────────────────

def _norme_infinie(vecteur: list[float]) -> float:
    """Norme infinie (max des valeurs absolues) d'un vecteur."""
    return max(abs(v) for v in vecteur)


def _residu_relatif(x_nouveau: list[float], x_ancien: list[float]) -> float:
    """Résidu relatif ‖x_new − x_old‖∞ / (‖x_new‖∞ + ε) pour critère d'arrêt."""
    norme_diff = _norme_infinie([x_nouveau[i] - x_ancien[i] for i in range(len(x_nouveau))])
    norme_x = _norme_infinie(x_nouveau)
    return norme_diff / (norme_x + 1e-300)


def _verifier_diagonale_dominante(A: list[list[float]]) -> bool:
    """Vérifie si A est à diagonale strictement dominante (condition suffisante de convergence)."""
    n = len(A)
    for i in range(n):
        somme_hors_diag = sum(abs(A[i][j]) for j in range(n) if j != i)
        if abs(A[i][i]) <= somme_hors_diag:
            return False
    return True


def _residu_absolu(A: list[list[float]], b: list[float], x: list[float]) -> float:
    """Calcule ‖Ax − b‖∞ (résidu vrai du système)."""
    n = len(b)
    residu = []
    for i in range(n):
        ax_i = sum(A[i][j] * x[j] for j in range(n))
        residu.append(abs(ax_i - b[i]))
    return max(residu)


# ─────────────────────────────────────────────────────────────────────────────
# Méthode de Jacobi
# ─────────────────────────────────────────────────────────────────────────────

def jacobi(
    A: list[list[float]],
    b: list[float],
    x0: list[float] | None = None,
    tolerance: float = 1e-10,
    max_iterations: int = 2000,
) -> dict:
    """
    Résout Ax = b par la méthode de Jacobi.

    Formule d'itération :
        x_i^(k+1) = (b_i − Σ_{j≠i} a_ij · x_j^(k)) / a_ii

    Args:
        A             : Matrice carrée n×n (liste de listes).
        b             : Second membre (liste de n flottants).
        x0            : Vecteur initial (zéros par défaut).
        tolerance     : Critère d'arrêt sur le résidu relatif.
        max_iterations: Nombre maximum d'itérations.

    Returns:
        dict avec clés :
            solution    (list[float])  — vecteur solution x
            residus     (list[float])  — historique des résidus relatifs
            iterations  (int)          — nombre d'itérations effectuées
            converge    (bool)         — True si convergence atteinte
            temps_s     (float)        — temps de calcul en secondes
            methode     (str)          — nom de la méthode
    """
    n = len(b)
    if x0 is None:
        x = [0.0] * n
    else:
        x = list(x0)

    residus: list[float] = []
    debut = time.perf_counter()

    for k in range(max_iterations):
        x_nouveau = [0.0] * n

        for i in range(n):
            if abs(A[i][i]) < 1e-300:
                raise ZeroDivisionError(f"Pivot nul à la diagonale en i={i}. Vérifiez la matrice.")
            sigma = sum(A[i][j] * x[j] for j in range(n) if j != i)
            x_nouveau[i] = (b[i] - sigma) / A[i][i]

        residu = _residu_relatif(x_nouveau, x)
        residus.append(residu)
        x = x_nouveau

        if residu < tolerance:
            return {
                "solution": x,
                "residus": residus,
                "iterations": k + 1,
                "converge": True,
                "temps_s": time.perf_counter() - debut,
                "methode": "Jacobi",
            }

    return {
        "solution": x,
        "residus": residus,
        "iterations": max_iterations,
        "converge": False,
        "temps_s": time.perf_counter() - debut,
        "methode": "Jacobi",
    }


# ─────────────────────────────────────────────────────────────────────────────
# Méthode de Gauss-Seidel
# ─────────────────────────────────────────────────────────────────────────────

def gauss_seidel(
    A: list[list[float]],
    b: list[float],
    x0: list[float] | None = None,
    tolerance: float = 1e-10,
    max_iterations: int = 2000,
) -> dict:
    """
    Résout Ax = b par la méthode de Gauss-Seidel.

    Différence avec Jacobi : les composantes x_j^(k+1) déjà calculées
    dans l'itération courante sont immédiatement réutilisées.

    Formule :
        x_i^(k+1) = (b_i − Σ_{j<i} a_ij·x_j^(k+1) − Σ_{j>i} a_ij·x_j^(k)) / a_ii

    Convergence typiquement ~2× plus rapide que Jacobi.

    Returns:
        dict identique à jacobi() avec methode="Gauss-Seidel".
    """
    n = len(b)
    x = [0.0] * n if x0 is None else list(x0)
    residus: list[float] = []
    debut = time.perf_counter()

    for k in range(max_iterations):
        x_ancien = list(x)

        for i in range(n):
            if abs(A[i][i]) < 1e-300:
                raise ZeroDivisionError(f"Pivot nul à la diagonale en i={i}.")
            # Utilise x_j^(k+1) pour j < i (déjà mis à jour)
            # Utilise x_j^(k)   pour j > i (pas encore mis à jour)
            sigma = sum(A[i][j] * x[j] for j in range(n) if j != i)
            x[i] = (b[i] - sigma) / A[i][i]

        residu = _residu_relatif(x, x_ancien)
        residus.append(residu)

        if residu < tolerance:
            return {
                "solution": x,
                "residus": residus,
                "iterations": k + 1,
                "converge": True,
                "temps_s": time.perf_counter() - debut,
                "methode": "Gauss-Seidel",
            }

    return {
        "solution": x,
        "residus": residus,
        "iterations": max_iterations,
        "converge": False,
        "temps_s": time.perf_counter() - debut,
        "methode": "Gauss-Seidel",
    }


# ─────────────────────────────────────────────────────────────────────────────
# Méthode SOR (Successive Over-Relaxation)
# ─────────────────────────────────────────────────────────────────────────────

def sor(
    A: list[list[float]],
    b: list[float],
    omega: float = 1.5,
    x0: list[float] | None = None,
    tolerance: float = 1e-10,
    max_iterations: int = 2000,
) -> dict:
    """
    Résout Ax = b par la méthode SOR (sur-relaxation successive).

    Formule :
        x_i^(k+1) = (1-ω)·x_i^(k) + ω·(b_i − Σ_{j<i} a_ij·x_j^(k+1) − Σ_{j>i} a_ij·x_j^(k)) / a_ii

    Paramètre ω :
        ω = 1.0  →  équivalent à Gauss-Seidel
        1 < ω < 2 →  sur-relaxation (accélération si ω bien choisi)
        ω_opt ≈ 2 / (1 + √(1 - ρ(B_J)²))  pour matrices tridiagonales

    Args:
        omega : Facteur de relaxation ∈ ]0, 2[. Valeur recommandée : 1.0–1.9.

    Returns:
        dict identique à jacobi() avec methode="SOR(ω=...)" et omega en extra.
    """
    if not (0.0 < omega < 2.0):
        raise ValueError(f"ω doit être dans ]0, 2[ pour garantir la convergence. Reçu : ω={omega}")

    n = len(b)
    x = [0.0] * n if x0 is None else list(x0)
    residus: list[float] = []
    debut = time.perf_counter()

    for k in range(max_iterations):
        x_ancien = list(x)

        for i in range(n):
            if abs(A[i][i]) < 1e-300:
                raise ZeroDivisionError(f"Pivot nul en i={i}.")
            sigma = sum(A[i][j] * x[j] for j in range(n) if j != i)
            x_gs = (b[i] - sigma) / A[i][i]
            # Sur-relaxation : combinaison convexe pondérée par ω
            x[i] = (1.0 - omega) * x[i] + omega * x_gs

        residu = _residu_relatif(x, x_ancien)
        residus.append(residu)

        if residu < tolerance:
            return {
                "solution": x,
                "residus": residus,
                "iterations": k + 1,
                "converge": True,
                "temps_s": time.perf_counter() - debut,
                "methode": f"SOR(ω={omega:.3f})",
                "omega": omega,
            }

    return {
        "solution": x,
        "residus": residus,
        "iterations": max_iterations,
        "converge": False,
        "temps_s": time.perf_counter() - debut,
        "methode": f"SOR(ω={omega:.3f})",
        "omega": omega,
    }


# ─────────────────────────────────────────────────────────────────────────────
# Calcul du ω optimal (formule analytique pour matrices tridiagonales)
# ─────────────────────────────────────────────────────────────────────────────

def omega_optimal_tridiagonal(n: int) -> float:
    """
    Calcule ω_opt pour une matrice tridiagonale n×n standard.

    Formule (Young 1971) :
        ρ_J = cos(π / (n+1))
        ω_opt = 2 / (1 + √(1 - ρ_J²))

    Args:
        n : taille du système (nombre de nœuds intérieurs).

    Returns:
        Valeur de ω_opt ∈ (1, 2).
    """
    rho_j = math.cos(math.pi / (n + 1))
    return 2.0 / (1.0 + math.sqrt(1.0 - rho_j ** 2))


# ─────────────────────────────────────────────────────────────────────────────
# Fonction de comparaison des trois méthodes
# ─────────────────────────────────────────────────────────────────────────────

def comparer_solveurs(
    A: list[list[float]],
    b: list[float],
    omega: float | None = None,
    tolerance: float = 1e-10,
    max_iterations: int = 2000,
) -> dict:
    """
    Lance les trois solveurs sur le même système et retourne une comparaison complète.

    Args:
        A         : Matrice du système.
        b         : Second membre.
        omega     : Paramètre ω pour SOR (calculé automatiquement si None).
        tolerance : Critère de convergence commun.

    Returns:
        dict avec clés 'Jacobi', 'Gauss-Seidel', 'SOR' et 'meta' (infos système).
    """
    n = len(b)
    if omega is None:
        omega = omega_optimal_tridiagonal(n)

    diagonale_dominante = _verifier_diagonale_dominante(A)

    res_jacobi = jacobi(A, b, tolerance=tolerance, max_iterations=max_iterations)
    res_gs = gauss_seidel(A, b, tolerance=tolerance, max_iterations=max_iterations)
    res_sor = sor(A, b, omega=omega, tolerance=tolerance, max_iterations=max_iterations)

    # Calcul des résidus vrais (‖Ax−b‖∞) pour validation
    for res in [res_jacobi, res_gs, res_sor]:
        res["residu_vrai"] = _residu_absolu(A, b, res["solution"])

    return {
        "Jacobi": res_jacobi,
        "Gauss-Seidel": res_gs,
        "SOR": res_sor,
        "meta": {
            "taille_n": n,
            "omega_utilise": omega,
            "diagonale_dominante": diagonale_dominante,
            "tolerance": tolerance,
        },
    }


# ─────────────────────────────────────────────────────────────────────────────
# Matrices de test prédéfinies (utiles pour les démos Streamlit)
# ─────────────────────────────────────────────────────────────────────────────

def matrice_poisson_1d(n: int, h: float = 1.0) -> tuple[list[list[float]], list[float]]:
    """
    Construit la matrice du laplacien discret 1D (équation de Poisson).

    Correspond à la discrétisation de -u'' = f sur [0,1] avec u(0)=u(1)=0.
    Matrice tridiagonale à diagonale dominante : idéale pour comparer les solveurs.

    Args:
        n : nombre de nœuds intérieurs.
        h : pas de discrétisation (par défaut 1.0, normalise à l'unité).

    Returns:
        (A, b) avec b_i = h² (source uniforme f=1).
    """
    A = [[0.0] * n for _ in range(n)]
    b = [h * h] * n  # second membre f=1 discrétisé

    for i in range(n):
        A[i][i] = 2.0
        if i > 0:
            A[i][i - 1] = -1.0
        if i < n - 1:
            A[i][i + 1] = -1.0

    return A, b


def matrice_diffusion_sol(
    n: int,
    D: float = 0.5,
    dt: float = 0.1,
    dx: float = 0.1,
) -> tuple[list[list[float]], list[float]]:
    """
    Matrice implicite pour la diffusion de nutriments (schéma Crank-Nicolson).

    Équation : ∂u/∂t = D·∂²u/∂x²
    Discrétisée : (I + r·L)·u^(n+1) = (I − r·L)·u^n
    avec r = D·dt / (2·dx²) et L la matrice laplacien.

    Args:
        n  : nombre de nœuds intérieurs.
        D  : coefficient de diffusion (m²/jour).
        dt : pas de temps (jours).
        dx : pas d'espace (mètres).

    Returns:
        (A, template_b) — b doit être calculé à chaque pas de temps.
    """
    r = D * dt / (2.0 * dx ** 2)
    A = [[0.0] * n for _ in range(n)]

    for i in range(n):
        A[i][i] = 1.0 + 2.0 * r
        if i > 0:
            A[i][i - 1] = -r
        if i < n - 1:
            A[i][i + 1] = -r

    b = [0.0] * n  # sera rempli à chaque pas de temps
    return A, b


def matrice_diffusion_stationnaire(
    n: int,
    D: float = 0.5,
    lambda_: float = 0.1,
    source: float = 1.0,
) -> tuple[list[list[float]], list[float]]:
    """
    Construit le système stationnaire de diffusion-absorption de nutriments.

    Bilan à l'équilibre dans chaque zone de la parcelle :
        D·(C_{i-1} - 2·C_i + C_{i+1}) - λ·C_i + S = 0

    Sous forme Ax = b :
        -D·C_{i-1} + (2D+λ)·C_i - D·C_{i+1} = S

    Matrice tridiagonale à diagonale strictement dominante (λ > 0 garantit
    2D+λ > D+D), utilisée comme système de démonstration pour comparer
    Jacobi/Gauss-Seidel/SOR sur un problème de diffusion stationnaire.

    Args:
        n       : nombre de zones (nœuds intérieurs) de la parcelle.
        D       : coefficient de diffusion (m²/j).
        lambda_ : taux d'absorption racinaire (1/j), doit être > 0.
        source  : terme source S, uniforme sur les zones.

    Returns:
        (A, b)
    """
    if lambda_ <= 0:
        raise ValueError(f"lambda_ doit être strictement positif pour garantir la diagonale dominante. Reçu : {lambda_}")

    A = [[0.0] * n for _ in range(n)]
    b = [source] * n

    for i in range(n):
        A[i][i] = 2.0 * D + lambda_
        if i > 0:
            A[i][i - 1] = -D
        if i < n - 1:
            A[i][i + 1] = -D

    return A, b
