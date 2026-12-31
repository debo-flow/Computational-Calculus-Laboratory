from __future__ import annotations

import sympy as sp


def covariant_derivative_contravariant_vector(
    coords: list[sp.Symbol],
    christoffel: list[list[list[sp.Expr]]],
    vector: list[sp.Expr],
) -> sp.Matrix:
    """Compute nabla_mu V^nu = d_mu V^nu + Gamma^nu_{mu lam} V^lam."""
    n = len(coords)
    return sp.Matrix(
        n,
        n,
        lambda mu, nu: sp.trigsimp(
            sp.expand_trig(
                sp.diff(vector[nu], coords[mu])
                + sum(christoffel[nu][mu][lam] * vector[lam] for lam in range(n))
            )
        ),
    )


def covariant_derivative_covector(
    coords: list[sp.Symbol],
    christoffel: list[list[list[sp.Expr]]],
    covector: list[sp.Expr],
) -> sp.Matrix:
    """Compute nabla_mu omega_nu = d_mu omega_nu - Gamma^lam_{mu nu} omega_lam."""
    n = len(coords)
    return sp.Matrix(
        n,
        n,
        lambda mu, nu: sp.trigsimp(
            sp.expand_trig(
                sp.diff(covector[nu], coords[mu])
                - sum(christoffel[lam][mu][nu] * covector[lam] for lam in range(n))
            )
        ),
    )


def verify_metric_compatibility(
    coords: list[sp.Symbol],
    metric: sp.Matrix,
    christoffel: list[list[list[sp.Expr]]],
) -> bool:
    """Verify Levi-Civita metric compatibility nabla_lam g_{mu nu} == 0."""
    n = len(coords)
    for lam in range(n):
        for mu in range(n):
            for nu in range(mu, n):
                residual = sp.diff(metric[mu, nu], coords[lam]) - sum(
                    christoffel[rho][lam][mu] * metric[rho, nu]
                    + christoffel[rho][lam][nu] * metric[mu, rho]
                    for rho in range(n)
                )
                if sp.trigsimp(sp.expand_trig(sp.simplify(residual))) != 0:
                    return False
    return True
