from __future__ import annotations

import ast
import functools
import math
import re
from collections.abc import Iterable
from typing import Any

import numpy as np
import sympy as sp


class ExpressionSecurityError(ValueError):
    """Raised when an input expression violates safety, complexity, or allowlist rules."""


ALLOWED_FUNCS: dict[str, Any] = {
    "sin": sp.sin, "cos": sp.cos, "tan": sp.tan,
    "cot": sp.cot, "sec": sp.sec, "csc": sp.csc,
    "asin": sp.asin, "acos": sp.acos, "atan": sp.atan,
    "sinh": sp.sinh, "cosh": sp.cosh, "tanh": sp.tanh,
    "asinh": sp.asinh, "acosh": sp.acosh, "atanh": sp.atanh,
    "exp": sp.exp, "log": sp.log, "ln": sp.log,
    "sqrt": sp.sqrt, "cbrt": sp.cbrt,
    "abs": sp.Abs, "Abs": sp.Abs, "sign": sp.sign,
    "floor": sp.floor, "ceiling": sp.ceiling,
    "factorial": sp.factorial, "gamma": sp.gamma, "erf": sp.erf,
    "Piecewise": sp.Piecewise, "Eq": sp.Eq, "Derivative": sp.Derivative,
    "Max": sp.Max, "Min": sp.Min,
}

ALLOWED_CONSTS: dict[str, sp.Expr] = {
    "pi": sp.pi, "e": sp.E, "E": sp.E, "I": sp.I,
    "oo": sp.oo, "inf": sp.oo, "infinity": sp.oo,
}

MAX_EXPR_LEN = 512
MAX_AST_NODES = 180
MAX_AST_DEPTH = 28
MAX_EXPONENT = 1000
MAX_NUMERIC_LOG10 = 300.0
MAX_FACTORIAL_ARG = 200

_FORBIDDEN_NODES = (
    ast.Attribute, ast.Subscript, ast.Lambda, ast.ListComp, ast.DictComp,
    ast.SetComp, ast.GeneratorExp, ast.List, ast.Dict, ast.Set,
    ast.IfExp, ast.NamedExpr, ast.JoinedStr, ast.FormattedValue,
)


def _preprocess_math(expr_str: str) -> str:
    if not isinstance(expr_str, str):
        expr_str = str(expr_str)
    s = expr_str.strip()
    if not s or len(s) > MAX_EXPR_LEN:
        raise ExpressionSecurityError(f"Expression length must be 1..{MAX_EXPR_LEN} characters.")
    if "__" in s or ";" in s or "\n" in s or "\r" in s:
        raise ExpressionSecurityError("Forbidden token sequence detected.")
    s = s.replace("^", "**")
    s = re.sub(r"(\d)([A-Za-z(])", r"\1*\2", s)
    s = re.sub(r"(\))([A-Za-z0-9(])", r"\1*\2", s)
    return s


def safe_parse_expression(
    expr_str: Any,
    allowed_vars: Iterable[str] | None = None,
    real_vars: bool = False,
    symbol_overrides: dict[str, sp.Basic] | None = None,
    allow_relations: bool = True,
    allow_tuples: bool = True,
) -> sp.Basic:
    """Safely parse a mathematical expression string into a SymPy object with zero eval()."""
    if isinstance(expr_str, sp.Basic):
        return expr_str
    if isinstance(expr_str, bool):
        raise ExpressionSecurityError("Boolean literals are not valid math expressions.")
    if isinstance(expr_str, int):
        return sp.Integer(expr_str)
    if isinstance(expr_str, float):
        if math.isinf(expr_str):
            return sp.oo if expr_str > 0 else -sp.oo
        if math.isnan(expr_str):
            return sp.nan
        return sp.Float(str(expr_str))

    cleaned = _preprocess_math(expr_str)
    allowed_set = set(allowed_vars) if allowed_vars is not None else None
    overrides = dict(symbol_overrides or {})

    try:
        tree = ast.parse(cleaned, mode="eval")
    except SyntaxError as exc:
        raise ValueError(f"Invalid mathematical syntax: {exc.msg}") from exc

    nodes = list(ast.walk(tree))
    if len(nodes) > MAX_AST_NODES:
        raise ExpressionSecurityError(f"Expression exceeds {MAX_AST_NODES} AST nodes.")
    for nd in nodes:
        if isinstance(nd, _FORBIDDEN_NODES):
            raise ExpressionSecurityError(f"Disallowed syntax construct: {type(nd).__name__}")
        if not allow_tuples and isinstance(nd, ast.Tuple):
            raise ExpressionSecurityError("Tuple syntax is not permitted here.")

    var_cache: dict[str, sp.Symbol] = {}

    def _build(node: ast.AST, depth: int = 0) -> Any:
        if depth > MAX_AST_DEPTH:
            raise ExpressionSecurityError(f"Expression nesting exceeds max depth ({MAX_AST_DEPTH}).")
        if isinstance(node, ast.Expression):
            return _build(node.body, depth + 1)
        if isinstance(node, ast.Constant):
            if isinstance(node.value, bool):
                if allow_relations:
                    return sp.S.true if node.value else sp.S.false
                raise ExpressionSecurityError("Boolean literals are not permitted.")
            if not isinstance(node.value, (int, float)):
                raise ExpressionSecurityError("Only real numeric literals are permitted.")
            return sp.Integer(node.value) if isinstance(node.value, int) else sp.Float(str(node.value))
        if isinstance(node, ast.Tuple):
            if not allow_tuples:
                raise ExpressionSecurityError("Tuple syntax is not permitted.")
            return tuple(_build(el, depth + 1) for el in node.elts)
        if isinstance(node, ast.Name):
            name = node.id
            if name.startswith("_") or len(name) > 24:
                raise ExpressionSecurityError(f"Forbidden identifier: {name!r}")
            if name in overrides:
                return overrides[name]
            if name in ALLOWED_CONSTS:
                return ALLOWED_CONSTS[name]
            if name in ALLOWED_FUNCS:
                raise ExpressionSecurityError(f"Function {name!r} must be invoked with parentheses.")
            if allowed_set is not None and name not in allowed_set:
                raise ExpressionSecurityError(f"Undeclared variable {name!r}; allowed: {sorted(allowed_set)}")
            if real_vars:
                return var_cache.setdefault(name, sp.Symbol(name, real=True))
            return var_cache.setdefault(name, sp.Symbol(name))
        if isinstance(node, ast.UnaryOp):
            operand = _build(node.operand, depth + 1)
            if isinstance(node.op, ast.UAdd):
                return operand
            if isinstance(node.op, ast.USub):
                return -operand
            raise ExpressionSecurityError(f"Disallowed unary operator: {type(node.op).__name__}")
        if isinstance(node, ast.BinOp):
            left = _build(node.left, depth + 1)
            right = _build(node.right, depth + 1)
            if isinstance(node.op, ast.Add):
                return left + right
            if isinstance(node.op, ast.Sub):
                return left - right
            if isinstance(node.op, ast.Mult):
                return left * right
            if isinstance(node.op, ast.Div):
                return left / right
            if isinstance(node.op, ast.Pow):
                if getattr(right, "is_number", False) and getattr(right, "is_real", False):
                    r_val = float(right.evalf())
                    if abs(r_val) > MAX_EXPONENT:
                        raise ExpressionSecurityError(f"Exponent exceeds safe magnitude ({MAX_EXPONENT}).")
                    if getattr(left, "is_number", False) and getattr(left, "is_real", False):
                        l_abs = abs(float(left.evalf()))
                        if l_abs > 1.0 and r_val * math.log10(l_abs) > MAX_NUMERIC_LOG10:
                            raise ExpressionSecurityError("Constant power exceeds numeric size limit.")
                return left ** right
            raise ExpressionSecurityError(f"Disallowed binary operator: {type(node.op).__name__}")
        if isinstance(node, ast.Compare):
            if not allow_relations or len(node.ops) != 1 or len(node.comparators) != 1:
                raise ExpressionSecurityError("Unsupported comparison expression.")
            left = _build(node.left, depth + 1)
            right = _build(node.comparators[0], depth + 1)
            op = node.ops[0]
            if isinstance(op, ast.Lt):
                return sp.StrictLessThan(left, right)
            if isinstance(op, ast.LtE):
                return sp.LessThan(left, right)
            if isinstance(op, ast.Gt):
                return sp.StrictGreaterThan(left, right)
            if isinstance(op, ast.GtE):
                return sp.GreaterThan(left, right)
            if isinstance(op, ast.Eq):
                return sp.Eq(left, right)
            if isinstance(op, ast.NotEq):
                return sp.Ne(left, right)
            raise ExpressionSecurityError(f"Disallowed comparator: {type(op).__name__}")
        if isinstance(node, ast.Call):
            if not isinstance(node.func, ast.Name) or node.keywords:
                raise ExpressionSecurityError("Only direct positional calls to allowlisted functions are allowed.")
            fname = node.func.id
            if fname in overrides and callable(overrides[fname]):
                args = [_build(arg, depth + 1) for arg in node.args]
                return overrides[fname](*args)
            if fname not in ALLOWED_FUNCS:
                raise ExpressionSecurityError(f"Unknown or forbidden function: {fname!r}")
            args = [_build(arg, depth + 1) for arg in node.args]
            if fname == "factorial" and args and getattr(args[0], "is_number", False):
                val = float(args[0].evalf())
                if val < 0 or val > MAX_FACTORIAL_ARG:
                    raise ExpressionSecurityError(f"Factorial argument must be in [0, {MAX_FACTORIAL_ARG}].")
            if fname == "Piecewise":
                return sp.Piecewise(*args)
            return ALLOWED_FUNCS[fname](*args)
        raise ExpressionSecurityError(f"Unsupported AST construct: {type(node).__name__}")

    return _build(tree)


def _rewrite_real_odd_roots(expr: sp.Expr) -> sp.Expr:
    """Rewrite odd-denominator rational powers so real negative inputs evaluate cleanly in NumPy."""
    def _is_odd_root(node: sp.Basic) -> bool:
        return (
            isinstance(node, sp.Pow)
            and isinstance(node.exp, sp.Rational)
            and node.exp.q > 1
            and node.exp.q % 2 == 1
        )

    def _replace_root(node: sp.Pow) -> sp.Expr:
        base, exp = node.base, node.exp
        if exp.p % 2 == 1:
            return sp.sign(base) * sp.Abs(base) ** exp
        return sp.Abs(base) ** exp

    return expr.replace(_is_odd_root, _replace_root)


@functools.lru_cache(maxsize=256)
def compile_vectorized_1d(expr: sp.Expr, var_name: str):
    """Cache compiled NumPy callables directly on immutable SymPy Expr keys."""
    safe_expr = _rewrite_real_odd_roots(expr)
    var = sp.Symbol(var_name, real=True)
    # Match any symbol with the same name (even without real=True assumption)
    for sym in list(safe_expr.free_symbols):
        if sym.name == var_name and sym != var:
            safe_expr = safe_expr.subs(sym, var)
    return sp.lambdify(var, safe_expr, modules=["numpy"])


def safe_eval_real_1d(
    expr: sp.Expr,
    var: sp.Symbol,
    xs: np.ndarray,
    y_clip: float = 1e3,
    break_asymptotes: bool = True,
) -> np.ndarray:
    """Evaluate a 1D SymPy expression onto a NumPy float64 array safely across constants, branch cuts, and poles."""
    fn = compile_vectorized_1d(expr, var.name)
    with np.errstate(divide="ignore", invalid="ignore", over="ignore"):
        raw = fn(xs)
    arr = np.broadcast_to(np.asarray(raw), xs.shape).copy()
    if np.iscomplexobj(arr):
        complex_mask = np.abs(np.imag(arr)) > 1e-9
        arr = np.real(arr).astype(np.float64)
        arr[complex_mask] = np.nan
    else:
        arr = arr.astype(np.float64)

    arr[~np.isfinite(arr)] = np.nan
    arr[np.abs(arr) > y_clip] = np.nan

    if break_asymptotes and arr.size > 4:
        finite_vals = arr[np.isfinite(arr)]
        if finite_vals.size > 4:
            span = max(float(np.percentile(finite_vals, 95) - np.percentile(finite_vals, 5)), 1.0)
            jump_idx = np.where(np.abs(np.diff(arr)) > 5.0 * span)[0]
            arr[jump_idx] = np.nan
    return arr
