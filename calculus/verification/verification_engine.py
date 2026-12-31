from __future__ import annotations

from calculus.verification.convergence_verification import verify_convergence_order
from calculus.verification.identity_verification import verify_identity
from calculus.verification.regression import run_regression_baselines


class VerificationEngine:
    """Top-level facade uniting symbolic, numerical, convergence, and regression verification."""

    verify_identity = staticmethod(verify_identity)
    verify_convergence_order = staticmethod(verify_convergence_order)

    def run_all_baselines(self) -> dict:
        rows = run_regression_baselines()
        return {"all_passed": all(r["passed"] for r in rows), "results": rows}
