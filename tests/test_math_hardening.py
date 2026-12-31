from __future__ import annotations

import sympy as sp

from calculus.core.hardened_engines import (
    analyze_series_convergence,
    classify_discontinuity,
    frenet_serret_invariants,
    safe_definite_integral,
    taylor_with_lagrange_bound,
)


def test_two_sided_limits_and_discontinuity_classification():
    x = sp.Symbol("x", real=True)
    assert classify_discontinuity(sp.sin(x) / x, x, 0)["classification"] == "removable"
    assert classify_discontinuity(sp.Abs(x) / x, x, 0)["classification"] == "jump"
    assert classify_discontinuity(1 / x, x, 0)["classification"] == "infinite"
    assert classify_discontinuity(sp.sin(1 / x), x, 0)["classification"] == "essential_oscillatory"


def test_improper_integrals_and_cauchy_pv():
    x = sp.Symbol("x", real=True)
    assert safe_definite_integral(1 / x**2, x, -1, 1)["convergent"] is False
    pv = safe_definite_integral(1 / x, x, -1, 1, cauchy_pv=True)
    assert pv["convergent"] is True and pv["value"] == 0
    assert safe_definite_integral(1 / sp.sqrt(x), x, 0, 1)["value"] == 2


def test_series_conditional_and_periodic_fallback():
    n = sp.Symbol("n", integer=True, positive=True)
    assert analyze_series_convergence((-1) ** (n + 1) / n, n)["classification"] == "conditionally_convergent"
    periodic = analyze_series_convergence(sp.sin(n) / n, n)
    assert periodic["classification"] in ("inconclusive_periodic_or_dirichlet", "conditionally_convergent")


def test_taylor_lagrange_bound_and_helix_frenet():
    x = sp.Symbol("x", real=True)
    res = taylor_with_lagrange_bound(sp.sin(x), x, 0.0, 5, 0.5)
    assert res["bound_holds"] is True

    a, b = sp.symbols("a b", positive=True)
    t = sp.Symbol("t", real=True)
    inv = frenet_serret_invariants([a * sp.cos(t), a * sp.sin(t), b * t], t)
    assert sp.simplify(inv["curvature"] - a / (a**2 + b**2)) == 0
    assert sp.simplify(inv["torsion"] - b / (a**2 + b**2)) == 0
