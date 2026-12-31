from __future__ import annotations

from collections.abc import Callable

import numpy as np


def chebyshev_nodes(n_points: int, a: float = -1.0, b: float = 1.0) -> np.ndarray:
    """Return Chebyshev nodes of the first kind mapped to [a, b] to suppress Runge oscillations."""
    k = np.arange(n_points)
    nodes = np.cos((2 * k + 1) * np.pi / (2 * n_points))
    return 0.5 * (a + b) + 0.5 * (b - a) * nodes


def chebyshev_interpolant(
    f: Callable[[np.ndarray], np.ndarray],
    degree: int,
    a: float = -1.0,
    b: float = 1.0,
) -> np.poly1d:
    """Construct degree-d polynomial interpolant on Chebyshev nodes over [a, b]."""
    xs = chebyshev_nodes(degree + 1, a, b)
    ys = f(xs)
    return np.poly1d(np.polyfit(xs, ys, degree))
