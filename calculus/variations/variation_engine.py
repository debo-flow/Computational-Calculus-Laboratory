from __future__ import annotations

import sympy as sp

from calculus.variations.boundary_conditions import build_boundary_ics


class VariationEngine:
    """Unified Euler-Lagrange, Beltrami identity, and variational BVP solver."""

    def analyze_functional(
        self,
        lagrangian: sp.Expr,
        y_func: sp.Function,
        x: sp.Symbol,
        dirichlet: dict[sp.Expr, sp.Expr] | None = None,
        natural_points: list[sp.Expr] | None = None,
    ) -> dict:
        yp = sp.diff(y_func, x)
        y_tmp, yp_tmp = sp.Symbol("_y_tmp"), sp.Symbol("_yp_tmp")
        l_sub = lagrangian.subs({yp: yp_tmp, y_func: y_tmp})

        dl_dy = sp.diff(l_sub, y_tmp).subs({yp_tmp: yp, y_tmp: y_func})
        dl_dyp = sp.diff(l_sub, yp_tmp).subs({yp_tmp: yp, y_tmp: y_func})
        euler_lagrange = sp.simplify(dl_dy - sp.diff(dl_dyp, x))

        beltrami = None
        if sp.diff(l_sub, x) == 0:
            beltrami = sp.simplify(lagrangian - yp * dl_dyp)

        solution = None
        try:
            ics = build_boundary_ics(y_func, x, dl_dyp, dirichlet, natural_points)
            solution = sp.dsolve(sp.Eq(euler_lagrange, 0), y_func, ics=ics or None)
        except Exception:
            solution = None

        return {
            "dL_dy": dl_dy,
            "dL_dyp": dl_dyp,
            "euler_lagrange": sp.Eq(euler_lagrange, 0),
            "beltrami_first_integral": beltrami,
            "extremal_solution": solution,
        }
