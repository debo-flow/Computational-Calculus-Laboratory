from __future__ import annotations

import numpy as np
import sympy as sp

from benchmarks.benchmark_report import generate_benchmark_report
from calculus.symbolic.simplification import canonical_simplify
from calculus.symbolic.transformation import inverse_laplace_expr, laplace_transform_expr
from calculus.tensor_geometry.tensor_engine import TensorEngine
from calculus.variations.variation_engine import VariationEngine
from calculus.verification.verification_engine import VerificationEngine
from numerical.scientific.adaptive_methods import adaptive_simpson, solve_ode_adaptive
from numerical.scientific.approximation import chebyshev_interpolant
from numerical.scientific.convergence import empirical_convergence_order, richardson_extrapolation
from numerical.scientific.nonlinear_solvers import safeguarded_root
from numerical.scientific.quadrature import gauss_legendre
from numerical.scientific.stability import is_linearly_stable


def test_symbolic_and_tensor_and_variations_engines():
    s, t = sp.symbols("s t", positive=True)
    lap = laplace_transform_expr(sp.exp(-2 * t) * sp.sin(3 * t), t, s)
    assert sp.simplify(inverse_laplace_expr(lap["transform"], s, t) - sp.exp(-2 * t) * sp.sin(3 * t)) == 0
    assert canonical_simplify(sp.sin(t) ** 2 + sp.cos(t) ** 2) == 1

    a, th, ph = sp.symbols("a theta phi", positive=True)
    geom = TensorEngine().analyze_metric([th, ph], [[a**2, 0], [0, a**2 * sp.sin(th) ** 2]])
    assert geom.metric_compatible is True
    assert sp.simplify(geom.ricci_scalar - 2 / a**2) == 0

    x = sp.Symbol("x", real=True)
    y = sp.Function("y")(x)
    v_res = VariationEngine().analyze_functional(
        sp.Rational(1, 2) * sp.diff(y, x) ** 2 + y,
        y,
        x,
        dirichlet={sp.Integer(0): sp.Integer(0)},
        natural_points=[sp.Integer(1)],
    )
    assert sp.simplify(v_res["extremal_solution"].rhs - (x**2 / 2 - x)) == 0


def test_scientific_verification_and_benchmarks():
    assert abs(adaptive_simpson(np.sin, 0.0, np.pi) - 2.0) < 1e-10
    assert abs(gauss_legendre(lambda u: u**14, -1.0, 1.0, n_points=8) - 2.0 / 15.0) < 1e-12
    assert safeguarded_root(lambda u: np.cos(u) - u, 0.0, 1.0)["residual"] < 1e-11
    assert is_linearly_stable("euler", 0.25, -10.0)["stable"] is False
    assert is_linearly_stable("backward_euler", 0.25, -10.0)["stable"] is True

    def f_runge(u):
        return 1.0 / (1.0 + 25.0 * u**2)

    xs = np.linspace(-1.0, 1.0, 400)
    assert float(np.max(np.abs(chebyshev_interpolant(f_runge, 12)(xs) - f_runge(xs)))) < 0.1

    ord_res = empirical_convergence_order([0.1, 0.05, 0.025], [1e-2, 2.5e-3, 6.25e-4])
    assert abs(ord_res["fitted_order"] - 2.0) < 1e-6
    assert abs(richardson_extrapolation(0.1, 0.025, 2)) < 1e-12

    stiff_sol = solve_ode_adaptive(
        lambda t, y: np.array([-1000.0 * (y[0] - np.cos(t)) - np.sin(t)]), (0, 1), [1.0], stiff=True
    )
    assert stiff_sol.nfev < 200

    assert VerificationEngine().run_all_baselines()["all_passed"] is True
    assert len(generate_benchmark_report()["rows"]) >= 5
