"""
Splines quadratiques de classe C¹ — interpolation polynomiale par morceaux.

Sur chaque intervalle [x_i, x_{i+1}], le spline est un polynôme de degré 2 :
    S_i(x) = a_i + b_i·(x − x_i) + c_i·(x − x_i)²

Conditions imposées :
    1. Interpolation        : S_i(x_i) = y_i  et  S_i(x_{i+1}) = y_{i+1}
    2. Continuité C¹        : S_i'(x_{i+1}) = S_{i+1}'(x_{i+1})
    3. Condition aux limites: S_0'(x_0) = 0  (dérivée nulle au début — «clamped natural»)

La condition C¹ donne une récurrence directe sur les dérivées nodales
m_{i+1} = 2·(y_{i+1}-y_i)/h_i − m_i : aucun système linéaire n'est assemblé,
les coefficients se calculent de proche en proche en O(n) (voir
_calculer_coefficients ci-dessous).

Applications en AgriPredict :
    - Reconstruction des courbes de croissance des cultures
    - Interpolation des mesures de température/pluviométrie
    - Lissage des profils de teneur en eau du sol

Référence : Kincaid & Cheney, Numerical Analysis, 3rd ed., chap. 6
"""

import math


class SplineQuadratique:
    """
    Spline quadratique C¹ calculé à partir de points de données.

    Usage :
        spl = SplineQuadratique(xs, ys)
        valeur = spl(t)          # évaluation en un point
        valeurs = spl.evaluer_multiple([t1, t2, ...])
        derivee = spl.derivee(t)
    """

    def __init__(self, xs: list[float], ys: list[float], derivee_gauche: float = 0.0):
        """
        Construit le spline quadratique C¹.

        Args:
            xs            : Nœuds d'interpolation (strictement croissants).
            ys            : Valeurs aux nœuds.
            derivee_gauche: Valeur de S'(x_0) (0 = condition naturelle).

        Raises:
            ValueError : si xs n'est pas strictement croissant ou len(xs) < 2.
        """
        if len(xs) < 2:
            raise ValueError("Au moins 2 points sont nécessaires pour un spline.")
        if len(xs) != len(ys):
            raise ValueError(f"xs et ys doivent avoir la même longueur : {len(xs)} ≠ {len(ys)}")
        if any(xs[i] >= xs[i + 1] for i in range(len(xs) - 1)):
            raise ValueError("xs doit être strictement croissant.")

        self.xs = list(xs)
        self.ys = list(ys)
        self.n = len(xs)
        self.m = self.n - 1  # nombre d'intervalles

        # Calcul des coefficients
        self._a, self._b, self._c = self._calculer_coefficients(derivee_gauche)

    # ── Calcul des coefficients ───────────────────────────────────────────────

    def _calculer_coefficients(
        self, derivee_gauche: float
    ) -> tuple[list[float], list[float], list[float]]:
        """
        Résout le système linéaire pour les coefficients du spline.

        On pose m_i = S_i'(x_i) (dérivée au nœud gauche de chaque intervalle).
        La condition C¹ donne m_{i+1} = 2*(y_{i+1}-y_i)/h_i - m_i.
        Donc les m_i se calculent de proche en proche sans système global !

        h_i = x_{i+1} - x_i
        a_i = y_i
        b_i = m_i
        c_i = (y_{i+1} - y_i - m_i * h_i) / h_i²
        """
        m_vals = [0.0] * self.n
        m_vals[0] = derivee_gauche

        h = [self.xs[i + 1] - self.xs[i] for i in range(self.m)]

        # Propagation de la dérivée de gauche à droite
        for i in range(self.m):
            # Condition C¹ : m_{i+1} = 2*(y_{i+1}-y_i)/h_i - m_i
            pente = (self.ys[i + 1] - self.ys[i]) / h[i]
            m_vals[i + 1] = 2.0 * pente - m_vals[i]

        a = list(self.ys[: self.m])  # coefficient constant sur chaque morceau
        b = list(m_vals[: self.m])  # coefficient linéaire

        c = []
        for i in range(self.m):
            # c_i déduit de la condition d'interpolation au nœud droit
            c_i = (self.ys[i + 1] - self.ys[i] - m_vals[i] * h[i]) / (h[i] ** 2)
            c.append(c_i)

        return a, b, c

    # ── Recherche du bon intervalle ──────────────────────────────────────────

    def _trouver_intervalle(self, x: float) -> int:
        """
        Retourne l'indice i tel que x ∈ [x_i, x_{i+1}].
        Utilise une recherche dichotomique O(log n).
        """
        if x <= self.xs[0]:
            return 0
        if x >= self.xs[-1]:
            return self.m - 1

        gauche, droite = 0, self.m - 1
        while gauche < droite:
            milieu = (gauche + droite) // 2
            if x < self.xs[milieu + 1]:
                droite = milieu
            else:
                gauche = milieu + 1
        return gauche

    # ── Évaluation ──────────────────────────────────────────────────────────

    def __call__(self, x: float) -> float:
        """Évalue le spline en x (hors domaine : extrapolation avec le polynôme bord)."""
        i = self._trouver_intervalle(x)
        dx = x - self.xs[i]
        return self._a[i] + self._b[i] * dx + self._c[i] * dx ** 2

    def evaluer_multiple(self, xs_eval: list[float]) -> list[float]:
        """Évalue le spline en plusieurs points."""
        return [self(x) for x in xs_eval]

    def derivee(self, x: float) -> float:
        """Calcule S'(x) (dérivée première)."""
        i = self._trouver_intervalle(x)
        dx = x - self.xs[i]
        return self._b[i] + 2.0 * self._c[i] * dx

    def derivee_seconde(self, x: float) -> float:
        """Calcule S''(x) (dérivée seconde, constante par morceau pour un spline quadratique)."""
        i = self._trouver_intervalle(x)
        return 2.0 * self._c[i]

    # ── Utilitaires ──────────────────────────────────────────────────────────

    def coefficients(self) -> list[dict]:
        """
        Retourne les coefficients de chaque morceau polynomial sous forme de liste.

        Returns:
            Liste de dict avec clés 'intervalle', 'a', 'b', 'c'.
        """
        morceaux = []
        for i in range(self.m):
            morceaux.append({
                "intervalle": (self.xs[i], self.xs[i + 1]),
                "a": self._a[i],
                "b": self._b[i],
                "c": self._c[i],
                "expression": f"S_{i}(x) = {self._a[i]:.4f} + {self._b[i]:.4f}·(x-{self.xs[i]:.3f}) + {self._c[i]:.4f}·(x-{self.xs[i]:.3f})²",
            })
        return morceaux

    def erreur_interpolation(self) -> float:
        """
        Vérifie l'interpolation : retourne l'erreur max aux nœuds.
        Doit être < 1e-12 pour une implémentation correcte.
        """
        return max(abs(self(self.xs[i]) - self.ys[i]) for i in range(self.n))

    def verifier_continuite_c1(self, tolerance: float = 1e-10) -> bool:
        """
        Vérifie la continuité C¹ aux nœuds intérieurs.
        Retourne True si |S_{i-1}'(x_i) - S_i'(x_i)| < tolerance pour tout nœud intérieur.
        """
        for i in range(1, self.m):
            x_i = self.xs[i]
            # Dérivée depuis la gauche
            dx_gauche = x_i - self.xs[i - 1]
            deriv_gauche = self._b[i - 1] + 2.0 * self._c[i - 1] * dx_gauche
            # Dérivée depuis la droite
            deriv_droite = self._b[i]  # dx = 0 au nœud gauche de [x_i, x_{i+1}]
            if abs(deriv_gauche - deriv_droite) > tolerance:
                return False
        return True

    def __repr__(self) -> str:
        return (
            f"SplineQuadratique(n_noeuds={self.n}, "
            f"domaine=[{self.xs[0]:.3f}, {self.xs[-1]:.3f}])"
        )


# ─────────────────────────────────────────────────────────────────────────────
# Fonctions utilitaires pour la modélisation agricole
# ─────────────────────────────────────────────────────────────────────────────

def interpoler_croissance(
    jours_mesures: list[float],
    biomasse_mesures: list[float],
    jours_evaluation: list[float],
    derivee_initiale: float = 0.0,
) -> tuple[list[float], SplineQuadratique]:
    """
    Reconstruit la courbe de croissance d'une culture par spline quadratique C¹.

    Args:
        jours_mesures    : Jours depuis la plantation aux mesures.
        biomasse_mesures : Biomasse mesurée (kg/ha) aux mêmes jours.
        jours_evaluation : Jours auxquels évaluer le spline.
        derivee_initiale : Taux de croissance initial (kg/ha/jour).

    Returns:
        (valeurs_interpolees, spline) — valeurs aux jours d'évaluation + objet spline.
    """
    spl = SplineQuadratique(jours_mesures, biomasse_mesures, derivee_gauche=derivee_initiale)
    valeurs = spl.evaluer_multiple(jours_evaluation)
    return valeurs, spl
