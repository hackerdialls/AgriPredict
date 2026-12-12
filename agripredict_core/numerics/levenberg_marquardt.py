"""
Algorithme de Levenberg-Marquardt — Moindres carrés non linéaires.

Minimise F(p) = ½‖r(p)‖² où r_i(p) = y_i − f(x_i; p) sont les résidus.

Mise à jour à chaque itération :
    (J^T·J + λ·diag(J^T·J))·Δp = J^T·r
    avec λ grand → gradient descendant (robuste mais lent)
         λ petit → Gauss-Newton (rapide près de la solution)

Applications en AgriPredict :
    - Calibration des modèles de croissance logistique/Gompertz
    - Ajustement des modèles de diffusion de nutriments
    - Estimation des paramètres phénologiques à partir de données terrain

Implémentation : pure Python avec différences finies pour le Jacobien.
Référence : Moré (1978), Levenberg-Marquardt Algorithm — implementation and theory.
"""

import math


# ─────────────────────────────────────────────────────────────────────────────
# Utilitaires internes
# ─────────────────────────────────────────────────────────────────────────────

def _norme2(v: list[float]) -> float:
    return math.sqrt(sum(x ** 2 for x in v))


def _produit_mat_vec(M: list[list[float]], v: list[float]) -> list[float]:
    return [sum(M[i][j] * v[j] for j in range(len(v))) for i in range(len(M))]


def _transposee(M: list[list[float]]) -> list[list[float]]:
    if not M:
        return []
    n_lignes, n_cols = len(M), len(M[0])
    return [[M[i][j] for i in range(n_lignes)] for j in range(n_cols)]


def _produit_mat_mat(A: list[list[float]], B: list[list[float]]) -> list[list[float]]:
    n, m, p = len(A), len(B), len(B[0])
    C = [[0.0] * p for _ in range(n)]
    for i in range(n):
        for k in range(m):
            if A[i][k] == 0.0:
                continue
            for j in range(p):
                C[i][j] += A[i][k] * B[k][j]
    return C


def _resoudre_systeme_sym(A: list[list[float]], b: list[float]) -> list[float]:
    """
    Résout Ax = b par élimination gaussienne avec pivot partiel.
    A est supposée symétrique définie positive (n×n petit).
    """
    n = len(b)
    # Copie pour ne pas modifier les entrées
    M = [list(row) + [b[i]] for i, row in enumerate(A)]

    for col in range(n):
        # Pivot partiel
        idx_max = max(range(col, n), key=lambda r: abs(M[r][col]))
        M[col], M[idx_max] = M[idx_max], M[col]

        pivot = M[col][col]
        if abs(pivot) < 1e-300:
            raise ZeroDivisionError(f"Pivot nul en colonne {col}.")

        for row in range(col + 1, n):
            facteur = M[row][col] / pivot
            for j in range(col, n + 1):
                M[row][j] -= facteur * M[col][j]

    # Substitution arrière
    x = [0.0] * n
    for i in range(n - 1, -1, -1):
        x[i] = M[i][n]
        for j in range(i + 1, n):
            x[i] -= M[i][j] * x[j]
        x[i] /= M[i][i]

    return x


def _inverser_matrice(A: list[list[float]]) -> list[list[float]]:
    """Inverse A (n×n) en résolvant A·x = e_i colonne par colonne."""
    n = len(A)
    inverse = [[0.0] * n for _ in range(n)]
    for col in range(n):
        e = [1.0 if i == col else 0.0 for i in range(n)]
        colonne = _resoudre_systeme_sym(A, e)
        for row in range(n):
            inverse[row][col] = colonne[row]
    return inverse


def _jacobien_differences_finies(
    f_model: "Callable",
    x_data: list[float],
    params: list[float],
    eps: float = 1e-6,
) -> list[list[float]]:
    """
    Calcule le Jacobien J[i][j] = ∂f(x_i; p) / ∂p_j par différences finies centrées.

    Returns:
        Matrice J de dimensions (n_donnees × n_params).
    """
    n_data = len(x_data)
    n_params = len(params)
    J = [[0.0] * n_params for _ in range(n_data)]

    f_centre = [f_model(x, params) for x in x_data]

    for j in range(n_params):
        params_plus = list(params)
        params_plus[j] += eps
        f_plus = [f_model(x, params_plus) for x in x_data]

        params_moins = list(params)
        params_moins[j] -= eps
        f_moins = [f_model(x, params_moins) for x in x_data]

        for i in range(n_data):
            J[i][j] = (f_plus[i] - f_moins[i]) / (2.0 * eps)

    return J


# ─────────────────────────────────────────────────────────────────────────────
# Algorithme principal Levenberg-Marquardt
# ─────────────────────────────────────────────────────────────────────────────

def levenberg_marquardt(
    f_model,
    x_data: list[float],
    y_data: list[float],
    params_init: list[float],
    tolerance: float = 1e-8,
    max_iterations: int = 500,
    lambda_init: float = 1e-3,
    lambda_facteur: float = 10.0,
    bornes_inf: list[float] | None = None,
    bornes_sup: list[float] | None = None,
) -> dict:
    """
    Calibre les paramètres p d'un modèle f(x; p) par Levenberg-Marquardt.

    Minimise F(p) = ½ Σ_i [y_i - f(x_i; p)]²

    Args:
        f_model      : Fonction f(x, params) → float.
        x_data       : Abscisses des données (list[float]).
        y_data       : Ordonnées mesurées (list[float]).
        params_init  : Vecteur initial des paramètres.
        tolerance    : Critère d'arrêt sur ‖gradient‖.
        max_iterations: Iterations max.
        lambda_init  : Paramètre de régularisation initial λ.
        lambda_facteur: Facteur de multiplication/division de λ.
        bornes_inf   : Bornes inférieures sur les paramètres (None = pas de borne).
        bornes_sup   : Bornes supérieures sur les paramètres (None = pas de borne).

    Returns:
        dict avec clés :
            params_opt  (list[float]) — paramètres optimaux
            rmse        (float)       — erreur quadratique moyenne résiduelle
            r2          (float)       — coefficient de détermination R²
            iterations  (int)         — nombre d'itérations
            converge    (bool)        — True si convergence
            historique_rmse (list)    — évolution du RMSE
            y_ajuste    (list[float]) — valeurs ajustées aux x_data
    """
    n_data = len(x_data)
    n_params = len(params_init)

    if len(y_data) != n_data:
        raise ValueError("x_data et y_data doivent avoir la même longueur.")

    # Bornes par défaut
    if bornes_inf is None:
        bornes_inf = [-math.inf] * n_params
    if bornes_sup is None:
        bornes_sup = [math.inf] * n_params

    def projeter_sur_bornes(p: list[float]) -> list[float]:
        return [
            max(bornes_inf[j], min(bornes_sup[j], p[j]))
            for j in range(n_params)
        ]

    def calculer_residus(p: list[float]) -> list[float]:
        return [y_data[i] - f_model(x_data[i], p) for i in range(n_data)]

    def calculer_cout(res: list[float]) -> float:
        return 0.5 * sum(r ** 2 for r in res)

    params = projeter_sur_bornes(list(params_init))
    residus = calculer_residus(params)
    cout = calculer_cout(residus)
    lam = lambda_init
    historique_rmse = [math.sqrt(2 * cout / n_data)]

    converge = False

    for iteration in range(max_iterations):
        J = _jacobien_differences_finies(f_model, x_data, params)
        Jt = _transposee(J)

        # J^T · r (gradient)
        gradient = _produit_mat_vec(Jt, residus)
        norme_grad = _norme2(gradient)

        if norme_grad < tolerance:
            converge = True
            break

        # J^T · J
        JtJ = _produit_mat_mat(Jt, J)

        # Matrice augmentée : J^T·J + λ·diag(J^T·J)
        JtJ_aug = [list(row) for row in JtJ]
        for j in range(n_params):
            JtJ_aug[j][j] += lam * (JtJ[j][j] + 1e-10)

        # Résoudre (J^T·J + λ·D)·Δp = J^T·r
        try:
            delta_p = _resoudre_systeme_sym(JtJ_aug, gradient)
        except ZeroDivisionError:
            lam *= lambda_facteur
            continue

        # Essayer la mise à jour
        params_nouveau = projeter_sur_bornes([params[j] + delta_p[j] for j in range(n_params)])
        residus_nouveau = calculer_residus(params_nouveau)
        cout_nouveau = calculer_cout(residus_nouveau)

        if cout_nouveau < cout:
            # Accepter : diminuer λ (se rapprocher de Gauss-Newton)
            params = params_nouveau
            residus = residus_nouveau
            cout = cout_nouveau
            lam /= lambda_facteur
            historique_rmse.append(math.sqrt(2 * cout / n_data))
        else:
            # Rejeter : augmenter λ (gradient descendant plus prudent)
            lam *= lambda_facteur

    # ── Métriques finales ──────────────────────────────────────────────────
    y_ajuste = [f_model(x, params) for x in x_data]
    y_moy = sum(y_data) / n_data
    ss_res = sum((y_data[i] - y_ajuste[i]) ** 2 for i in range(n_data))
    ss_tot = sum((y_data[i] - y_moy) ** 2 for i in range(n_data))
    r2 = 1.0 - ss_res / (ss_tot + 1e-300)
    rmse = math.sqrt(ss_res / n_data)

    return {
        "params_opt": params,
        "rmse": rmse,
        "r2": r2,
        "iterations": iteration + 1,
        "converge": converge,
        "historique_rmse": historique_rmse,
        "y_ajuste": y_ajuste,
        "lambda_final": lam,
    }


# ─────────────────────────────────────────────────────────────────────────────
# Intervalles de confiance sur les paramètres calibrés
# ─────────────────────────────────────────────────────────────────────────────

def intervalle_confiance_parametres(
    f_model,
    x_data: list[float],
    params_opt: list[float],
    rmse: float,
    niveau: float = 0.95,
) -> dict:
    """
    Estime les intervalles de confiance approximatifs sur des paramètres
    calibrés par levenberg_marquardt(), à partir de la matrice de covariance
    asymptotique :

        Cov(p) ≈ σ² · (JᵀJ)⁻¹      avec σ² = RMSE² · n/(n-p)  (correction ddl)

    J est le Jacobien du modèle (différences finies) évalué au point optimal.
    C'est l'approximation standard en régression non linéaire (Bates & Watts,
    *Nonlinear Regression Analysis*, 1988) — elle suppose un optimum bien
    identifié et un échantillon assez grand ; à interpréter avec prudence
    quand n_data est petit (typiquement quelques points de mesure terrain).

    Args:
        f_model    : Fonction modèle f(x, params) → float (même signature
                     que pour levenberg_marquardt()).
        x_data     : Abscisses utilisées pour la calibration.
        params_opt : Paramètres optimaux (`res["params_opt"]`).
        rmse       : RMSE résiduel (`res["rmse"]`).
        niveau     : Niveau de confiance — 0.90, 0.95 (défaut) ou 0.99.

    Returns:
        dict avec 'ecarts_types', 'bornes_inf', 'bornes_sup' (list[float],
        un par paramètre) et 'niveau_confiance'. En cas de JᵀJ singulière
        (paramètres non identifiables sur ces données), toutes les valeurs
        valent NaN et une clé 'avertissement' est ajoutée.
    """
    n_data = len(x_data)
    n_params = len(params_opt)
    ddl = max(1, n_data - n_params)

    J = _jacobien_differences_finies(f_model, x_data, params_opt)
    Jt = _transposee(J)
    JtJ = _produit_mat_mat(Jt, J)

    try:
        inv_JtJ = _inverser_matrice(JtJ)
    except ZeroDivisionError:
        return {
            "ecarts_types": [float("nan")] * n_params,
            "bornes_inf": [float("nan")] * n_params,
            "bornes_sup": [float("nan")] * n_params,
            "niveau_confiance": niveau,
            "avertissement": "JᵀJ singulière — paramètres non identifiables sur ces données.",
        }

    variance_residuelle = rmse ** 2 * n_data / ddl
    ecarts_types = [
        math.sqrt(max(0.0, variance_residuelle * inv_JtJ[i][i]))
        for i in range(n_params)
    ]

    # Facteur multiplicatif (approximation loi normale) pour le niveau demandé
    z = {0.90: 1.645, 0.95: 1.96, 0.99: 2.576}.get(round(niveau, 2), 1.96)

    demi_largeurs = [z * se for se in ecarts_types]
    return {
        "ecarts_types": ecarts_types,
        "bornes_inf": [params_opt[i] - demi_largeurs[i] for i in range(n_params)],
        "bornes_sup": [params_opt[i] + demi_largeurs[i] for i in range(n_params)],
        "niveau_confiance": niveau,
    }
