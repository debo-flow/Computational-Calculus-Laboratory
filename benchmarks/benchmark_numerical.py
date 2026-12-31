from __future__ import annotations

import time

import numpy as np

from numerical.scientific.adaptive_methods import solve_ode_adaptive
from numerical.scientific.approximation import chebyshev_interpolant


def run_numerical_benchmarks() -> list[dict]:
    """Benchmark stiff ODE integration (RK45 vs Radau) and Chebyshev interpolation."""
    def stiff_rhs(t, y):
        return np.array([-1000.0 * (y[0] - np.cos(t)) - np.sin(t)])

    t0 = time.perf_counter()
    sol_rk45 = solve_ode_adaptive(stiff_rhs, (0.0, 1.0), [1.0], stiff=False)
    rk45_ms = (time.perf_counter() - t0) * 1000.0

    t0 = time.perf_counter()
    sol_radau = solve_ode_adaptive(stiff_rhs, (0.0, 1.0), [1.0], stiff=True)
    radau_ms = (time.perf_counter() - t0) * 1000.0

    def f_runge(u):
        return 1.0 / (1.0 + 25.0 * u**2)

    t0 = time.perf_counter()
    poly_c = chebyshev_interpolant(f_runge, degree=12)
    grid = np.linspace(-1.0, 1.0, 500)
    err_c = float(np.max(np.abs(poly_c(grid) - f_runge(grid))))
    cheb_ms = (time.perf_counter() - t0) * 1000.0

    return [
        {"suite": "numerical", "case": "stiff_ode_rk45", "elapsed_ms": round(rk45_ms, 3), "metric": f"nfev={sol_rk45.nfev}"},
        {"suite": "numerical", "case": "stiff_ode_radau", "elapsed_ms": round(radau_ms, 3), "metric": f"nfev={sol_radau.nfev}"},
        {"suite": "numerical", "case": "chebyshev_runge_deg12", "elapsed_ms": round(cheb_ms, 3), "metric": f"max_err={err_c:.4f}"},
    ]
