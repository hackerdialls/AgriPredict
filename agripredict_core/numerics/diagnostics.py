"""
Diagnostics numériques — nombre de conditionnement et rayon spectral.

Ce module est un outil de **diagnostic/validation**, pas un solveur de base :
il s'appuie sur numpy (calcul de valeurs propres), ce qui est cohérent avec
la contrainte académique du projet (« pas de numpy/scipy pour les
algorithmes de base ») puisqu'il ne remplace aucun solveur enseigné — il
sert à caractériser a posteriori les systèmes que Jacobi/GS/SOR résolvent.

Applications en AgriPredict :
    - Expliquer pourquoi la convergence de Jacobi/GS/SOR se dégrade
      (ou s'améliore) avec la taille du système de diffusion des nutriments.
    - Vérifier empiriquement les prédictions théoriques de rayon spectral
      utilisées pour justifier ω_optimal (voir iterative_solvers.py).
"""

import numpy as np


def nombre_conditionnement(A: list[list[float]]) -> float:
    """
    Calcule le nombre de conditionnement κ(A) = ‖A‖·‖A⁻¹‖ (norme 2, via les
    valeurs singulières). Un κ(A) élevé indique un système mal conditionné
    (sensible aux erreurs d'arrondi et lent à converger pour les méthodes
    itératives).

    Args:
        A : Matrice carrée n×n (liste de listes).

    Returns:
        κ(A) — nombre de conditionnement (norme 2).
    """
    return float(np.linalg.cond(np.array(A, dtype=float)))


def rayon_spectral(M: list[list[float]]) -> float:
    """
    Calcule le rayon spectral ρ(M) = max(|λ_i|), λ_i valeurs propres de M.

    Pour une méthode itérative x^(k+1) = M·x^(k) + c, ρ(M) < 1 est la
    condition nécessaire et suffisante de convergence ; plus ρ(M) est petit,
    plus la convergence est rapide (facteur de réduction de l'erreur par
    itération asymptotiquement égal à ρ(M)).

    Args:
        M : Matrice d'itération n×n.

    Returns:
        ρ(M) — rayon spectral.
    """
    valeurs_propres = np.linalg.eigvals(np.array(M, dtype=float))
    return float(np.max(np.abs(valeurs_propres)))


def matrice_iteration_jacobi(A: list[list[float]]) -> list[list[float]]:
    """
    Construit la matrice d'itération de Jacobi M_J = D⁻¹·(L+U) = I − D⁻¹·A,
    utile pour calculer ρ(M_J) et la comparer à la formule analytique
    ρ_J = cos(π/(n+1)) valable pour les matrices tridiagonales symétriques
    (voir notebooks/02_etude_convergence_jacobi_gs_sor.ipynb).

    Args:
        A : Matrice carrée n×n à diagonale non nulle.

    Returns:
        M_J sous forme de liste de listes.
    """
    n = len(A)
    A_np = np.array(A, dtype=float)
    D_inv = np.diag(1.0 / np.diag(A_np))
    M_J = np.eye(n) - D_inv @ A_np
    return M_J.tolist()
