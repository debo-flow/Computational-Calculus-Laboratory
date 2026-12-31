import sympy as sp
from typing import List
from calculus.symbolic.expression_parser import safe_parse


def find_equilibria(sys_exprs: List[str], vars_str: str) -> List[list]:
    """Solves F(X) = 0 for equilibria."""
    variables = sp.symbols(vars_str, seq=True)
    overrides = {v.name: v for v in variables}
    equations = [safe_parse(e, symbol_overrides=overrides) for e in sys_exprs]
    try:
        sols = sp.solve(equations, variables, dict=True)
        return [
            [float(sol[v].evalf()) for v in variables]
            for sol in sols
            if all(v in sol and sol[v].is_real for v in variables)
        ]
    except Exception:
        return []
