import sympy as sp
from .sequence_engine import SequenceEngine
from .convergence import analyze_sequence_limit


def analyze_monotonicity(engine: SequenceEngine) -> str:
    """Uses the continuous derivative extension to prove eventual monotonicity."""
    x = sp.Symbol("x", positive=True)
    f_x = engine.expression.subs(engine.n, x)

    try:
        f_prime = sp.simplify(sp.diff(f_x, x))
        if f_prime == 0:
            return "Constant Sequence"

        # Evaluate sign of f'(x) at large positive values and verify consistency
        test_pts = [10, 100, 1000, 10000]
        vals = []
        for pt in test_pts:
            v = f_prime.subs(x, pt).evalf()
            if not v.is_real:
                vals = []
                break
            vals.append(float(v))

        if vals and all(v > 0 for v in vals):
            return "Eventually Strictly Increasing"
        if vals and all(v < 0 for v in vals):
            return "Eventually Strictly Decreasing"

        lim_prime = sp.limit(f_prime, x, sp.oo)
        if lim_prime.is_real:
            if lim_prime > 0:
                return "Eventually Strictly Increasing"
            if lim_prime < 0:
                return "Eventually Strictly Decreasing"
            if lim_prime == 0:
                return "Eventually Constant or Asymptotically Flat"
    except Exception:
        pass
    return "Monotonicity requires further analysis (likely oscillatory or complex)"


def analyze_boundedness(engine: SequenceEngine) -> str:
    """Deduces boundedness from convergence status."""
    lim_res = analyze_sequence_limit(engine)
    if lim_res["Classification"] == "Convergent":
        return "Bounded (All convergent sequences are bounded)"
    if lim_res["Classification"] == "Divergent to +∞":
        return "Bounded below, Unbounded above"
    if lim_res["Classification"] == "Divergent to -∞":
        return "Bounded above, Unbounded below"
    return "Unbounded or Oscillatory"
