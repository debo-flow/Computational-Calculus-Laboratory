from __future__ import annotations

import math
import time

import pytest
import sympy as sp

from calculus.core.sandbox import ComputationTimeoutError, run_with_timeout
from calculus.symbolic.safe_parser import ExpressionSecurityError, safe_parse_expression


@pytest.mark.parametrize(
    "payload",
    [
        "__import__('os').system('id')",
        "().__class__.__bases__[0].__subclasses__()",
        "eval('1+1')",
        "open('/etc/passwd').read()",
        "9**9**9",
        "(x+1)**100000",
        "x.__dict__",
        "factorial(1000000)",
        "[x for x in range(10)]",
        "lambda x: x",
    ],
)
def test_parser_blocks_rce_and_dos_payloads(payload):
    with pytest.raises((ExpressionSecurityError, ValueError)):
        safe_parse_expression(payload)


def test_parser_handles_implicit_multiplication_and_constants():
    expr = safe_parse_expression("2x^3 - sin(pi*x) + e^(-x^2)", allowed_vars={"x"}, real_vars=True)
    x = sp.Symbol("x", real=True)
    assert sp.simplify(expr - (2 * x**3 - sp.sin(sp.pi * x) + sp.exp(-(x**2)))) == 0


def test_timeout_sandbox_completes_and_enforces_deadline():
    assert run_with_timeout(math.factorial, 6, timeout_s=5.0) == 720
    with pytest.raises(ComputationTimeoutError):
        run_with_timeout(time.sleep, 2.0, timeout_s=0.2)
