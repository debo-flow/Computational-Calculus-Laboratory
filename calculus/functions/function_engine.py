import sympy as sp
import numpy as np
from typing import Tuple, List, Dict, Optional, Union
from calculus.symbolic.expression_parser import safe_parse


class FunctionEngine:
    """
    Core mathematical engine for safely parsing, evaluating, and manipulating
    single-variable mathematical expressions.
    """

    def __init__(self, expression_str: str):
        self.x = sp.Symbol("x")
        self.expression_str = expression_str
        self.expression = self._parse_expression(expression_str)

    def _parse_expression(self, expr_str: str) -> sp.Expr:
        """Safely parses a string into a SymPy expression via AST allowlist."""
        if not expr_str or not str(expr_str).strip():
            raise ValueError("Expression cannot be empty.")
        try:
            return safe_parse(expr_str, symbol_overrides={"x": self.x})
        except Exception as e:
            raise ValueError(f"Invalid mathematical expression: {expr_str}. Error: {e}") from e

    def evaluate(self, value: float) -> Tuple[sp.Expr, Union[float, str]]:
        """Evaluates the function at a specific x value."""
        try:
            exact_result = self.expression.subs(self.x, value)
            if exact_result.has(sp.zoo, sp.nan, sp.oo, -sp.oo) or exact_result.is_infinite or exact_result == sp.zoo:
                return exact_result, "Undefined/Infinity"
            num_result = float(exact_result.evalf())
            return exact_result, num_result
        except Exception as e:
            raise ValueError(f"Evaluation failed at x={value}: {e}") from e

    def get_symbolic_representations(self) -> Dict[str, sp.Expr]:
        """Returns simplified, expanded, and factorized forms."""
        return {
            "Original": self.expression,
            "Simplified": sp.simplify(self.expression),
            "Expanded": sp.expand(self.expression),
            "Factorized": sp.factor(self.expression),
        }

    def analyze(self) -> Dict[str, str]:
        """Performs basic function analysis."""
        analysis = {"Validity": "Valid Expression"}
        try:
            from sympy.calculus.util import continuous_domain
            domain = continuous_domain(self.expression, self.x, sp.S.Reals)
            analysis["Exact Domain (Reals)"] = sp.latex(domain)
        except Exception:
            analysis["Exact Domain (Reals)"] = "Domain calculation too complex for basic analysis."
        return analysis

    def generate_table(self, start: float, end: float, step: float) -> List[Dict[str, Union[float, str]]]:
        """Generates a numerical table for the function."""
        if step <= 0:
            raise ValueError("Step size must be strictly positive.")
        if start > end:
            raise ValueError("Start value must be less than or equal to end value.")

        table = []
        current = start
        while current <= end + 1e-9:
            _, num = self.evaluate(current)
            table.append({
                "x": round(current, 5),
                "f(x)": round(num, 5) if isinstance(num, float) else num,
            })
            current += step
        return table
