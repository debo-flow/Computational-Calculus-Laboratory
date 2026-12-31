from __future__ import annotations

from collections.abc import Callable

from scipy.optimize import brentq


def safeguarded_root(
    f: Callable[[float], float],
    a: float,
    b: float,
    xtol: float = 1e-12,
    maxiter: int = 100,
) -> dict:
    """Bracketed Brent root solver guaranteeing convergence whenever f(a)*f(b) <= 0."""
    fa, fb = f(a), f(b)
    if fa * fb > 0:
        raise ValueError(f"Root not bracketed on [{a}, {b}]: f(a)={fa}, f(b)={fb}.")
    root, info = brentq(f, a, b, xtol=xtol, maxiter=maxiter, full_output=True)
    return {
        "root": float(root),
        "residual": abs(float(f(root))),
        "iterations": info.iterations,
        "converged": bool(info.converged),
    }
