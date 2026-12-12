"""
Solveurs directs — Élimination gaussienne et décomposition LU.

Ces méthodes servent de référence pour valider les solveurs itératifs
et résoudre des sous-systèmes denses de petite taille.
"""

import math


def elimination_gaussienne(
    A: list[list[float]],
    b: list[float],
) -> list[float]:
    """
    Résout Ax = b par élimination gaussienne avec pivot partiel.

    Complexité O(n³). Ne pas utiliser pour des systèmes de grande taille.

    Args:
        A : Matrice carrée n×n (modifiée en place sur une copie).
        b : Second membre de longueur n (modifié sur une copie).

    Returns:
        x : Vecteur solution.
    """
    n = len(b)
    M = [list(A[i]) + [b[i]] for i in range(n)]

    for col in range(n):
        # Pivot partiel
        idx_max = max(range(col, n), key=lambda r: abs(M[r][col]))
        if abs(M[idx_max][col]) < 1e-300:
            raise ZeroDivisionError(f"Matrice singulière (pivot nul en colonne {col}).")
        M[col], M[idx_max] = M[idx_max], M[col]

        for row in range(col + 1, n):
            facteur = M[row][col] / M[col][col]
            for j in range(col, n + 1):
                M[row][j] -= facteur * M[col][j]

    x = [0.0] * n
    for i in range(n - 1, -1, -1):
        x[i] = M[i][n]
        for j in range(i + 1, n):
            x[i] -= M[i][j] * x[j]
        x[i] /= M[i][i]
    return x


def decomposition_lu(
    A: list[list[float]],
) -> tuple[list[list[float]], list[list[float]], list[int]]:
    """
    Décompose A = P·L·U par la méthode de Doolittle avec pivot partiel.

    Returns:
        (L, U, permutation) tels que A[permutation] = L·U.
    """
    n = len(A)
    L = [[0.0] * n for _ in range(n)]
    U = [list(row) for row in A]
    perm = list(range(n))

    for col in range(n):
        idx_max = max(range(col, n), key=lambda r: abs(U[r][col]))
        U[col], U[idx_max] = U[idx_max], U[col]
        L[col], L[idx_max] = L[idx_max], L[col]
        perm[col], perm[idx_max] = perm[idx_max], perm[col]

        L[col][col] = 1.0
        for row in range(col + 1, n):
            if abs(U[col][col]) < 1e-300:
                raise ZeroDivisionError(f"Pivot nul en colonne {col}.")
            facteur = U[row][col] / U[col][col]
            L[row][col] = facteur
            for j in range(col, n):
                U[row][j] -= facteur * U[col][j]

    return L, U, perm


def resoudre_lu(
    L: list[list[float]],
    U: list[list[float]],
    perm: list[int],
    b: list[float],
) -> list[float]:
    """Résout A·x = b avec la décomposition LU."""
    n = len(b)
    b_perm = [b[perm[i]] for i in range(n)]

    # Ly = b (substitution avant)
    y = [0.0] * n
    for i in range(n):
        y[i] = b_perm[i] - sum(L[i][j] * y[j] for j in range(i))

    # Ux = y (substitution arrière)
    x = [0.0] * n
    for i in range(n - 1, -1, -1):
        x[i] = (y[i] - sum(U[i][j] * x[j] for j in range(i + 1, n))) / U[i][i]

    return x
