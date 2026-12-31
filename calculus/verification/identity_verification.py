from __future__ import annotations

import numpy as np
import sympy as sp

from calculus.symbolic.simplification import canonical_simplify


def verify_identity(
    lhs: sp.Expr,
    rhs: sp.Expr,
    var: sp.Symbol,
    samples: int = 24,
    seed: int = 42,
    tol: float = 1e-9,
) -> dict:
    """Dual symbolic + randomized signed real-domain numeric identity verification."""
    diff_simplified = canonical_simplify(lhs - rhs)
    sym_equal = bool(diff_simplified == 0)

    f_l = sp.lambdify(var, lhs, "numpy")
    f_r = sp.lambdify(var, rhs, "numpy")
    rng = np.random.default_rng(seed)
    pts = np.concatenate([rng.uniform(-5.0, -0.2, samples // 2), rng.uniform(0.2, 5.0, samples // 2)])
    with np.errstate(all="ignore"):
        vl = np.broadcast_to(np.asarray(f_l(pts), dtype=complex), pts.shape)
        vr = np.broadcast_to(np.asarray(f_r(pts), dtype=complex), pts.shape)
    diffs = np.abs(vl - vr)
    finite = diffs[np.isfinite(diffs)]
    max_err = float(np.max(finite)) if finite.size else float("inf")
    return {
        "symbolic_equal": sym_equal,
        "numeric_max_err": max_err,
        "verified": bool(max_err < tol),
    }
