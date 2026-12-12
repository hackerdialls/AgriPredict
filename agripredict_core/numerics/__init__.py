"""
Module numerics — Méthodes numériques implémentées from scratch.
Aucun recours à NumPy/SciPy pour les algorithmes de base.
"""

from .iterative_solvers import jacobi, gauss_seidel, sor, comparer_solveurs
from .thomas import thomas
from .splines_quadratiques import SplineQuadratique
from .simpson import simpson_composite, simpson_adaptatif
from .levenberg_marquardt import levenberg_marquardt
from .linear_solvers import elimination_gaussienne, decomposition_lu

__all__ = [
    "jacobi", "gauss_seidel", "sor", "comparer_solveurs",
    "thomas",
    "SplineQuadratique",
    "simpson_composite", "simpson_adaptatif",
    "levenberg_marquardt",
    "elimination_gaussienne", "decomposition_lu",
]
