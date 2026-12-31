from __future__ import annotations

import io

import matplotlib.pyplot as plt
import pytest
import sympy as sp

from calculus.symbolic.safe_parser import safe_parse_expression
from visualization.headless_plotting import plot_expression_1d, plot_stability_region


@pytest.mark.parametrize("expr_str", ["5", "1/x", "tan(x)", "sqrt(x)", "sin(1/x)", "x^(1/3)"])
def test_headless_plot_handles_edge_cases_without_pyplot_leaks(expr_str):
    before = len(plt.get_fignums())
    expr = safe_parse_expression(expr_str, allowed_vars={"x"}, real_vars=True)
    fig = plot_expression_1d(expr, sp.Symbol("x", real=True), -3.0, 3.0)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight")
    assert len(buf.getvalue()) > 1000
    assert len(plt.get_fignums()) == before


def test_stability_region_plot_without_pyplot_leaks():
    before = len(plt.get_fignums())
    fig = plot_stability_region("rk4")
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight")
    assert len(buf.getvalue()) > 1000
    assert len(plt.get_fignums()) == before
