import sympy as sp
from typing import Dict, Union
from calculus.functions.function_engine import FunctionEngine
from calculus.symbolic.expression_parser import safe_parse


class DerivativeEngine:
    """
    Symbolic engine for calculating derivatives, higher-order derivatives,
    and advanced differentiation techniques.
    """
    def __init__(self, engine: FunctionEngine):
        self.engine = engine
        self.x = engine.x
        self.expr = engine.expression

    def get_derivative(self, order: int = 1) -> sp.Expr:
        """Calculates the n-th order symbolic derivative."""
        if order < 1:
            raise ValueError("Derivative order must be >= 1.")
        return sp.diff(self.expr, self.x, order)

    def evaluate_derivative(self, point: float, order: int = 1) -> Union[float, str]:
        """Evaluates the n-th derivative at a specific point."""
        deriv = self.get_derivative(order)
        val = deriv.subs(self.x, point)
        if val.has(sp.zoo, sp.nan, sp.oo, -sp.oo) or not val.is_real:
            return "Undefined"
        return float(val.evalf())

    @staticmethod
    def implicit_differentiation(eq_str: str) -> sp.Expr:
        """Performs implicit differentiation dy/dx for an equation string."""
        x, y = sp.symbols("x y")
        overrides = {"x": x, "y": y}
        if "=" in eq_str:
            lhs, rhs = eq_str.split("=", 1)
            expr = safe_parse(lhs, symbol_overrides=overrides) - safe_parse(rhs, symbol_overrides=overrides)
        else:
            expr = safe_parse(eq_str, symbol_overrides=overrides)
        return sp.simplify(sp.idiff(expr, y, x))

    @staticmethod
    def parametric_differentiation(x_t_str: str, y_t_str: str) -> Dict[str, sp.Expr]:
        """Calculates dy/dx for parametric equations x(t), y(t)."""
        t = sp.Symbol("t")
        x_t = safe_parse(x_t_str, symbol_overrides={"t": t})
        y_t = safe_parse(y_t_str, symbol_overrides={"t": t})

        dx_dt = sp.diff(x_t, t)
        dy_dt = sp.diff(y_t, t)

        if dx_dt == 0:
            dy_dx = sp.zoo
        else:
            dy_dx = sp.cancel(dy_dt / dx_dt)

        return {"dx/dt": dx_dt, "dy/dt": dy_dt, "dy/dx": dy_dx}

    def logarithmic_differentiation(self) -> Dict[str, sp.Expr]:
        """Applies logarithmic differentiation."""
        ln_f = sp.log(self.expr)
        deriv_ln = sp.diff(ln_f, self.x)
        dy_dx = sp.simplify(self.expr * deriv_ln)
        return {"ln(y)": ln_f, "d/dx[ln(y)]": deriv_ln, "dy/dx": dy_dx}
