from __future__ import annotations

import numpy as np


def empirical_convergence_order(step_sizes: list[float], errors: list[float]) -> dict:
    """Estimate empirical order p from log(e_i / e_{i+1}) / log(h_i / h_{i+1})."""
    hs = np.asarray(step_sizes, dtype=float)
    es = np.asarray(errors, dtype=float)
    if hs.size < 2 or np.any(hs <= 0) or np.any(es <= 0):
        raise ValueError("Provide at least 2 positive step sizes and positive errors.")
    local_orders = np.log(es[:-1] / es[1:]) / np.log(hs[:-1] / hs[1:])
    slope, _ = np.polyfit(np.log(hs), np.log(es), 1)
    return {"local_orders": local_orders.tolist(), "fitted_order": float(slope)}


def richardson_extrapolation(val_h: float, val_h2: float, order_p: int = 2) -> float:
    """Eliminate leading O(h^p) error term via Richardson extrapolation."""
    factor = 2**order_p
    return (factor * val_h2 - val_h) / (factor - 1)
