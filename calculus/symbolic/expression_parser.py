from __future__ import annotations

from typing import Any

import sympy as sp

from calculus.symbolic.safe_parser import (
    ExpressionSecurityError,
    compile_vectorized_1d,
    safe_eval_real_1d,
    safe_parse_expression,
)


def safe_parse(
    expr_str: Any,
    evaluate: bool = True,
    symbol_overrides: dict[str, sp.Basic] | None = None,
    real_vars: bool = False,
) -> sp.Basic:
    """
    Zero-eval AST parser converting mathematical strings into SymPy expressions.
    Replaces unsafe dynamic parsing calls across the repository.
    """
    _ = evaluate  # Retained for API compatibility; AST construction is always safe.
    if isinstance(expr_str, str) and not expr_str.strip():
        raise ValueError("Empty or invalid expression string.")
    return safe_parse_expression(
        expr_str,
        real_vars=real_vars,
        symbol_overrides=symbol_overrides,
        allow_relations=True,
        allow_tuples=True,
    )


__all__ = [
    "ExpressionSecurityError",
    "compile_vectorized_1d",
    "safe_eval_real_1d",
    "safe_parse",
    "safe_parse_expression",
]
