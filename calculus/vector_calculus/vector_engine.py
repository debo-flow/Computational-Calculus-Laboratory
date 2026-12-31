import sympy as sp
from typing import List, Union
from calculus.symbolic.expression_parser import safe_parse


class VectorFunctionEngine:
    """Represents a parametric vector-valued function r(t) = <x(t), y(t), z(t)>."""
    def __init__(self, exprs: List[str], var_str: str = "t"):
        self.t = sp.Symbol(var_str)
        try:
            self.components = [safe_parse(e, symbol_overrides={var_str: self.t}) for e in exprs]
            self.dim = len(self.components)
        except Exception as e:
            raise ValueError(f"Invalid vector function: {e}") from e

    def evaluate(self, t_val: float) -> Union[List[float], str]:
        try:
            return [float(comp.subs(self.t, t_val).evalf()) for comp in self.components]
        except Exception:
            return "Undefined"
