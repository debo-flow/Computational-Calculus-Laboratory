from __future__ import annotations

import sympy as sp


def laplace_transform_expr(expr: sp.Expr, t: sp.Symbol, s: sp.Symbol) -> dict:
    """Compute unilateral Laplace transform and region of convergence."""
    f_s, a, cond = sp.laplace_transform(expr, t, s, noconds=False)
    return {"transform": sp.simplify(f_s), "abscissa_of_convergence": a, "condition": cond}


def inverse_laplace_expr(expr: sp.Expr, s: sp.Symbol, t: sp.Symbol) -> sp.Expr:
    """Compute inverse Laplace transform."""
    return sp.simplify(sp.inverse_laplace_transform(expr, s, t))


def fourier_transform_expr(expr: sp.Expr, x: sp.Symbol, k: sp.Symbol) -> sp.Expr:
    """Compute ordinary-frequency Fourier transform."""
    return sp.simplify(sp.fourier_transform(expr, x, k))
