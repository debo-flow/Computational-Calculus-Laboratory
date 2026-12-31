from __future__ import annotations

import time

import numpy as np
import sympy as sp

from calculus.symbolic.safe_parser import compile_vectorized_1d, safe_parse_expression


def run_symbolic_benchmarks(repeats: int = 25) -> list[dict]:
    """Benchmark AST safe parsing and cached vs uncached vectorized evaluation."""
    expr = safe_parse_expression("sin(x^2)*exp(-x^2/10) + cos(3*x)/(1 + x^2)", allowed_vars={"x"}, real_vars=True)
    x = sp.Symbol("x", real=True)
    grid = np.linspace(-5.0, 5.0, 1000)

    t0 = time.perf_counter()
    for _ in range(repeats):
        fn = sp.lambdify(x, expr, "numpy")
        _ = fn(grid)
    uncached_ms = (time.perf_counter() - t0) * 1000.0

    compile_vectorized_1d.cache_clear()
    _ = compile_vectorized_1d(expr, "x")(grid)
    t0 = time.perf_counter()
    for _ in range(repeats):
        _ = compile_vectorized_1d(expr, "x")(grid)
    cached_ms = (time.perf_counter() - t0) * 1000.0

    return [
        {"suite": "symbolic", "case": "uncached_lambdify", "elapsed_ms": round(uncached_ms, 3), "metric": f"{repeats}x1000 pts"},
        {"suite": "symbolic", "case": "cached_lambdify", "elapsed_ms": round(cached_ms, 3), "metric": f"{uncached_ms / max(cached_ms, 1e-6):.1f}x speedup"},
    ]
