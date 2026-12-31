from __future__ import annotations

import io
import time

import sympy as sp

from calculus.symbolic.safe_parser import safe_parse_expression
from visualization.headless_plotting import plot_expression_1d


def run_visualization_benchmarks() -> list[dict]:
    """Benchmark leak-free headless Figure PNG rendering latency."""
    x = sp.Symbol("x", real=True)
    expr = safe_parse_expression("tan(x) / (1 + x^2)", allowed_vars={"x"}, real_vars=True)
    t0 = time.perf_counter()
    fig = plot_expression_1d(expr, x, -4.0, 4.0, title="Singularity-Safe Benchmark")
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight")
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    return [
        {"suite": "visualization", "case": "headless_oo_png_render", "elapsed_ms": round(elapsed_ms, 3), "metric": f"{len(buf.getvalue())} bytes"}
    ]
