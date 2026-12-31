from __future__ import annotations

import math
from typing import Any

import numpy as np
import sympy as sp
from sympy.calculus.singularities import singularities

from calculus.symbolic.safe_parser import safe_eval_real_1d


def _coerce_bound(val: int | float | sp.Expr) -> sp.Expr:
    if isinstance(val, sp.Expr):
        return val
    if isinstance(val, int):
        return sp.Integer(val)
    if isinstance(val, float):
        if math.isinf(val):
            return sp.oo if val > 0 else -sp.oo
        return sp.Float(str(val))
    raise TypeError(f"Unsupported bound type: {type(val).__name__}")


def rigorous_two_sided_limit(expr: sp.Expr, var: sp.Symbol, point: int | float | sp.Expr) -> dict[str, Any]:
    """Compute left, right, and two-sided limits without falling for SymPy's dir='+' default."""
    pt = _coerce_bound(point)
    if pt in (sp.oo, -sp.oo):
        val = sp.limit(expr, var, pt)
        osc = isinstance(val, sp.AccumBounds)
        return {
            "exists": not osc and val.is_finite is not False,
            "value": None if osc else val,
            "left": val,
            "right": val,
            "status": "oscillatory_dne" if osc else "evaluated",
        }

    left = sp.limit(expr, var, pt, dir="-")
    right = sp.limit(expr, var, pt, dir="+")
    osc = isinstance(left, sp.AccumBounds) or isinstance(right, sp.AccumBounds)
    if osc:
        equal = False
    elif left.is_finite and right.is_finite:
        equal = sp.simplify(left - right) == 0
    else:
        equal = left == right

    return {
        "exists": bool(equal),
        "value": right if equal else None,
        "left": left,
        "right": right,
        "status": "oscillatory_dne" if osc else ("exists" if equal else "one_sided_mismatch"),
    }


def classify_discontinuity(expr: sp.Expr, var: sp.Symbol, point: int | float | sp.Expr) -> dict[str, Any]:
    """Classify point behavior into continuous, removable, jump, infinite, or essential_oscillatory."""
    pt = _coerce_bound(point)
    lim = rigorous_two_sided_limit(expr, var, pt)
    try:
        f_val = expr.subs(var, pt)
        f_defined = not (f_val.has(sp.nan, sp.zoo, sp.oo, -sp.oo) or f_val in (sp.nan, sp.zoo))
    except Exception:
        f_val, f_defined = sp.nan, False

    left_lim, right_lim = lim["left"], lim["right"]
    if lim["status"] == "oscillatory_dne":
        kind = "essential_oscillatory"
    elif left_lim in (sp.oo, -sp.oo, sp.zoo) or right_lim in (sp.oo, -sp.oo, sp.zoo):
        kind = "infinite"
    elif not lim["exists"]:
        kind = "jump"
    elif f_defined and sp.simplify(f_val - lim["value"]) == 0:
        kind = "continuous"
    else:
        kind = "removable"
    return {"classification": kind, "function_value": f_val if f_defined else None, "limit": lim}


def safe_definite_integral(
    expr: sp.Expr,
    var: sp.Symbol,
    a: int | float | sp.Expr,
    b: int | float | sp.Expr,
    cauchy_pv: bool = False,
) -> dict[str, Any]:
    """Split definite/improper integrals across interior singularities before integrating."""
    a_sym, b_sym = _coerce_bound(a), _coerce_bound(b)
    sign = 1
    if a_sym.is_extended_real and b_sym.is_extended_real and bool(a_sym > b_sym):
        a_sym, b_sym, sign = b_sym, a_sym, -1

    interior: list[sp.Expr] = []
    try:
        sings = singularities(expr, var, sp.Interval.open(a_sym, b_sym))
        if isinstance(sings, sp.FiniteSet):
            interior = sorted(sings, key=lambda v: float(v.evalf()))
    except (NotImplementedError, TypeError):
        # Fallback for older SymPy versions where singularities() takes 2 args
        try:
            sings = singularities(expr, var)
            if isinstance(sings, sp.sets.Set):
                inter = sings.intersect(sp.Interval.open(a_sym, b_sym))
                if isinstance(inter, sp.FiniteSet):
                    interior = sorted(inter, key=lambda v: float(v.evalf()))
        except Exception:
            interior = []

    if cauchy_pv and interior:
        try:
            pv = sp.Integral(expr, (var, a_sym, b_sym)).principal_value()
        except Exception:
            # Explicit symmetric epsilon-limit fallback
            eps = sp.Symbol("_eps", positive=True)
            pts = [a_sym, *interior, b_sym]
            pv_sum = sp.S.Zero
            for i in range(len(pts) - 1):
                lo = pts[i] + eps if i > 0 else pts[i]
                hi = pts[i + 1] - eps if i + 1 < len(pts) - 1 else pts[i + 1]
                pv_sum += sp.integrate(expr, (var, lo, hi))
            pv = sp.limit(pv_sum, eps, 0, dir="+")
        return {
            "convergent": bool(getattr(pv, "is_finite", False)),
            "value": sp.simplify(sign * pv),
            "cauchy_principal_value": True,
            "interior_singularities": interior,
        }

    pts = [a_sym, *interior, b_sym]
    parts = []
    for p, q in zip(pts[:-1], pts[1:], strict=True):
        val = sp.integrate(expr, (var, p, q))
        if val.has(sp.oo, -sp.oo, sp.zoo, sp.nan):
            return {
                "convergent": False,
                "value": sign * val,
                "cauchy_principal_value": False,
                "interior_singularities": interior,
            }
        parts.append(val)
    return {
        "convergent": True,
        "value": sp.simplify(sign * sum(parts)),
        "cauchy_principal_value": False,
        "interior_singularities": interior,
    }


def analyze_series_convergence(term: sp.Expr, n: sp.Symbol, start: int = 1) -> dict[str, Any]:
    """Classify infinite series into absolutely_convergent, conditionally_convergent, divergent, or inconclusive."""
    s = sp.Sum(term, (n, start, sp.oo))
    try:
        nth_limit = sp.limit(term, n, sp.oo)
    except Exception:
        nth_limit = None

    if nth_limit is not None and not isinstance(nth_limit, sp.AccumBounds) and sp.simplify(nth_limit) != 0:
        return {
            "classification": "divergent",
            "convergent": False,
            "absolutely_convergent": False,
            "method": "nth_term_divergence_test",
            "nth_term_limit": nth_limit,
        }

    try:
        conv = bool(s.is_convergent())
        abs_conv = bool(s.is_absolutely_convergent())
        cls = "absolutely_convergent" if abs_conv else ("conditionally_convergent" if conv else "divergent")
        return {
            "classification": cls,
            "convergent": conv,
            "absolutely_convergent": abs_conv,
            "method": "sympy_sum_convergence",
            "nth_term_limit": nth_limit,
        }
    except Exception:
        try:
            ratio = sp.limit(sp.Abs(term.subs(n, n + 1) / term), n, sp.oo)
        except Exception:
            ratio = None
        if ratio is not None and getattr(ratio, "is_real", False) and not isinstance(ratio, sp.AccumBounds):
            if bool(ratio < 1):
                return {
                    "classification": "absolutely_convergent",
                    "convergent": True,
                    "absolutely_convergent": True,
                    "method": "ratio_test_fallback",
                    "nth_term_limit": nth_limit,
                }
            if bool(ratio > 1):
                return {
                    "classification": "divergent",
                    "convergent": False,
                    "absolutely_convergent": False,
                    "method": "ratio_test_fallback",
                    "nth_term_limit": nth_limit,
                }
        return {
            "classification": "inconclusive_periodic_or_dirichlet",
            "convergent": None,
            "absolutely_convergent": None,
            "method": "guarded_fallback",
            "nth_term_limit": nth_limit,
        }


def taylor_with_lagrange_bound(
    expr: sp.Expr,
    var: sp.Symbol,
    center: float,
    order: int,
    eval_point: float,
) -> dict[str, Any]:
    """Compute Taylor polynomial T_n(x) and numerical Lagrange remainder bound over [center, eval_point]."""
    a_sym = sp.nsimplify(center, rational=True)
    poly = sp.series(expr, var, a_sym, order + 1).removeO()
    deriv_next = sp.diff(expr, var, order + 1)
    lo, hi = min(center, eval_point), max(center, eval_point)
    grid = np.linspace(lo, hi, 1001) if hi > lo else np.array([center])
    d_vals = np.abs(safe_eval_real_1d(deriv_next, var, grid, y_clip=1e12, break_asymptotes=False))
    m_est = float(np.nanmax(d_vals)) if np.any(np.isfinite(d_vals)) else float("inf")
    lagrange_bound = m_est * (abs(eval_point - center) ** (order + 1)) / math.factorial(order + 1)
    exact_val = float(expr.subs(var, eval_point).evalf())
    approx_val = float(poly.subs(var, eval_point).evalf())
    actual_err = abs(exact_val - approx_val)
    return {
        "polynomial": poly,
        "next_derivative": deriv_next,
        "exact_value": exact_val,
        "approx_value": approx_val,
        "actual_error": actual_err,
        "lagrange_bound": lagrange_bound,
        "bound_holds": bool(actual_err <= lagrange_bound + 1e-12),
    }


def analyze_differentiation_1d(expr: sp.Expr, var: sp.Symbol) -> dict[str, Any]:
    """Compute f', f'', real critical points, and second-derivative extrema classification."""
    d1 = sp.simplify(sp.diff(expr, var))
    d2 = sp.simplify(sp.diff(d1, var))
    crits: list[dict[str, Any]] = []
    try:
        sols = sp.solve(sp.Eq(d1, 0), var)
        for pt in sols:
            if pt.is_real is False:
                continue
            second = sp.simplify(d2.subs(var, pt))
            if second.is_real:
                s_val = float(second.evalf())
                kind = "local_min" if s_val > 0 else ("local_max" if s_val < 0 else "inconclusive_or_inflection")
            else:
                kind = "symbolic"
            crits.append({"point": pt, "value": sp.simplify(expr.subs(var, pt)), "second_deriv": second, "type": kind})
    except Exception:
        crits = []
    return {"first_derivative": d1, "second_derivative": d2, "critical_points": crits}


def analyze_multivariable_scalar(expr: sp.Expr, vars_list: list[sp.Symbol]) -> dict[str, Any]:
    """Compute gradient, Hessian matrix, and Laplacian for scalar field f(x, y[, z])."""
    grad = sp.Matrix([sp.simplify(sp.diff(expr, v)) for v in vars_list])
    hess = sp.hessian(expr, vars_list)
    laplacian = sp.simplify(sum(sp.diff(expr, v, 2) for v in vars_list))
    return {"gradient": grad, "hessian": hess, "laplacian": laplacian}


def analyze_vector_field_3d(field: list[sp.Expr], coords: list[sp.Symbol]) -> dict[str, Any]:
    """Compute divergence and curl for a 3D vector field F = (Fx, Fy, Fz)."""
    fx, fy, fz = field
    x, y, z = coords
    div = sp.simplify(sp.diff(fx, x) + sp.diff(fy, y) + sp.diff(fz, z))
    curl = sp.Matrix([
        sp.simplify(sp.diff(fz, y) - sp.diff(fy, z)),
        sp.simplify(sp.diff(fx, z) - sp.diff(fz, x)),
        sp.simplify(sp.diff(fy, x) - sp.diff(fx, y)),
    ])
    return {"divergence": div, "curl": curl, "is_irrotational": curl == sp.zeros(3, 1), "is_solenoidal": div == 0}


def frenet_serret_invariants(r_vec: list[sp.Expr], t: sp.Symbol) -> dict[str, Any]:
    """Compute symbolic curvature kappa(t) and torsion tau(t) for a 3D space curve r(t)."""
    r = sp.Matrix(r_vec)
    rp = r.diff(t)
    rpp = rp.diff(t)
    rppp = rpp.diff(t)
    cross = rp.cross(rpp)
    kappa = sp.trigsimp(sp.simplify(cross.norm() / (rp.norm() ** 3)))
    tau = sp.trigsimp(sp.simplify(cross.dot(rppp) / (cross.norm() ** 2)))
    return {"velocity": rp, "acceleration": rpp, "curvature": kappa, "torsion": tau}
