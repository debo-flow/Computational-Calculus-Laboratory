from __future__ import annotations

import numpy as np


def amplification_factor(method: str, z: complex | np.ndarray) -> complex | np.ndarray:
    """Evaluate Dahlquist test-equation (y' = lambda y, z = h*lambda) amplification factor R(z)."""
    m = method.lower()
    if m == "euler":
        return 1 + z
    if m == "backward_euler":
        return 1 / (1 - z)
    if m == "trapezoidal":
        return (1 + 0.5 * z) / (1 - 0.5 * z)
    if m == "rk4":
        return 1 + z + z**2 / 2 + z**3 / 6 + z**4 / 24
    raise ValueError(f"Unsupported stability method: {method!r}")


def is_linearly_stable(method: str, h: float, lam: complex) -> dict:
    """Check |R(h * lam)| <= 1 stability criterion."""
    z = h * lam
    amp = abs(amplification_factor(method, z))
    return {"method": method, "z": z, "amplification": float(amp), "stable": bool(amp <= 1.0 + 1e-12)}
