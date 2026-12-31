from __future__ import annotations

from numerical.scientific.convergence import empirical_convergence_order


def verify_convergence_order(
    step_sizes: list[float],
    errors: list[float],
    expected_order: float,
    tol: float = 0.2,
) -> dict:
    """Assert empirical solver convergence order matches theoretical order within tolerance."""
    res = empirical_convergence_order(step_sizes, errors)
    passed = abs(res["fitted_order"] - expected_order) <= tol
    return {**res, "expected_order": expected_order, "passed": passed}
