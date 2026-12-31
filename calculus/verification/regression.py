from __future__ import annotations

import sympy as sp

from calculus.verification.identity_verification import verify_identity


def run_regression_baselines() -> list[dict]:
    """Run canonical calculus regression baselines guarding against symbolic/numerical regressions."""
    x = sp.Symbol("x", real=True)
    cases = [
        ("pythagorean_trig", sp.sin(x) ** 2 + sp.cos(x) ** 2, sp.Integer(1), True),
        ("abs_sqrt_true", sp.sqrt(x**2), sp.Abs(x), True),
        ("abs_sqrt_trap_false", sp.sqrt(x**2), x, False),
        ("ftc_poly_trig", sp.diff(sp.integrate(x**2 * sp.cos(x), x), x), x**2 * sp.cos(x), True),
    ]
    results = []
    for name, lhs, rhs, expected in cases:
        chk = verify_identity(lhs, rhs, x)
        results.append({
            "name": name,
            "expected": expected,
            "actual": chk["verified"],
            "passed": chk["verified"] == expected,
            "max_err": chk["numeric_max_err"],
        })
    return results
