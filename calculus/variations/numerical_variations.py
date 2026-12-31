import numpy as np
from scipy.optimize import minimize
import sympy as sp
from .functional import Functional


def numerical_functional_optimization(
    functional: Functional, a: float, b: float, A: float, B: float, N: int = 51
) -> dict:
    """
    Direct Discretization Method for Functional Optimization.
    Minimizes the midpoint-discretized integral J[y_i] subject to fixed boundary conditions.
    """
    n_pts = N if N % 2 == 1 else N + 1
    x_vals = np.linspace(a, b, n_pts)
    dx = x_vals[1] - x_vals[0]
    x_mid = 0.5 * (x_vals[:-1] + x_vals[1:])

    sy, syp = sp.symbols("_vy _vyp")
    expr_sub = functional.integrand.subs({functional.yp: syp, functional.y: sy})
    f_lam = sp.lambdify((functional.x, sy, syp), expr_sub, modules=["numpy"])

    def objective(y_inner):
        y_full = np.concatenate(([A], y_inner, [B]))
        y_mid = 0.5 * (y_full[:-1] + y_full[1:])
        yp_mid = np.diff(y_full) / dx
        try:
            with np.errstate(all="ignore"):
                integrand_vals = np.asarray(f_lam(x_mid, y_mid, yp_mid), dtype=float)
            if not np.all(np.isfinite(integrand_vals)):
                return 1e9
            return float(np.sum(integrand_vals) * dx)
        except Exception:
            return 1e9

    y_guess = np.linspace(A, B, n_pts)[1:-1]
    res = minimize(objective, y_guess, method="BFGS")

    if res.success:
        y_opt = np.concatenate(([A], res.x, [B]))
        return {
            "Status": "Converged",
            "J_min": float(res.fun),
            "x": x_vals,
            "y": y_opt,
            "Iterations": int(res.nit),
        }
    return {"Status": "Failed", "Message": res.message}
