from __future__ import annotations

import sympy as sp


def canonical_simplify(expr: sp.Expr, strategy: str = "auto") -> sp.Expr:
    """Apply deterministic symbolic simplification with trig-expansion awareness."""
    if strategy == "trig":
        return sp.trigsimp(sp.expand_trig(expr))
    if strategy == "rational":
        return sp.cancel(sp.together(expr))
    if strategy == "radical":
        return sp.radsimp(sp.powsimp(expr, combine="all"))
    if strategy == "log":
        return sp.logcombine(sp.expand_log(expr, force=False), force=False)

    candidates = [
        expr,
        sp.simplify(expr),
        sp.trigsimp(sp.expand_trig(expr)),
        sp.cancel(sp.together(expr)),
    ]
    return min(candidates, key=sp.count_ops)


simplify_expression = canonical_simplify
