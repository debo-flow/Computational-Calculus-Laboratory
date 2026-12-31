from __future__ import annotations

from collections.abc import Callable

import numpy as np
from scipy.integrate import solve_ivp


def adaptive_simpson(
    f: Callable[[float], float],
    a: float,
    b: float,
    tol: float = 1e-10,
    max_depth: int = 20,
) -> float:
    """Recursion-bounded adaptive Simpson quadrature with Richardson correction."""
    def _s(x0: float, x1: float) -> float:
        m = 0.5 * (x0 + x1)
        return (x1 - x0) / 6.0 * (f(x0) + 4.0 * f(m) + f(x1))

    def _rec(x0: float, x1: float, whole: float, depth: int, local_tol: float) -> float:
        m = 0.5 * (x0 + x1)
        left, right = _s(x0, m), _s(m, x1)
        delta = left + right - whole
        if depth <= 0 or abs(delta) <= 15.0 * local_tol:
            return left + right + delta / 15.0
        return _rec(x0, m, left, depth - 1, local_tol / 2.0) + _rec(m, x1, right, depth - 1, local_tol / 2.0)

    return _rec(float(a), float(b), _s(float(a), float(b)), max_depth, tol)


def solve_ode_adaptive(
    rhs: Callable[[float, np.ndarray], np.ndarray],
    t_span: tuple[float, float],
    y0: list[float] | np.ndarray,
    stiff: bool = False,
    rtol: float = 1e-6,
    atol: float = 1e-9,
):
    """Unified adaptive IVP solver routing stiff problems to implicit Radau and non-stiff to RK45."""
    method = "Radau" if stiff else "RK45"
    return solve_ivp(rhs, t_span, np.atleast_1d(np.asarray(y0, dtype=float)), method=method, rtol=rtol, atol=atol)
