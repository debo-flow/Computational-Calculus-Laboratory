from __future__ import annotations

import numpy as np
import sympy as sp
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from calculus.symbolic.safe_parser import safe_eval_real_1d
from numerical.scientific.stability import amplification_factor


def make_oo_figure(figsize: tuple[float, float] = (8.0, 4.5), dpi: int = 120) -> Figure:
    """Create a headless, leak-free Matplotlib Figure without touching pyplot state."""
    fig = Figure(figsize=figsize, dpi=dpi, facecolor="white")
    FigureCanvasAgg(fig)
    return fig


def make_oo_subplots(
    nrows: int = 1,
    ncols: int = 1,
    figsize: tuple[float, float] = (8.0, 5.0),
    dpi: int = 120,
    **kwargs,
):
    """Drop-in leak-free replacement for stateful pyplot subplots using Figure + FigureCanvasAgg."""
    fig = make_oo_figure(figsize=figsize, dpi=dpi)
    axes = fig.subplots(nrows=nrows, ncols=ncols, **kwargs)
    return fig, axes


def create_figure(figsize: tuple[float, float] = (8.0, 4.5), dpi: int = 140) -> tuple[Figure, object]:
    """Create a styled headless Figure and Axes without touching pyplot state."""
    fig = make_oo_figure(figsize=figsize, dpi=dpi)
    ax = fig.add_subplot(111)
    ax.grid(True, linestyle="--", alpha=0.3)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    return fig, ax


def plot_expression_1d(
    expr: sp.Expr,
    var: sp.Symbol,
    x_min: float = -5.0,
    x_max: float = 5.0,
    n_points: int = 1000,
    title: str = "",
    extra_curves: list[tuple[sp.Expr, str, str]] | None = None,
    highlight_point: tuple[float, float, str] | None = None,
) -> Figure:
    """Plot a 1D symbolic expression safely across constants, branch cuts, and poles."""
    xs = np.linspace(x_min, x_max, n_points)
    ys = safe_eval_real_1d(expr, var, xs)
    fig, ax = create_figure()
    ax.plot(xs, ys, color="#1A73E8", linewidth=2.2, label=f"$f({var.name}) = {sp.latex(expr)}$")
    for sub_expr, label, style in (extra_curves or []):
        sub_ys = safe_eval_real_1d(sub_expr, var, xs)
        ax.plot(xs, sub_ys, linestyle=style, linewidth=1.8, label=label)
    if highlight_point is not None:
        hx, hy, hlabel = highlight_point
        if np.isfinite(hy):
            ax.scatter([hx], [hy], color="#D93025", zorder=5, s=50, label=hlabel)
    ax.axhline(0, color="#666666", linewidth=0.7, alpha=0.5)
    ax.axvline(0, color="#666666", linewidth=0.7, alpha=0.5)
    ax.set_xlabel(var.name)
    ax.set_ylabel(f"f({var.name})")
    if title:
        ax.set_title(title)
    ax.legend(frameon=False)
    fig.tight_layout()
    return fig


def plot_ode_trajectory(ts: np.ndarray, ys: np.ndarray, title: str = "ODE Numerical Trajectory") -> Figure:
    """Plot single or multi-component ODE trajectories without pyplot state."""
    fig, ax = create_figure()
    if ys.ndim == 1:
        ax.plot(ts, ys, color="#1A73E8", linewidth=2.2, label="y(t)")
    else:
        for idx in range(ys.shape[0]):
            ax.plot(ts, ys[idx], linewidth=2.0, label=f"y_{idx}(t)")
    ax.set_xlabel("t")
    ax.set_ylabel("y(t)")
    ax.set_title(title)
    ax.legend(frameon=False)
    fig.tight_layout()
    return fig


def plot_stability_region(method: str = "rk4") -> Figure:
    """Plot the linear stability region |R(z)| <= 1 in the complex z-plane."""
    xr = np.linspace(-4.0, 2.0, 240)
    yi = np.linspace(-3.5, 3.5, 240)
    xx, yy = np.meshgrid(xr, yi)
    zz = xx + 1j * yy
    with np.errstate(all="ignore"):
        mag = np.abs(amplification_factor(method, zz))
    fig, ax = create_figure(figsize=(6.5, 5.5))
    ax.contourf(xx, yy, mag, levels=[0.0, 1.0], colors=["#AECBFA"], alpha=0.75)
    ax.contour(xx, yy, mag, levels=[1.0], colors=["#1A73E8"], linewidths=2.0)
    ax.axhline(0, color="#444444", linewidth=0.8)
    ax.axvline(0, color="#444444", linewidth=0.8)
    ax.set_xlabel("Re(z)")
    ax.set_ylabel("Im(z)")
    ax.set_title(f"Linear Stability Region |R(z)| <= 1 ({method.upper()})")
    fig.tight_layout()
    return fig
