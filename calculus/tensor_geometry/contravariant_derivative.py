from __future__ import annotations

import sympy as sp

from calculus.tensor_geometry.covariant_derivative import covariant_derivative_contravariant_vector


def contravariant_derivative_vector(
    coords: list[sp.Symbol],
    g_inv: sp.Matrix,
    christoffel: list[list[list[sp.Expr]]],
    vector: list[sp.Expr],
) -> sp.Matrix:
    """Compute raised-index derivative nabla^alpha V^nu = g^{alpha mu} nabla_mu V^nu."""
    n = len(coords)
    cov = covariant_derivative_contravariant_vector(coords, christoffel, vector)
    return sp.Matrix(
        n,
        n,
        lambda alpha, nu: sp.trigsimp(
            sp.expand_trig(sum(g_inv[alpha, mu] * cov[mu, nu] for mu in range(n)))
        ),
    )
