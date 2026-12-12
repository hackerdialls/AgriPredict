# AgriPredict eFarms — Spécification d'implémentation pour Claude Code

> **Objectif de ce document** : servir de spécification complète et auto-suffisante pour implémenter le projet **AgriPredict eFarms** (extension du projet eFarms existant) avec **Streamlit** pour la démonstration scientifique et **Django** pour l'intégration utilisateur. Ce document doit être lu intégralement par Claude Code avant tout codage.

---

## 0. Contexte du projet

**Pour qui** : étudiant en M2 Génie Informatique à l'Université Nangui Abrogoua (Abidjan, Côte d'Ivoire), projet du module d'analyse numérique. Cible utilisateur final : **petits producteurs ivoiriens** utilisateurs d'eFarms.

**Pourquoi** : les rendements moyens des petits producteurs en Côte d'Ivoire restent 50-70 % en deçà des potentiels agronomiques, faute d'outils techniques adaptés. AgriPredict eFarms ajoute une couche d'intelligence numérique au projet eFarms existant pour prédire les rendements et optimiser les rotations de culture.

**Quoi** : un module qui s'intègre à eFarms (Django + MySQL + MERISE) et qui :
1. Modélise la **diffusion des nutriments** dans le sol (Jacobi/Gauss-Seidel/SOR).
2. Reconstruit les **courbes de croissance** des cultures (splines quadratiques).
3. Calibre les **modèles de croissance** (Levenberg-Marquardt).
4. Calcule le **cumul thermique** en degrés-jours (Simpson).
5. Optimise la **rotation des cultures** (programmation dynamique).
6. Expose une interface **Streamlit** dédiée à la démonstration scientifique pour la soutenance.

**Cultures cibles** : cacao, café, manioc, igname, maïs, riz.

**Périmètre académique** : démonstration explicite des **méthodes vues en classe** (systèmes linéaires, Jacobi, Gauss-Seidel, relaxation, splines quadratiques) au cœur du projet, avec extensions justifiées.

---

## 1. Stratégie technique

### 1.1 Le projet en deux interfaces

```
┌─────────────────────────────────┐    ┌─────────────────────────────────┐
│   eFarms Django (existant)      │    │   AgriPredict Streamlit (nouveau)│
│                                 │    │                                 │
│   - Gestion parcelles           │    │   - Démo scientifique           │
│   - Gestion cultures            │    │   - Visualisations math         │
│   - Gestion récoltes            │    │   - Comparaisons Jacobi/GS/SOR  │
│                                 │    │   - Courbes de convergence      │
│   + module agripredict (vues)   │    │   - Étude omega optimal         │
│   = prédictions intégrées       │    │                                 │
└─────────────────────────────────┘    └─────────────────────────────────┘
              │                                      │
              └──────────────┬───────────────────────┘
                             │
                  ┌──────────▼──────────┐
                  │  agripredict_core   │
                  │  (bibliothèque      │
                  │   Python pure)      │
                  │                     │
                  │  - méthodes numé.   │
                  │  - tests unitaires  │
                  └─────────────────────┘
```

**Règle d'or** : `agripredict_core` ne doit jamais importer Django ni Streamlit. C'est une bibliothèque scientifique pure, testable, réutilisable partout.

### 1.2 Stratégie d'implémentation

**Démarrer par Streamlit + agripredict_core** (semaines 1 à 9) → on construit et on valide les méthodes numériques.

**Intégrer à Django eFarms ensuite** (semaines 10 à 11) → on greffe le module sur l'app existante.

Cette stratégie sécurise le cœur académique (analyse numérique) avant de toucher à la partie production.

---

## 2. Stack technique

### 2.1 Dépendances bibliothèque numérique (`agripredict_core`)

```txt
# requirements_core.txt
numpy>=1.26
scipy>=1.12
pandas>=2.2
requests>=2.31
pydantic>=2.6
python-dotenv>=1.0
```

### 2.2 Dépendances interface Streamlit

```txt
# requirements_streamlit.txt
-r requirements_core.txt
streamlit>=1.36
plotly>=5.20
matplotlib>=3.8
folium>=0.16
streamlit-folium>=0.20
```

### 2.3 Dépendances intégration Django (eFarms existant)

```txt
# requirements_django.txt (ajouts seulement)
-r requirements_core.txt
# Django 5.1.6 et reste déjà dans eFarms
```

### 2.4 Dépendances optionnelles

```txt
pytest>=8.1
pytest-cov>=4.1
jupyter>=1.0          # pour les notebooks d'exploration
```

### 2.5 Contraintes d'environnement

- **OS cible** : Windows.
- **Python** : 3.11 ou 3.12.
- **Encodage UTF-8 explicite** sur toutes les ouvertures de fichiers.
- **Pas de toolchain native** (pas de cython, pas de fortran).

---

## 3. Architecture des fichiers

```
agripredict_efarms/
├── agripredict_core/                # bibliothèque pure Python (cœur scientifique)
│   ├── __init__.py
│   ├── numerics/
│   │   ├── __init__.py
│   │   ├── linear_solvers.py        # Gauss + LU (méthode directe)
│   │   ├── iterative_solvers.py     # Jacobi + Gauss-Seidel + SOR
│   │   ├── thomas.py                # Thomas pour tridiagonal
│   │   ├── splines_quadratiques.py  # splines quadratiques
│   │   ├── levenberg_marquardt.py   # MCNL
│   │   └── simpson.py               # intégration Simpson composée
│   ├── soil/
│   │   ├── __init__.py
│   │   └── nutrient_diffusion.py    # APPLIQUE Jacobi/GS/SOR
│   ├── crop/
│   │   ├── __init__.py
│   │   ├── growth_curve.py          # APPLIQUE splines quadratiques
│   │   ├── growth_models.py         # logistique, Gompertz
│   │   ├── calibration.py           # APPLIQUE Levenberg-Marquardt
│   │   └── thermal_time.py          # APPLIQUE Simpson
│   ├── rotation/
│   │   ├── __init__.py
│   │   └── dynamic_programming.py   # programmation dynamique
│   ├── data/
│   │   ├── __init__.py
│   │   ├── nasa_power.py            # client API
│   │   ├── open_meteo.py            # client API
│   │   ├── faostat.py               # rendements de référence
│   │   └── cache.py                 # cache SQLite local
│   └── config.py                    # constantes, paramètres cultures
│
├── streamlit_app/                   # interface de démonstration scientifique
│   ├── app.py                       # accueil
│   ├── requirements.txt
│   └── pages/
│       ├── 1_📊_Vue_densemble.py
│       ├── 2_🌱_Diffusion_nutriments.py    # démo Jacobi/GS/SOR
│       ├── 3_📈_Croissance_cultures.py     # démo splines
│       ├── 4_🌡️_Cumul_thermique.py         # démo Simpson
│       ├── 5_🔄_Rotation_optimale.py       # démo prog. dynamique
│       ├── 6_🌾_Prédiction_rendement.py
│       └── 7_⚙️_Calibration.py             # démo Levenberg-Marquardt
│
├── django_module/                   # module Django à greffer sur eFarms
│   ├── agripredict/                 # nouveau Django app
│   │   ├── __init__.py
│   │   ├── apps.py
│   │   ├── models.py                # tables additionnelles MySQL
│   │   ├── views.py                 # vues de prédiction
│   │   ├── urls.py
│   │   ├── admin.py
│   │   ├── migrations/
│   │   ├── templates/agripredict/
│   │   │   ├── prediction_dashboard.html
│   │   │   └── rotation_recommendation.html
│   │   └── services/
│   │       └── prediction_service.py  # wrapper sur agripredict_core
│   └── INTEGRATION_GUIDE.md         # comment greffer sur eFarms
│
├── data/
│   ├── raw/                         # caches API
│   ├── processed/
│   └── crops/                       # paramètres typiques par culture
│       ├── cacao.json
│       ├── cafe.json
│       ├── manioc.json
│       ├── igname.json
│       ├── mais.json
│       └── riz.json
│
├── notebooks/
│   ├── 01_exploration_donnees.ipynb
│   ├── 02_etude_convergence_jacobi_gs_sor.ipynb   # cœur académique
│   ├── 03_omega_optimal_sor.ipynb                  # cœur académique
│   ├── 04_validation_splines.ipynb
│   └── 05_etude_cas_village.ipynb
│
└── tests/
    ├── __init__.py
    ├── test_linear_solvers.py
    ├── test_iterative_solvers.py    # CRITIQUE pour le projet
    ├── test_thomas.py
    ├── test_splines_quadratiques.py
    ├── test_simpson.py
    ├── test_levenberg_marquardt.py
    └── test_nutrient_diffusion.py
```

---

## 4. Cœur mathématique — les méthodes du cours

### 4.1 Méthodes itératives (Jacobi, Gauss-Seidel, SOR) — **CŒUR ACADÉMIQUE**

C'est **la partie la plus importante du projet**. Elle doit être implémentée from scratch et testée rigoureusement.

#### 4.1.1 Le problème : diffusion des nutriments

Une parcelle est découpée en N zones (5 à 20). Le bilan d'azote dans chaque zone donne :

```
À l'équilibre :
D * (somme des C_voisin - C_i) - lambda * C_i + S_i = 0
```

où :
- `D` = coefficient de diffusion entre zones
- `lambda` = taux d'absorption par les racines
- `S_i` = source (apport en fertilisant ou pluie)

Sous forme matricielle : `A * C = b` avec A creuse à diagonale dominante.

#### 4.1.2 Implémentation Jacobi (`numerics/iterative_solvers.py`)

```python
import numpy as np
from typing import Tuple

def jacobi(
    A: np.ndarray,
    b: np.ndarray,
    x0: np.ndarray = None,
    tol: float = 1e-8,
    max_iter: int = 1000
) -> Tuple[np.ndarray, int, list]:
    """Résout Ax = b par la méthode itérative de Jacobi.
    
    La méthode décompose A = D + L + U et itère selon :
        x^(k+1) = D^(-1) * ( b - (L + U) * x^(k) )
    
    Args:
        A: matrice n x n.
        b: second membre (longueur n).
        x0: vecteur initial (par défaut : zéros).
        tol: tolérance sur ||x^(k+1) - x^(k)||_inf.
        max_iter: nombre maximal d'itérations.
    
    Returns:
        x: solution (longueur n).
        n_iter: nombre d'itérations effectuées.
        history: liste des erreurs à chaque itération (pour tracé).
    
    References:
        Cours d'analyse numérique, chapitre "Méthodes itératives".
    """
    n = len(b)
    x = np.zeros(n) if x0 is None else x0.copy()
    history = []
    
    D = np.diag(A)              # diagonale
    R = A - np.diagflat(D)      # reste (L + U)
    
    for k in range(max_iter):
        x_new = (b - R @ x) / D
        err = np.max(np.abs(x_new - x))
        history.append(err)
        if err < tol:
            return x_new, k + 1, history
        x = x_new
    
    return x, max_iter, history
```

#### 4.1.3 Implémentation Gauss-Seidel

```python
def gauss_seidel(A, b, x0=None, tol=1e-8, max_iter=1000):
    """Résout Ax = b par la méthode de Gauss-Seidel.
    
    Variante par rapport à Jacobi : on utilise immédiatement les composantes
    déjà mises à jour dans la même itération.
        x_i^(k+1) = (b_i - sum_{j<i} a_ij * x_j^(k+1) - sum_{j>i} a_ij * x_j^(k)) / a_ii
    
    Converge typiquement deux fois plus vite que Jacobi pour les matrices
    à diagonale dominante.
    """
    n = len(b)
    x = np.zeros(n) if x0 is None else x0.copy()
    history = []
    
    for k in range(max_iter):
        x_old = x.copy()
        for i in range(n):
            s = sum(A[i, j] * x[j] for j in range(n) if j != i)
            x[i] = (b[i] - s) / A[i, i]
        err = np.max(np.abs(x - x_old))
        history.append(err)
        if err < tol:
            return x, k + 1, history
    
    return x, max_iter, history
```

#### 4.1.4 Implémentation SOR (Relaxation)

```python
def sor(A, b, omega, x0=None, tol=1e-8, max_iter=1000):
    """Résout Ax = b par la méthode SOR (Successive Over-Relaxation).
    
    Généralise Gauss-Seidel avec un paramètre omega :
        x_i^(k+1) = (1 - omega) * x_i^(k) + omega * x_i_GS^(k+1)
    
    Pour omega = 1 : Gauss-Seidel.
    Pour 1 < omega < 2 : sur-relaxation, accélère pour matrices DD.
    Pour 0 < omega < 1 : sous-relaxation.
    
    Args:
        omega: paramètre de relaxation (entre 0 et 2 strict).
    """
    if not (0 < omega < 2):
        raise ValueError("omega doit être dans (0, 2)")
    
    n = len(b)
    x = np.zeros(n) if x0 is None else x0.copy()
    history = []
    
    for k in range(max_iter):
        x_old = x.copy()
        for i in range(n):
            s = sum(A[i, j] * x[j] for j in range(n) if j != i)
            x_gs = (b[i] - s) / A[i, i]
            x[i] = (1 - omega) * x[i] + omega * x_gs
        err = np.max(np.abs(x - x_old))
        history.append(err)
        if err < tol:
            return x, k + 1, history
    
    return x, max_iter, history


def find_omega_optimal(A, b, omega_range=np.linspace(0.1, 1.95, 40), tol=1e-8):
    """Étude paramétrique : recherche du omega qui minimise le nombre
    d'itérations de SOR sur le système (A, b).
    
    Retourne (omega_opt, n_iter_min, results) où results est une liste
    [(omega, n_iter)] pour tracer la courbe.
    """
    results = []
    for omega in omega_range:
        _, n_iter, _ = sor(A, b, omega, tol=tol)
        results.append((omega, n_iter))
    
    omega_opt, n_iter_min = min(results, key=lambda r: r[1])
    return omega_opt, n_iter_min, results
```

#### 4.1.5 Tests obligatoires (`tests/test_iterative_solvers.py`)

```python
import numpy as np
from agripredict_core.numerics.iterative_solvers import jacobi, gauss_seidel, sor, find_omega_optimal

def matrice_diffusion(n=10, D=0.5, lambda_=0.1):
    """Construit une matrice de diffusion 1D : tridiagonale, DD."""
    A = np.zeros((n, n))
    for i in range(n):
        A[i, i] = 2*D + lambda_
        if i > 0:    A[i, i-1] = -D
        if i < n-1:  A[i, i+1] = -D
    return A


def test_jacobi_converge_vers_solution_directe():
    """Jacobi doit converger vers la solution de np.linalg.solve."""
    A = matrice_diffusion(10)
    b = np.ones(10)
    x_direct = np.linalg.solve(A, b)
    x_jacobi, n_iter, _ = jacobi(A, b, tol=1e-10)
    np.testing.assert_allclose(x_jacobi, x_direct, rtol=1e-7)
    assert n_iter < 1000


def test_gauss_seidel_converge_plus_vite_que_jacobi():
    """Sur matrice DD, Gauss-Seidel converge ~2x plus vite que Jacobi."""
    A = matrice_diffusion(20)
    b = np.ones(20)
    _, n_jacobi, _ = jacobi(A, b, tol=1e-8)
    _, n_gs, _ = gauss_seidel(A, b, tol=1e-8)
    assert n_gs < n_jacobi
    assert n_gs < 0.7 * n_jacobi  # au moins 30% plus rapide


def test_sor_avec_omega_optimal_converge_le_plus_vite():
    """SOR avec omega optimal doit converger plus vite que Gauss-Seidel."""
    A = matrice_diffusion(20)
    b = np.ones(20)
    _, n_gs, _ = gauss_seidel(A, b, tol=1e-8)
    omega_opt, n_min, _ = find_omega_optimal(A, b, tol=1e-8)
    assert n_min <= n_gs
    assert 1.0 < omega_opt < 2.0  # sur-relaxation attendue


def test_sor_omega_invalide_leve_erreur():
    """omega hors (0,2) doit lever ValueError."""
    A = matrice_diffusion(5)
    b = np.ones(5)
    import pytest
    with pytest.raises(ValueError):
        sor(A, b, omega=2.5)
    with pytest.raises(ValueError):
        sor(A, b, omega=0.0)
```

### 4.2 Splines quadratiques

#### 4.2.1 Le problème : courbe de croissance

On a N points de mesure `(t_i, h_i)` (par exemple, hauteur du maïs mesurée tous les 15 jours). On cherche une fonction `S(t)` continue et de classe C¹ qui passe par tous les points et est polynomiale par morceaux de degré 2.

#### 4.2.2 Construction du système

Sur chaque intervalle `[t_i, t_{i+1}]`, on a un polynôme de degré 2 :

```
S_i(t) = a_i + b_i * (t - t_i) + c_i * (t - t_i)^2
```

Soit 3N inconnues. Les contraintes :
- N+1 conditions de passage (S_i(t_i) = h_i et S_i(t_{i+1}) = h_{i+1}).
- N conditions de C¹ (S'_i(t_{i+1}) = S'_{i+1}(t_{i+1})).
- 1 condition supplémentaire (typique : S'(t_0) = 0 ou conditions naturelles).

Le système est tridiagonal → **algorithme de Thomas**.

#### 4.2.3 Implémentation (`numerics/splines_quadratiques.py`)

```python
import numpy as np

class SplineQuadratique:
    """Spline quadratique passant par N+1 points.
    
    Construction par résolution d'un système tridiagonal via l'algorithme
    de Thomas (variante optimisée O(n) de la décomposition LU).
    """
    
    def __init__(self, t, y, derivee_initiale=0.0):
        """
        Args:
            t: abscisses (longueur N+1, strictement croissantes).
            y: ordonnées correspondantes (longueur N+1).
            derivee_initiale: valeur imposée de S'(t_0).
        """
        self.t = np.asarray(t, dtype=float)
        self.y = np.asarray(y, dtype=float)
        self.N = len(t) - 1  # nombre d'intervalles
        self._construire(derivee_initiale)
    
    def _construire(self, derivee_initiale):
        """Construit les coefficients par récurrence simple.
        
        Sur chaque intervalle [t_i, t_{i+1}], on a 3 inconnues mais on peut
        propager les dérivées : si S'(t_i) = z_i est connu, alors :
            a_i = y_i
            b_i = z_i
            c_i = (y_{i+1} - y_i - z_i * h_i) / h_i^2
        
        Et z_{i+1} = b_i + 2 * c_i * h_i = ... (récurrence).
        """
        N = self.N
        h = np.diff(self.t)
        z = np.zeros(N + 1)  # dérivées aux nœuds
        z[0] = derivee_initiale
        
        for i in range(N):
            # z_{i+1} = -z_i + 2 * (y_{i+1} - y_i) / h_i
            z[i+1] = -z[i] + 2 * (self.y[i+1] - self.y[i]) / h[i]
        
        # coefficients par intervalle
        self.a = self.y[:-1].copy()
        self.b = z[:-1].copy()
        self.c = (z[1:] - z[:-1]) / (2 * h)
    
    def __call__(self, t_eval):
        """Évalue la spline en t_eval (scalaire ou tableau)."""
        t_eval = np.atleast_1d(t_eval)
        result = np.empty_like(t_eval, dtype=float)
        
        for k, tk in enumerate(t_eval):
            # trouver l'intervalle
            i = np.searchsorted(self.t, tk) - 1
            i = max(0, min(i, self.N - 1))
            dt = tk - self.t[i]
            result[k] = self.a[i] + self.b[i] * dt + self.c[i] * dt**2
        
        return result if t_eval.ndim > 0 else result[0]
```

#### 4.2.4 Tests obligatoires

```python
def test_spline_quadratique_passe_par_les_points():
    t = [0, 1, 2, 3, 4]
    y = [0, 1, 4, 9, 16]  # x^2
    S = SplineQuadratique(t, y, derivee_initiale=0)
    for ti, yi in zip(t, y):
        np.testing.assert_allclose(S(ti), yi, atol=1e-12)


def test_spline_quadratique_classe_C1():
    t = np.linspace(0, 10, 11)
    y = np.sin(t)
    S = SplineQuadratique(t, y, derivee_initiale=np.cos(0))
    
    # vérifier continuité de la dérivée aux nœuds intérieurs
    eps = 1e-6
    for ti in t[1:-1]:
        derivee_gauche = (S(ti) - S(ti - eps)) / eps
        derivee_droite = (S(ti + eps) - S(ti)) / eps
        np.testing.assert_allclose(derivee_gauche, derivee_droite, atol=1e-3)
```

### 4.3 Algorithme de Thomas (système tridiagonal)

```python
def thomas(a, b, c, d):
    """Résout un système tridiagonal Tx = d en O(n).
    
    Args:
        a: sous-diagonale (longueur n, a[0] ignoré).
        b: diagonale (longueur n).
        c: sur-diagonale (longueur n, c[n-1] ignoré).
        d: second membre (longueur n).
    
    Returns:
        x: solution (longueur n).
    
    References:
        Thomas, L. H. (1949). Cours d'analyse numérique chapitre LU.
    """
    n = len(d)
    c_prime = np.zeros(n)
    d_prime = np.zeros(n)
    
    # phase descendante
    c_prime[0] = c[0] / b[0]
    d_prime[0] = d[0] / b[0]
    for i in range(1, n):
        m = b[i] - a[i] * c_prime[i-1]
        c_prime[i] = c[i] / m if i < n - 1 else 0
        d_prime[i] = (d[i] - a[i] * d_prime[i-1]) / m
    
    # phase remontante
    x = np.zeros(n)
    x[n-1] = d_prime[n-1]
    for i in range(n-2, -1, -1):
        x[i] = d_prime[i] - c_prime[i] * x[i+1]
    
    return x
```

---

## 5. Extensions hors cours

### 5.1 Levenberg-Marquardt — calibration des modèles de croissance

```python
from scipy.optimize import least_squares
import numpy as np

def croissance_logistique(t, H_max, k, t_inflexion):
    """Modèle logistique : H(t) = H_max / (1 + exp(-k * (t - t_inflexion)))"""
    return H_max / (1 + np.exp(-k * (t - t_inflexion)))


def calibrer_logistique(t_data, h_data, p0=None):
    """Calibre les 3 paramètres par moindres carrés non linéaires (LM)."""
    if p0 is None:
        p0 = [max(h_data), 0.1, np.median(t_data)]
    
    def residus(params):
        H_max, k, t_inflexion = params
        return croissance_logistique(t_data, H_max, k, t_inflexion) - h_data
    
    result = least_squares(residus, p0, method='lm')
    return result.x, result.cost
```

### 5.2 Simpson composée — cumul thermique

```python
def simpson_composee(y, h):
    """Intégration de Simpson composée pour n pair (n+1 points).
    
    I ≈ h/3 * (y_0 + 4*(y_1+y_3+...) + 2*(y_2+y_4+...) + y_n)
    
    Précision : O(h^4).
    """
    n = len(y) - 1
    if n % 2 != 0:
        raise ValueError("Simpson composée nécessite un nombre pair d'intervalles")
    
    S = y[0] + y[-1]
    for i in range(1, n):
        S += 4 * y[i] if i % 2 == 1 else 2 * y[i]
    return S * h / 3


def cumul_degre_jour(temperatures, T_seuil=10.0, dt=1.0):
    """Calcule l'intégrale des températures au-dessus de T_seuil.
    
    Args:
        temperatures: tableau journalier (longueur N+1).
        T_seuil: température de base (°C).
        dt: pas temporel (jours, par défaut 1).
    """
    excedent = np.maximum(0, np.asarray(temperatures) - T_seuil)
    
    # Simpson nécessite n pair → ajuster si besoin
    if (len(excedent) - 1) % 2 == 1:
        excedent = excedent[:-1]
    
    return simpson_composee(excedent, dt)
```

### 5.3 Programmation dynamique — rotation des cultures

```python
def rotation_optimale_dp(cultures, n_saisons, contraintes, prix):
    """Trouve la rotation optimale par programmation dynamique.
    
    État : (saison, derniere_culture)
    Action : prochaine culture à planter
    Récompense : prix - cout_intrants - penalite_contrainte
    
    Args:
        cultures: liste des cultures possibles.
        n_saisons: horizon (3 à 5 typiquement).
        contraintes: dict avec règles agronomiques (ex : pas 2 fois la
                     même famille consécutive).
        prix: dict {culture: prix_kg}.
    
    Returns:
        sequence_optimale: liste de cultures pour chaque saison.
        valeur_optimale: revenu total attendu.
    """
    # Initialisation : V[saison][culture] = valeur optimale jusqu'ici
    V = {}
    parent = {}
    
    # Saison 0 : pas de contrainte sur la culture précédente
    for c in cultures:
        V[(0, c)] = revenu(c, prix)
        parent[(0, c)] = None
    
    # Saisons suivantes : équation de Bellman
    for s in range(1, n_saisons):
        for c in cultures:
            best_value = -np.inf
            best_pred = None
            for c_prev in cultures:
                if not contrainte_violee(c_prev, c, contraintes):
                    v = V[(s-1, c_prev)] + revenu(c, prix)
                    if v > best_value:
                        best_value = v
                        best_pred = c_prev
            V[(s, c)] = best_value
            parent[(s, c)] = best_pred
    
    # Reconstruction de la séquence optimale
    final_culture = max(cultures, key=lambda c: V[(n_saisons-1, c)])
    sequence = [final_culture]
    s = n_saisons - 1
    while parent[(s, sequence[-1])] is not None:
        sequence.append(parent[(s, sequence[-1])])
        s -= 1
    sequence.reverse()
    
    return sequence, V[(n_saisons-1, final_culture)]
```

---

## 6. UI Streamlit — démo scientifique

### 6.1 Page d'accueil `streamlit_app/app.py`

```python
import streamlit as st

st.set_page_config(page_title="AgriPredict eFarms", page_icon="🌾", layout="wide")

st.title("🌾 AgriPredict eFarms")
st.subheader("Démonstration scientifique — méthodes d'analyse numérique pour l'agriculture")

st.markdown("""
Cette interface permet de visualiser et comparer les méthodes numériques utilisées
dans le projet AgriPredict eFarms. Choisissez une page dans le menu latéral.

**Méthodes du cours** :
- Page 2 : Diffusion des nutriments (Jacobi, Gauss-Seidel, SOR)
- Page 3 : Croissance des cultures (Splines quadratiques)

**Extensions** :
- Page 4 : Cumul thermique (Simpson)
- Page 5 : Rotation optimale (Programmation dynamique)
- Page 7 : Calibration (Levenberg-Marquardt)
""")
```

### 6.2 Page 2 — démo Jacobi/GS/SOR (LA PAGE LA PLUS IMPORTANTE)

**Spécifications détaillées** :

```python
# pages/2_🌱_Diffusion_nutriments.py
import streamlit as st
import numpy as np
import plotly.graph_objects as go
from agripredict_core.soil.nutrient_diffusion import construire_systeme_diffusion
from agripredict_core.numerics.iterative_solvers import jacobi, gauss_seidel, sor, find_omega_optimal

st.title("🌱 Diffusion des nutriments dans le sol")

# Sidebar : paramètres physiques
st.sidebar.header("Paramètres physiques")
n_zones = st.sidebar.slider("Nombre de zones", 5, 30, 10)
D = st.sidebar.slider("Coefficient de diffusion D", 0.1, 2.0, 0.5)
lambda_ = st.sidebar.slider("Absorption racinaire lambda", 0.01, 0.5, 0.1)
tol = st.sidebar.select_slider("Tolérance", options=[1e-4, 1e-6, 1e-8, 1e-10], value=1e-8)

# Sidebar : paramètres SOR
st.sidebar.header("Paramètre SOR")
omega = st.sidebar.slider("omega", 0.1, 1.95, 1.0, step=0.05)

# Construction du système
A, b = construire_systeme_diffusion(n_zones, D, lambda_)

# Onglets
tab1, tab2, tab3, tab4 = st.tabs([
    "Comparaison Jacobi / GS / SOR",
    "Étude omega optimal",
    "Solution physique",
    "Diagnostic numérique"
])

with tab1:
    st.subheader("Convergence des trois méthodes")
    
    _, n_j, hist_j = jacobi(A, b, tol=tol)
    _, n_gs, hist_gs = gauss_seidel(A, b, tol=tol)
    _, n_sor, hist_sor = sor(A, b, omega, tol=tol)
    
    col1, col2, col3 = st.columns(3)
    col1.metric("Jacobi", f"{n_j} iter")
    col2.metric("Gauss-Seidel", f"{n_gs} iter", f"{n_j-n_gs:+d} vs Jacobi")
    col3.metric(f"SOR (ω={omega})", f"{n_sor} iter", f"{n_gs-n_sor:+d} vs GS")
    
    fig = go.Figure()
    fig.add_trace(go.Scatter(y=hist_j, name="Jacobi"))
    fig.add_trace(go.Scatter(y=hist_gs, name="Gauss-Seidel"))
    fig.add_trace(go.Scatter(y=hist_sor, name=f"SOR (ω={omega})"))
    fig.update_yaxes(type="log", title="Erreur ||x^(k+1) - x^(k)||")
    fig.update_xaxes(title="Itération")
    st.plotly_chart(fig, use_container_width=True)

with tab2:
    st.subheader("Recherche du omega optimal")
    omega_opt, n_min, results = find_omega_optimal(A, b, tol=tol)
    
    omegas = [r[0] for r in results]
    n_iters = [r[1] for r in results]
    
    fig2 = go.Figure()
    fig2.add_trace(go.Scatter(x=omegas, y=n_iters, mode='lines+markers'))
    fig2.add_vline(x=omega_opt, line_dash="dash", annotation_text=f"ω optimal = {omega_opt:.3f}")
    fig2.update_xaxes(title="omega")
    fig2.update_yaxes(title="Nombre d'itérations")
    st.plotly_chart(fig2, use_container_width=True)
    
    st.success(f"omega optimal = {omega_opt:.3f} → {n_min} itérations")

with tab3:
    st.subheader("Profil de concentration en azote")
    x_sol, _, _ = sor(A, b, omega_opt, tol=tol)
    
    fig3 = go.Figure()
    fig3.add_trace(go.Bar(x=list(range(n_zones)), y=x_sol))
    fig3.update_xaxes(title="Zone de la parcelle")
    fig3.update_yaxes(title="Concentration en azote (g/m²)")
    st.plotly_chart(fig3, use_container_width=True)

with tab4:
    st.subheader("Conditions de convergence")
    diag_dom = np.all(2 * np.abs(np.diag(A)) >= np.sum(np.abs(A), axis=1))
    st.metric("Diagonale dominante", "OUI ✓" if diag_dom else "NON ✗")
    
    st.write("**Matrice A (extrait) :**")
    st.dataframe(A[:8, :8])
```

### 6.3 Autres pages (résumé)

| Page | Contenu |
|------|---------|
| 3 — Croissance | Upload mesures, splines quadratiques, prédiction date de récolte |
| 4 — Cumul thermique | Visualisation degrés-jours, comparaison Simpson vs trapèze |
| 5 — Rotation | Choix cultures et contraintes, séquence optimale + revenu attendu |
| 6 — Prédiction rendement | Saisie parcelle, prédiction kg/ha avec IC |
| 7 — Calibration | Upload historique, ajustement Gompertz, paramètres + courbes |

---

## 7. Phases d'implémentation (12 semaines)

### Phase 1 — Fondations et systèmes linéaires (semaines 1 à 2)
- L1.1 : `numerics/linear_solvers.py` (Gauss + LU) + tests
- L1.2 : `numerics/thomas.py` + tests
- L1.3 : `soil/nutrient_diffusion.py` (construction du système A, b)
- L1.4 : Setup pytest, structure du repo

### Phase 2 — Jacobi, Gauss-Seidel, SOR (semaines 3 à 4) ⭐ CŒUR ACADÉMIQUE
- L2.1 : `numerics/iterative_solvers.py` (Jacobi + GS + SOR)
- L2.2 : `tests/test_iterative_solvers.py` complet
- L2.3 : `find_omega_optimal()`
- L2.4 : Notebook `02_etude_convergence_jacobi_gs_sor.ipynb`
- L2.5 : Notebook `03_omega_optimal_sor.ipynb`
- L2.6 : Page Streamlit 2 complète

### Phase 3 — Splines et calibration (semaines 5 à 6)
- L3.1 : `numerics/splines_quadratiques.py` + tests
- L3.2 : `crop/growth_curve.py` (application aux cultures)
- L3.3 : `crop/growth_models.py` (logistique, Gompertz)
- L3.4 : `numerics/levenberg_marquardt.py` + `crop/calibration.py`
- L3.5 : `numerics/simpson.py` + `crop/thermal_time.py`
- L3.6 : Pages Streamlit 3, 4, 7

### Phase 4 — Données et prédiction (semaines 7 à 8)
- L4.1 : `data/nasa_power.py` avec cache SQLite
- L4.2 : `data/open_meteo.py`
- L4.3 : `data/faostat.py`
- L4.4 : Modèle prédictif de rendement (combinant tout)
- L4.5 : Page Streamlit 6 (prédiction)

### Phase 5 — Rotation (semaine 9)
- L5.1 : `rotation/dynamic_programming.py`
- L5.2 : Page Streamlit 5

### Phase 6 — Intégration eFarms Django (semaines 10 à 11)
- L6.1 : `django_module/agripredict/` (Django app complète)
- L6.2 : Migrations MySQL
- L6.3 : Templates HTMX intégrés
- L6.4 : Documentation `INTEGRATION_GUIDE.md`

### Phase 7 — Étude de cas, rapport (semaine 12)
- L7.1 : Notebook `05_etude_cas_village.ipynb`
- L7.2 : Rapport scientifique (séparé)
- L7.3 : Slides soutenance
- L7.4 : Démo vidéo 3 minutes

---

## 8. Conventions de code

- **Langue** : commentaires, docstrings et noms de variables explicatifs en **français**.
- **Style** : PEP-8, formatage `black` (88 colonnes).
- **Type hints** partout dans `agripredict_core/`.
- **Docstrings format Google** avec section `References` citant le cours.
- **Pas de `print`** dans le code métier — utiliser `logging`.
- **Encodage UTF-8 explicite** sur toutes les ouvertures de fichiers.

---

## 9. Critères d'acceptation finaux

- [ ] `pytest tests/ -v` tout vert (au moins 20 tests).
- [ ] Test : Gauss-Seidel converge plus vite que Jacobi (factor 2).
- [ ] Test : SOR avec omega_opt converge plus vite que GS.
- [ ] Test : spline quadratique passe par les points et est C¹.
- [ ] Test : Simpson sur sin(x) donne ordre 4.
- [ ] `streamlit run streamlit_app/app.py` lance les 7 pages.
- [ ] La page 2 (Jacobi/GS/SOR) montre clairement la hiérarchie des convergences.
- [ ] La page 2 montre le omega optimal en interactif.
- [ ] Module Django se branche sur eFarms sans casser l'existant.
- [ ] README explique chaque méthode avec référence au cours.

---

## 10. Démarrage rapide pour Claude Code

```bash
# 1. créer l'arborescence
mkdir agripredict_efarms && cd agripredict_efarms
git init

# 2. créer les venvs et installer
python -m venv venv
venv\Scripts\activate    # Windows
pip install -r streamlit_app/requirements.txt

# 3. ordre d'implémentation :
#    Phase 1 : fondations
#    Phase 2 : Jacobi/GS/SOR (LE CŒUR)
#    Phase 3 : splines + calibration
#    Phase 4 : données + prédiction
#    Phase 5 : rotation
#    Phase 6 : intégration Django
#    Phase 7 : doc

# 4. à chaque phase :
pytest tests/ -v
streamlit run streamlit_app/app.py
```

**Première commande à donner à Claude Code** :

> « Implémente la Phase 1 puis la Phase 2 d'AgriPredict eFarms en suivant `AGRIPREDICT_SPEC.md`. Crée d'abord l'arborescence complète, le `requirements.txt`, et le squelette `agripredict_core/`. Ensuite implémente Phase 1 : `numerics/linear_solvers.py` (Gauss et LU), `numerics/thomas.py`, et leurs tests. Puis Phase 2 (LE CŒUR) : `numerics/iterative_solvers.py` avec Jacobi, Gauss-Seidel et SOR from scratch (sans utiliser scipy.sparse.linalg), la fonction `find_omega_optimal()`, et tous les tests `tests/test_iterative_solvers.py`. Termine par la page Streamlit `streamlit_app/pages/2_🌱_Diffusion_nutriments.py` complète avec ses 4 onglets. Ne commence pas la Phase 3 tant que les tests Phase 2 ne sont pas tous verts. »

---

## 11. Pièges connus à éviter

1. **Matrice non DD** : si tu testes avec une matrice non à diagonale dominante, Jacobi peut diverger. Toujours vérifier la condition avant l'appel.
2. **omega = 1 et omega = 2** : à éviter dans la sweep (omega = 0 fait planter, omega = 2 limite de stabilité). Tester omega ∈ [0.1, 1.95].
3. **Streamlit recharge tout** : décorer les calculs lourds avec `@st.cache_data`.
4. **Encodage Windows** : `open(..., encoding='utf-8')` partout.
5. **Données synthétiques** : toujours signaler clairement à l'utilisateur quand on utilise du synthétique.
6. **NASA POWER fuseaux** : convertir en heure d'Abidjan (UTC+0) explicitement.
7. **Calibration LM** : 5 redémarrages avec p0 différents pour éviter les minima locaux.
8. **Tests numériques** : utiliser `np.testing.assert_allclose(rtol=...)` plutôt que `==` pour les comparaisons de flottants.

---

## 12. Glossaire technique

| Terme | Définition |
|-------|-----------|
| **Jacobi** | Méthode itérative parallélisable, x^(k+1) = D⁻¹(b - (L+U)x^(k)) |
| **Gauss-Seidel** | Variante séquentielle, exploite les composantes mises à jour |
| **SOR** | Successive Over-Relaxation, généralise GS avec paramètre omega |
| **Diagonale dominante (DD)** | |a_ii| ≥ Σ|a_ij| pour j ≠ i, condition de convergence |
| **omega optimal** | Valeur qui minimise le rayon spectral, accélère la convergence |
| **Spline quadratique** | Polynôme par morceaux degré 2, classe C¹ |
| **Thomas** | Algorithme O(n) pour systèmes tridiagonaux (LU optimisé) |
| **Levenberg-Marquardt** | Combine Gauss-Newton et descente de gradient pour MCNL |
| **Simpson composée** | Quadrature ordre 4 par paraboles |
| **Programmation dynamique** | Optimisation séquentielle par principe de Bellman |

---

*Fin de la spécification AgriPredict eFarms. Document destiné à Claude Code, à conserver dans la racine du projet.*
