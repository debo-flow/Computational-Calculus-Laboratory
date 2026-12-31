from __future__ import annotations

from collections.abc import Callable

import numpy as np
from scipy.integrate import quad


def gauss_legendre(f: Callable[[np.ndarray], np.ndarray], a: float, b: float, n_points: int = 16) -> float:
    """n-point Gauss-Legendre quadrature (exact for polynomials up to degree 2n - 1)."""
    nodes, weights = np.polynomial.legendre.leggauss(n_points)
    mapped = 0.5 * (b - a) * nodes + 0.5 * (a + b)
    return float(0.5 * (b - a) * np.dot(weights, f(mapped)))


def quad_adaptive_scipy(f: Callable[[float], float], a: float, b: float) -> dict:
    """QUADPACK adaptive quadrature supporting finite and semi-infinite/infinite bounds."""
    val, err = quad(f, a, b)
    return {"value": float(val), "error_estimate": float(err)}
