from __future__ import annotations

from dataclasses import dataclass

import sympy as sp

from calculus.tensor_geometry.contravariant_derivative import contravariant_derivative_vector
from calculus.tensor_geometry.covariant_derivative import (
    covariant_derivative_contravariant_vector,
    verify_metric_compatibility,
)


@dataclass
class GeometryResult:
    metric: sp.Matrix
    inverse_metric: sp.Matrix
    christoffel: list[list[list[sp.Expr]]]
    riemann: list[list[list[list[sp.Expr]]]]
    ricci_tensor: sp.Matrix
    ricci_scalar: sp.Expr
    kretschmann_scalar: sp.Expr
    metric_compatible: bool


class TensorEngine:
    """Unified orchestrator for pseudo-Riemannian differential geometry."""

    def analyze_metric(self, coords: list[sp.Symbol], metric_matrix: sp.Matrix | list[list[sp.Expr]]) -> GeometryResult:
        g = sp.Matrix(metric_matrix)
        n = len(coords)
        if g.shape != (n, n):
            raise ValueError(f"Metric shape {g.shape} does not match {n} coordinates.")
        if g != g.T:
            raise ValueError("Metric tensor must be symmetric.")

        g_inv = sp.simplify(g.inv())
        gamma = [[[sp.S.Zero for _ in range(n)] for _ in range(n)] for _ in range(n)]
        for k in range(n):
            for i in range(n):
                for j in range(i, n):
                    val = sp.simplify(
                        sp.Rational(1, 2)
                        * sum(
                            g_inv[k, m]
                            * (sp.diff(g[j, m], coords[i]) + sp.diff(g[i, m], coords[j]) - sp.diff(g[i, j], coords[m]))
                            for m in range(n)
                        )
                    )
                    gamma[k][i][j] = gamma[k][j][i] = val

        riemann = [[[[sp.S.Zero for _ in range(n)] for _ in range(n)] for _ in range(n)] for _ in range(n)]
        for rho in range(n):
            for sig in range(n):
                for mu in range(n):
                    for nu in range(mu + 1, n):
                        val = sp.simplify(
                            sp.diff(gamma[rho][nu][sig], coords[mu])
                            - sp.diff(gamma[rho][mu][sig], coords[nu])
                            + sum(
                                gamma[rho][mu][lam] * gamma[lam][nu][sig]
                                - gamma[rho][nu][lam] * gamma[lam][mu][sig]
                                for lam in range(n)
                            )
                        )
                        riemann[rho][sig][mu][nu] = val
                        riemann[rho][sig][nu][mu] = -val

        ricci = sp.Matrix(n, n, lambda s, nu: sp.simplify(sum(riemann[r][s][r][nu] for r in range(n))))
        ricci_scalar = sp.simplify(sum(g_inv[i, j] * ricci[i, j] for i in range(n) for j in range(n)))

        r_down = [
            [[[sp.simplify(sum(g[a, e] * riemann[e][b][c][d] for e in range(n)))
               for d in range(n)] for c in range(n)] for b in range(n)]
            for a in range(n)
        ]
        kretschmann = sp.S.Zero
        for a in range(n):
            for b in range(n):
                for c in range(n):
                    for d in range(n):
                        if r_down[a][b][c][d] != 0:
                            r_up = sum(
                                g_inv[b, bp] * g_inv[c, cp] * g_inv[d, dp] * riemann[a][bp][cp][dp]
                                for bp in range(n)
                                for cp in range(n)
                                for dp in range(n)
                            )
                            kretschmann += r_down[a][b][c][d] * r_up
        kretschmann = sp.simplify(kretschmann)

        return GeometryResult(
            metric=g,
            inverse_metric=g_inv,
            christoffel=gamma,
            riemann=riemann,
            ricci_tensor=ricci,
            ricci_scalar=ricci_scalar,
            kretschmann_scalar=kretschmann,
            metric_compatible=verify_metric_compatibility(coords, g, gamma),
        )

    def covariant_derivative(self, coords, gamma, vector):
        return covariant_derivative_contravariant_vector(coords, gamma, vector)

    def contravariant_derivative(self, coords, g_inv, gamma, vector):
        return contravariant_derivative_vector(coords, g_inv, gamma, vector)
