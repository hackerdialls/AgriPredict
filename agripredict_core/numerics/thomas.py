"""
Algorithme de Thomas — Solveur O(n) pour systèmes tridiagonaux.

Un système tridiagonal s'écrit :
    a_i·x_{i-1} + b_i·x_i + c_i·x_{i+1} = d_i

L'algorithme de Thomas est une forme compacte de l'élimination gaussienne
exploitant la structure bande : complexité O(n) au lieu de O(n³).

Applications en AgriPredict :
    - Diffusion de nutriments (schéma implicite CN → système tridiagonal)
    - Calcul des splines quadratiques
    - Équation de chaleur du sol

Référence : Thomas (1949) — méthode de balayage (sweep method)
"""


def thomas(
    sous_diag: list[float],
    diag: list[float],
    sur_diag: list[float],
    second_membre: list[float],
) -> list[float]:
    """
    Résout le système tridiagonal Ax = d en O(n).

    Notation :
        sous_diag[i]     = a_i  (i = 1 … n-1, a_0 non utilisé)
        diag[i]          = b_i  (i = 0 … n-1)
        sur_diag[i]      = c_i  (i = 0 … n-2, c_{n-1} non utilisé)
        second_membre[i] = d_i  (i = 0 … n-1)

    Args:
        sous_diag    : Liste de longueur n (premier élément ignoré).
        diag         : Liste de longueur n — diagonale principale.
        sur_diag     : Liste de longueur n (dernier élément ignoré).
        second_membre: Liste de longueur n — vecteur b.

    Returns:
        x : liste de longueur n — solution du système.

    Raises:
        ZeroDivisionError : si un pivot est nul (système singulier).
        ValueError        : si les vecteurs n'ont pas la même longueur.
    """
    n = len(diag)
    if not (len(sous_diag) == len(sur_diag) == len(second_membre) == n):
        raise ValueError(
            f"Toutes les listes doivent avoir la même longueur n={n}. "
            f"Reçu : sous_diag={len(sous_diag)}, sur_diag={len(sur_diag)}, "
            f"second_membre={len(second_membre)}"
        )

    # ── Phase 1 : Elimination vers l'avant (forward sweep) ──────────────────
    # On travaille sur des copies pour ne pas modifier les entrées
    c_prime = [0.0] * n
    d_prime = [0.0] * n

    if abs(diag[0]) < 1e-300:
        raise ZeroDivisionError("Pivot nul à l'indice 0. Le système est singulier.")

    c_prime[0] = sur_diag[0] / diag[0]
    d_prime[0] = second_membre[0] / diag[0]

    for i in range(1, n):
        denominateur = diag[i] - sous_diag[i] * c_prime[i - 1]
        if abs(denominateur) < 1e-300:
            raise ZeroDivisionError(
                f"Pivot nul à l'indice {i}. "
                "Vérifiez que la matrice est à diagonale dominante."
            )
        if i < n - 1:
            c_prime[i] = sur_diag[i] / denominateur
        d_prime[i] = (second_membre[i] - sous_diag[i] * d_prime[i - 1]) / denominateur

    # ── Phase 2 : Substitution arrière (back substitution) ──────────────────
    x = [0.0] * n
    x[n - 1] = d_prime[n - 1]

    for i in range(n - 2, -1, -1):
        x[i] = d_prime[i] - c_prime[i] * x[i + 1]

    return x


def thomas_depuis_matrice(
    A: list[list[float]],
    b: list[float],
) -> list[float]:
    """
    Interface pratique : extrait les diagonales d'une matrice tridiagonale
    puis appelle thomas().

    Args:
        A : Matrice n×n supposée tridiagonale.
        b : Second membre de longueur n.

    Returns:
        x : solution du système Ax = b.
    """
    n = len(b)
    sous_diag = [0.0] + [A[i][i - 1] for i in range(1, n)]
    diag = [A[i][i] for i in range(n)]
    sur_diag = [A[i][i + 1] for i in range(n - 1)] + [0.0]
    return thomas(sous_diag, diag, sur_diag, b)


def verifier_tridiagonale(A: list[list[float]], tolerance: float = 1e-12) -> bool:
    """
    Vérifie qu'une matrice est bien tridiagonale (tous les éléments
    hors des trois diagonales centrales sont nuls à `tolerance` près).
    """
    n = len(A)
    for i in range(n):
        for j in range(n):
            if abs(i - j) > 1 and abs(A[i][j]) > tolerance:
                return False
    return True
