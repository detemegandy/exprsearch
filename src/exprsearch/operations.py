"""Operator definitions and registry."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class Operator:
    """A binary operator with metadata."""

    symbol: str
    function: Callable[[int, int], int | None]
    commutative: bool
    enabled: bool = True
    description: str = ""
    # Some operators produce a free byproduct (e.g. division also gives remainder).
    secondary_symbol: str = ""
    secondary_function: Callable[[int, int], int | None] | None = None

    def apply(self, a: int, b: int) -> int | None:
        return self.function(a, b)

    def apply_secondary(self, a: int, b: int) -> int | None:
        if self.secondary_function is None:
            return None
        return self.secondary_function(a, b)


def _safe_quotient(a: int, b: int) -> int | None:
    if b == 0:
        return None
    return a // b


def _safe_mod(a: int, b: int) -> int | None:
    if b == 0:
        return None
    return a % b


def _safe_exp(a: int, b: int, max_exp: int = 20) -> int | None:
    if b < 0 or b > max_exp:
        return None
    if a == 0 and b == 0:
        return None  # 0^0 is undefined here
    try:
        result = a**b
    except (OverflowError, ValueError):
        return None
    return result


ALL_OPERATORS: dict[str, Operator] = {
    "+": Operator(
        symbol="+",
        function=lambda a, b: a + b,
        commutative=True,
        enabled=True,
        description="Addition",
    ),
    "-": Operator(
        symbol="-",
        function=lambda a, b: a - b,
        commutative=False,
        enabled=True,
        description="Subtraction",
    ),
    "*": Operator(
        symbol="*",
        function=lambda a, b: a * b,
        commutative=True,
        enabled=True,
        description="Multiplication",
    ),
    "/": Operator(
        symbol="/",
        function=_safe_quotient,
        commutative=False,
        enabled=False,
        description="Division (quotient + remainder)",
        secondary_symbol="%",
        secondary_function=_safe_mod,
    ),
    "^": Operator(
        symbol="^",
        function=_safe_exp,
        commutative=False,
        enabled=False,
        description="Exponentiation",
    ),
    "%": Operator(
        symbol="%",
        function=_safe_mod,
        commutative=False,
        enabled=False,
        description="Modulo (standalone)",
    ),
}

OPERATOR_ORDER: list[str] = ["+", "-", "*", "/", "^", "%"]
