from __future__ import annotations

import base64
import io
import platform
import sys
from typing import Any

import matplotlib
import numpy as np
import scipy
import sympy as sp
from matplotlib.figure import Figure

from benchmarks.benchmark_report import generate_benchmark_report
from calculus.core.hardened_engines import (
    analyze_differentiation_1d,
    analyze_multivariable_scalar,
    analyze_series_convergence,
    analyze_vector_field_3d,
    classify_discontinuity,
    frenet_serret_invariants,
    safe_definite_integral,
    taylor_with_lagrange_bound,
)
from calculus.symbolic.safe_parser import (
    safe_eval_real_1d,
    safe_parse_expression,
)
from calculus.tensor_geometry.tensor_engine import TensorEngine
from calculus.variations.variation_engine import VariationEngine
from calculus.verification.verification_engine import VerificationEngine
from numerical.scientific.adaptive_methods import solve_ode_adaptive
from numerical.scientific.approximation import chebyshev_interpolant
from numerical.scientific.stability import is_linearly_stable
from visualization.headless_plotting import (
    create_figure,
    plot_expression_1d,
    plot_ode_trajectory,
    plot_stability_region,
)


def _fig_to_data_uri(fig: Figure) -> str:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight")
    encoded = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


def handle_health() -> dict[str, Any]:
    return {
        "status": "ok",
        "app": "Computational Calculus Laboratory",
        "version": "3.0.0-cross-os",
        "platform": {
            "os": platform.system(),
            "release": platform.release(),
            "machine": platform.machine(),
            "python": sys.version.split()[0],
        },
        "packages": {
            "sympy": sp.__version__,
            "numpy": np.__version__,
            "scipy": scipy.__version__,
            "matplotlib": matplotlib.__version__,
        },
    }


def handle_limits(payload: dict[str, Any]) -> dict[str, Any]:
    expr_str = str(payload.get("expression", "sin(x)/x"))
    point_str = str(payload.get("point", "0"))
    x = sp.Symbol("x", real=True)
    expr = safe_parse_expression(expr_str, allowed_vars={"x"}, real_vars=True)
    pt = safe_parse_expression(point_str, allowed_vars=set(), real_vars=True)
    res = classify_discontinuity(expr, x, pt)
    lim = res["limit"]

    plot_uri = None
    if pt.is_real and pt.is_finite:
        p_val = float(pt.evalf())
        highlight = None
        if lim["exists"] and lim["value"] is not None and lim["value"].is_real and lim["value"].is_finite:
            highlight = (p_val, float(lim["value"].evalf()), f"Limit = {lim['value']}")
        fig = plot_expression_1d(
            expr,
            x,
            p_val - 5.0,
            p_val + 5.0,
            title=f"Behavior near x = {point_str}",
            highlight_point=highlight,
        )
        plot_uri = _fig_to_data_uri(fig)

    val_latex = sp.latex(lim["value"]) if lim["exists"] and lim["value"] is not None else r"\text{DNE}"
    return {
        "classification": res["classification"],
        "function_value": str(res["function_value"]) if res["function_value"] is not None else "Undefined",
        "left_limit": str(lim["left"]),
        "right_limit": str(lim["right"]),
        "two_sided_limit": str(lim["value"]) if lim["exists"] else "Does Not Exist",
        "exists": bool(lim["exists"]),
        "latex": rf"\lim_{{x \to {sp.latex(pt)}}} \left({sp.latex(expr)}\right) = {val_latex}",
        "plot": plot_uri,
    }


def handle_differentiation(payload: dict[str, Any]) -> dict[str, Any]:
    expr_str = str(payload.get("expression", "x^3 - 3*x"))
    x_min = float(payload.get("x_min", -4.0))
    x_max = float(payload.get("x_max", 4.0))
    if x_min >= x_max:
        raise ValueError("x_min must be strictly less than x_max.")

    x = sp.Symbol("x", real=True)
    expr = safe_parse_expression(expr_str, allowed_vars={"x"}, real_vars=True)
    res = analyze_differentiation_1d(expr, x)

    fig = plot_expression_1d(
        expr,
        x,
        x_min,
        x_max,
        title="Function f(x) and First Derivative f'(x)",
        extra_curves=[(res["first_derivative"], "f'(x)", "--")],
    )
    return {
        "first_derivative": str(res["first_derivative"]),
        "second_derivative": str(res["second_derivative"]),
        "latex_d1": rf"f'(x) = {sp.latex(res['first_derivative'])}",
        "latex_d2": rf"f''(x) = {sp.latex(res['second_derivative'])}",
        "critical_points": [
            {
                "x": str(c["point"]),
                "f_x": str(c["value"]),
                "f_dd_x": str(c["second_deriv"]),
                "type": c["type"],
            }
            for c in res["critical_points"]
        ],
        "plot": _fig_to_data_uri(fig),
    }


def handle_integration(payload: dict[str, Any]) -> dict[str, Any]:
    expr_str = str(payload.get("expression", "1/sqrt(x)"))
    a_str = str(payload.get("a", "0"))
    b_str = str(payload.get("b", "1"))
    cauchy_pv = bool(payload.get("cauchy_pv", False))

    x = sp.Symbol("x", real=True)
    expr = safe_parse_expression(expr_str, allowed_vars={"x"}, real_vars=True)
    a = safe_parse_expression(a_str, allowed_vars=set(), real_vars=True)
    b = safe_parse_expression(b_str, allowed_vars=set(), real_vars=True)
    res = safe_definite_integral(expr, x, a, b, cauchy_pv=cauchy_pv)

    plot_uri = None
    if a.is_finite and b.is_finite:
        a_f, b_f = float(a.evalf()), float(b.evalf())
        lo, hi = min(a_f, b_f), max(a_f, b_f)
        pad = max(0.5, 0.25 * (hi - lo))
        fig = plot_expression_1d(expr, x, lo - pad, hi + pad, title="Integrand Profile")
        ax = fig.axes[0]
        fill_xs = np.linspace(lo, hi, 400)
        fill_ys = safe_eval_real_1d(expr, x, fill_xs, y_clip=100.0)
        ax.fill_between(fill_xs, 0, fill_ys, where=np.isfinite(fill_ys), color="#1A73E8", alpha=0.18)
        plot_uri = _fig_to_data_uri(fig)

    num_val = None
    if res["convergent"] and getattr(res["value"], "is_real", False):
        try:
            num_val = float(res["value"].evalf())
        except Exception:
            num_val = None

    return {
        "convergent": bool(res["convergent"]),
        "value": str(res["value"]),
        "numerical": num_val,
        "cauchy_principal_value": bool(res["cauchy_principal_value"]),
        "interior_singularities": [str(s) for s in res["interior_singularities"]],
        "latex": rf"\int_{{{sp.latex(a)}}}^{{{sp.latex(b)}}} {sp.latex(expr)}\,dx = {sp.latex(res['value'])}",
        "plot": plot_uri,
    }


def handle_taylor(payload: dict[str, Any]) -> dict[str, Any]:
    expr_str = str(payload.get("expression", "sin(x)"))
    center = float(payload.get("center", 0.0))
    order = int(payload.get("order", 5))
    eval_pt = float(payload.get("eval_point", 0.5))
    if order < 1 or order > 15:
        raise ValueError("Taylor order must be between 1 and 15.")

    x = sp.Symbol("x", real=True)
    expr = safe_parse_expression(expr_str, allowed_vars={"x"}, real_vars=True)
    res = taylor_with_lagrange_bound(expr, x, center, order, eval_pt)

    fig = plot_expression_1d(
        expr,
        x,
        center - 4.0,
        center + 4.0,
        title=f"f(x) vs Taylor Polynomial T_{order}(x)",
        extra_curves=[(res["polynomial"], f"T_{order}(x)", "--")],
        highlight_point=(eval_pt, res["exact_value"], f"x = {eval_pt}"),
    )
    return {
        "polynomial": str(res["polynomial"]),
        "latex": rf"T_{{{order}}}(x) = {sp.latex(res['polynomial'])}",
        "exact_value": res["exact_value"],
        "approx_value": res["approx_value"],
        "actual_error": res["actual_error"],
        "lagrange_bound": res["lagrange_bound"],
        "bound_holds": bool(res["bound_holds"]),
        "plot": _fig_to_data_uri(fig),
    }


def handle_series(payload: dict[str, Any]) -> dict[str, Any]:
    term_str = str(payload.get("term", "(-1)^(n+1)/n"))
    start_n = int(payload.get("start", 1))
    if start_n < 0 or start_n > 50:
        raise ValueError("Starting index must be in [0, 50].")

    n = sp.Symbol("n", integer=True, positive=True)
    term = safe_parse_expression(term_str, allowed_vars={"n"}, symbol_overrides={"n": n})
    res = analyze_series_convergence(term, n, start=start_n)

    # Compute partial sums for visualization
    ks = list(range(start_n, start_n + 40))
    partial_sums: list[float] = []
    running = 0.0
    for k in ks:
        try:
            v = float(term.subs(n, k).evalf())
            if not np.isfinite(v):
                break
            running += v
            partial_sums.append(running)
        except Exception:
            break

    plot_uri = None
    if len(partial_sums) >= 2:
        fig, ax = create_figure()
        ax.plot(
            ks[: len(partial_sums)], partial_sums, marker="o",
            markersize=3.5, color="#1A73E8", linewidth=1.8, label="Partial Sum $S_N$",
        )
        ax.set_xlabel("N")
        ax.set_ylabel("$S_N$")
        ax.set_title("Partial Sums Trajectory")
        ax.legend(frameon=False)
        fig.tight_layout()
        plot_uri = _fig_to_data_uri(fig)

    return {
        "classification": res["classification"],
        "convergent": res["convergent"],
        "absolutely_convergent": res["absolutely_convergent"],
        "method": res["method"],
        "nth_term_limit": str(res["nth_term_limit"]),
        "latex": rf"\sum_{{n={start_n}}}^{{\infty}} \left({sp.latex(term)}\right)",
        "plot": plot_uri,
    }


def handle_multivariable(payload: dict[str, Any]) -> dict[str, Any]:
    mode = str(payload.get("mode", "scalar"))
    if mode == "scalar":
        expr_str = str(payload.get("expression", "x^2*y + sin(y)"))
        x, y = sp.symbols("x y", real=True)
        expr = safe_parse_expression(expr_str, allowed_vars={"x", "y"}, real_vars=True)
        res = analyze_multivariable_scalar(expr, [x, y])
        return {
            "mode": "scalar",
            "gradient": [str(g) for g in res["gradient"]],
            "laplacian": str(res["laplacian"]),
            "latex_grad": rf"\nabla f = {sp.latex(res['gradient'])}",
            "latex_hessian": rf"H_f = {sp.latex(res['hessian'])}",
            "latex_laplacian": rf"\nabla^2 f = {sp.latex(res['laplacian'])}",
        }
    if mode == "vector":
        fx_s = str(payload.get("fx", "-y"))
        fy_s = str(payload.get("fy", "x"))
        fz_s = str(payload.get("fz", "z^2"))
        x, y, z = sp.symbols("x y z", real=True)
        field = [
            safe_parse_expression(s, allowed_vars={"x", "y", "z"}, real_vars=True)
            for s in (fx_s, fy_s, fz_s)
        ]
        res = analyze_vector_field_3d(field, [x, y, z])
        return {
            "mode": "vector",
            "divergence": str(res["divergence"]),
            "curl": [str(c) for c in res["curl"]],
            "is_irrotational": bool(res["is_irrotational"]),
            "is_solenoidal": bool(res["is_solenoidal"]),
            "latex_div": rf"\nabla \cdot \mathbf{{F}} = {sp.latex(res['divergence'])}",
            "latex_curl": rf"\nabla \times \mathbf{{F}} = {sp.latex(res['curl'])}",
        }
    if mode == "frenet":
        rx_s = str(payload.get("rx", "cos(t)"))
        ry_s = str(payload.get("ry", "sin(t)"))
        rz_s = str(payload.get("rz", "t"))
        t = sp.Symbol("t", real=True)
        curve = [safe_parse_expression(s, allowed_vars={"t"}, real_vars=True) for s in (rx_s, ry_s, rz_s)]
        res = frenet_serret_invariants(curve, t)
        return {
            "mode": "frenet",
            "curvature": str(res["curvature"]),
            "torsion": str(res["torsion"]),
            "latex_curvature": rf"\kappa(t) = {sp.latex(res['curvature'])}",
            "latex_torsion": rf"\tau(t) = {sp.latex(res['torsion'])}",
        }
    raise ValueError(f"Unsupported multivariable mode: {mode!r}")


def handle_ode(payload: dict[str, Any]) -> dict[str, Any]:
    mode = str(payload.get("mode", "stiff_benchmark"))
    stiff = bool(payload.get("stiff", True))

    if mode == "stiff_benchmark":
        lam = float(payload.get("lambda", 200.0))
        if lam <= 0 or lam > 10000:
            raise ValueError("Stiffness lambda must be in (0, 10000].")

        def stiff_rhs(t, y):
            return np.array([-lam * (y[0] - np.cos(t)) - np.sin(t)])

        sol = solve_ode_adaptive(stiff_rhs, (0.0, 2.0), [1.0], stiff=stiff)
        err = float(abs(sol.y[0, -1] - np.cos(2.0)))
        solver_name = "Radau" if stiff else "RK45"
        fig = plot_ode_trajectory(sol.t, sol.y[0], title=f"Stiff ODE (lambda={lam:.0f}, {solver_name})")
        return {
            "solver": "Radau" if stiff else "RK45",
            "nfev": int(sol.nfev),
            "steps": int(len(sol.t)),
            "terminal_value": float(sol.y[0, -1]),
            "terminal_error": err,
            "latex": rf"y' = -{lam:g}(y - \cos t) - \sin t,\quad y(0) = 1",
            "plot": _fig_to_data_uri(fig),
        }

    # Custom 1st-order IVP: y' = f(t, y)
    rhs_str = str(payload.get("rhs", "-2*y + sin(t)"))
    y0 = float(payload.get("y0", 1.0))
    t0 = float(payload.get("t0", 0.0))
    t1 = float(payload.get("t1", 5.0))
    if t0 >= t1 or (t1 - t0) > 100:
        raise ValueError("Time span must satisfy 0 < t1 - t0 <= 100.")

    t_sym, y_sym = sp.symbols("t y", real=True)
    rhs_expr = safe_parse_expression(rhs_str, allowed_vars={"t", "y"}, real_vars=True)
    rhs_fn = sp.lambdify((t_sym, y_sym), rhs_expr, modules=["numpy"])

    def custom_rhs(t_val, y_vec):
        return np.array([float(rhs_fn(t_val, y_vec[0]))], dtype=float)

    sol = solve_ode_adaptive(custom_rhs, (t0, t1), [y0], stiff=stiff)
    fig = plot_ode_trajectory(sol.t, sol.y[0], title=f"IVP Solution ({'Radau' if stiff else 'RK45'})")
    return {
        "solver": "Radau" if stiff else "RK45",
        "nfev": int(sol.nfev),
        "steps": int(len(sol.t)),
        "terminal_value": float(sol.y[0, -1]),
        "terminal_error": None,
        "latex": rf"\frac{{dy}}{{dt}} = {sp.latex(rhs_expr)},\quad y({t0:g}) = {y0:g}",
        "plot": _fig_to_data_uri(fig),
    }


def handle_tensor(payload: dict[str, Any]) -> dict[str, Any]:
    preset = str(payload.get("preset", "sphere"))
    engine = TensorEngine()
    if preset == "sphere":
        a, th, ph = sp.symbols("a theta phi", positive=True)
        res = engine.analyze_metric([th, ph], [[a**2, 0], [0, a**2 * sp.sin(th) ** 2]])
        name = "2-Sphere (S^2)"
    elif preset == "polar":
        r, th = sp.symbols("r theta", positive=True)
        res = engine.analyze_metric([r, th], [[1, 0], [0, r**2]])
        name = "Polar Euclidean Plane (R^2)"
    elif preset == "poincare":
        x, y = sp.symbols("x y", positive=True)
        res = engine.analyze_metric([x, y], [[1 / y**2, 0], [0, 1 / y**2]])
        name = "Poincare Hyperbolic Half-Plane (H^2)"
    else:
        raise ValueError(f"Unknown metric preset: {preset!r}")

    return {
        "name": name,
        "metric_compatible": bool(res.metric_compatible),
        "ricci_scalar": str(res.ricci_scalar),
        "kretschmann_scalar": str(res.kretschmann_scalar),
        "latex_metric": rf"g_{{\mu\nu}} = {sp.latex(res.metric)}",
        "latex_ricci": rf"R_{{\mu\nu}} = {sp.latex(res.ricci_tensor)}",
        "latex_invariants": rf"R = {sp.latex(res.ricci_scalar)}, \quad K = {sp.latex(res.kretschmann_scalar)}",
    }


def handle_variations(payload: dict[str, Any]) -> dict[str, Any]:
    preset = str(payload.get("preset", "natural_bvp"))
    x = sp.Symbol("x", real=True)
    y = sp.Function("y")(x)
    yp = sp.diff(y, x)
    v_eng = VariationEngine()

    if preset == "natural_bvp":
        lagrangian = sp.Rational(1, 2) * yp**2 + y
        res = v_eng.analyze_functional(
            lagrangian, y, x, dirichlet={sp.Integer(0): sp.Integer(0)}, natural_points=[sp.Integer(1)]
        )
        desc = "Mixed Dirichlet y(0)=0 & Natural BC at x=1"
    elif preset == "geodesic":
        lagrangian = sp.sqrt(1 + yp**2)
        res = v_eng.analyze_functional(
            lagrangian, y, x, dirichlet={sp.Integer(0): sp.Integer(0), sp.Integer(1): sp.Integer(1)}
        )
        desc = "Shortest Path Geodesic on R^2"
    elif preset == "harmonic":
        lagrangian = sp.Rational(1, 2) * yp**2 - sp.Rational(1, 2) * y**2
        res = v_eng.analyze_functional(
            lagrangian, y, x, dirichlet={sp.Integer(0): sp.Integer(0)}
        )
        desc = "Harmonic Oscillator Action"
    else:
        raise ValueError(f"Unknown variational preset: {preset!r}")

    return {
        "description": desc,
        "latex_lagrangian": rf"L(x, y, y') = {sp.latex(lagrangian)}",
        "latex_el": sp.latex(res["euler_lagrange"]),
        "latex_beltrami": (
            sp.latex(res["beltrami_first_integral"]) if res["beltrami_first_integral"] is not None else None
        ),
        "latex_solution": sp.latex(res["extremal_solution"]) if res["extremal_solution"] is not None else None,
    }


def handle_numerical(payload: dict[str, Any]) -> dict[str, Any]:
    mode = str(payload.get("mode", "chebyshev"))
    if mode == "chebyshev":
        deg = int(payload.get("degree", 12))
        if deg < 2 or deg > 24:
            raise ValueError("Polynomial degree must be between 2 and 24.")

        def f_runge(u):
            return 1.0 / (1.0 + 25.0 * u**2)

        xs = np.linspace(-1.0, 1.0, 400)
        x_unif = np.linspace(-1.0, 1.0, deg + 1)
        p_unif = np.poly1d(np.polyfit(x_unif, f_runge(x_unif), deg))
        p_cheb = chebyshev_interpolant(f_runge, deg)
        err_unif = float(np.max(np.abs(p_unif(xs) - f_runge(xs))))
        err_cheb = float(np.max(np.abs(p_cheb(xs) - f_runge(xs))))

        fig, ax = create_figure()
        ax.plot(xs, f_runge(xs), color="#111111", linewidth=2.2, label="Runge f(x) = 1/(1+25x^2)")
        ax.plot(xs, p_unif(xs), "--", color="#D93025", linewidth=1.6, label=f"Uniform (err={err_unif:.3f})")
        ax.plot(xs, p_cheb(xs), "-", color="#1A73E8", linewidth=2.0, label=f"Chebyshev (err={err_cheb:.3f})")
        ax.set_ylim(-0.5, 1.5)
        ax.set_title(f"Runge Phenomenon Comparison (Degree {deg})")
        ax.legend(frameon=False)
        fig.tight_layout()
        return {
            "mode": "chebyshev",
            "degree": deg,
            "uniform_max_error": err_unif,
            "chebyshev_max_error": err_cheb,
            "improvement_factor": round(err_unif / max(err_cheb, 1e-12), 2),
            "plot": _fig_to_data_uri(fig),
        }

    method = str(payload.get("method", "rk4"))
    h = float(payload.get("h", 0.25))
    lam = float(payload.get("lambda", -10.0))
    chk = is_linearly_stable(method, h=h, lam=lam)
    fig = plot_stability_region(method)
    return {
        "mode": "stability",
        "method": method,
        "z": float(np.real(chk["z"])),
        "amplification": chk["amplification"],
        "stable": bool(chk["stable"]),
        "plot": _fig_to_data_uri(fig),
    }


def handle_verification() -> dict[str, Any]:
    v_res = VerificationEngine().run_all_baselines()
    bench = generate_benchmark_report()
    return {
        "all_passed": bool(v_res["all_passed"]),
        "baselines": v_res["results"],
        "benchmarks": bench["rows"],
    }


API_ROUTES = {
    "/api/limits": handle_limits,
    "/api/differentiation": handle_differentiation,
    "/api/integration": handle_integration,
    "/api/taylor": handle_taylor,
    "/api/series": handle_series,
    "/api/multivariable": handle_multivariable,
    "/api/ode": handle_ode,
    "/api/tensor": handle_tensor,
    "/api/variations": handle_variations,
    "/api/numerical": handle_numerical,
}
