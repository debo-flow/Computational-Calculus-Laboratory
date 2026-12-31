import sympy as sp
from typing import Dict, Union


def classify_discontinuity(results: Dict[str, Union[sp.Expr, str, bool]]) -> str:
    """Classifies the type of discontinuity based on limit and function values."""
    if results["Continuous"]:
        return "None (Function is Continuous)"

    lhl = results["LHL"]
    rhl = results["RHL"]

    if lhl in [sp.oo, -sp.oo, sp.zoo] or rhl in [sp.oo, -sp.oo, sp.zoo]:
        return "Infinite Discontinuity"

    if (
        isinstance(lhl, sp.AccumBounds)
        or isinstance(rhl, sp.AccumBounds)
        or "AccumBounds" in str(lhl)
        or "AccumBounds" in str(rhl)
        or "AccumulationBounds" in str(lhl)
        or "AccumulationBounds" in str(rhl)
    ):
        return "Oscillatory Discontinuity"

    if hasattr(lhl, "is_real") and lhl.is_real and hasattr(rhl, "is_real") and rhl.is_real:
        if lhl == rhl:
            return "Removable Discontinuity"
        return "Jump Discontinuity"

    return "Essential / Unclassified Discontinuity"
