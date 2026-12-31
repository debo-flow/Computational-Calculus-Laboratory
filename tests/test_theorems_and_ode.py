from __future__ import annotations

import numpy as np
import sympy as sp

from calculus.vector_calculus.vector_fields import VectorFieldEngine
from theorems import verify_divergence_theorem, verify_greens_theorem


def test_root_theorems_green_and_divergence():
    field_2d = VectorFieldEngine(["-y", "x"], "x, y")
    g_res = verify_greens_theorem(field_2d, (0, 2), (0, 3))
    assert sp.simplify(g_res["RHS (Area Integral)"] - 12) == 0

    field_3d = VectorFieldEngine(["x", "y", "z"], "x, y, z")
    d_res = verify_divergence_theorem(field_3d, (0, 1), (0, 2), (0, 3))
    assert sp.simplify(d_res["RHS (Volume Integral)"] - 18) == 0
