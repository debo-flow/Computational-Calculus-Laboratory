from __future__ import annotations

import sympy as sp


def build_boundary_ics(
    y_func: sp.Function,
    x: sp.Symbol,
    dl_dyp: sp.Expr,
    dirichlet: dict[sp.Expr, sp.Expr] | None = None,
    natural_points: list[sp.Expr] | None = None,
) -> dict:
    """Construct SymPy dsolve initial/boundary conditions for Dirichlet and Natural BCs."""
    ics: dict = {}
    for pt, val in (dirichlet or {}).items():
        ics[y_func.subs(x, pt)] = val
    for pt in (natural_points or []):
        yp = sp.diff(y_func, x)
        sols = sp.solve(sp.Eq(dl_dyp, 0), yp)
        if sols:
            ics[yp.subs(x, pt)] = sols[0].subs(x, pt)
    return ics
