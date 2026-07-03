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

    def apply(self, a: int, b: int) -> int | None:
        """Return the result, or None if the operation is invalid."""
        return self.function(a, b)


def _safe_div(a: int, b: int) -> int | None:
    if b == 0 or a % b != 0:
        return None
    return a // b


def _safe_mod(a: int, b: int) -> int | None:
    if b == 0:
        return None
    return a % b


def _safe_exp(a: int, b: int, max_exp: int = 20) -> int | None:
    # Prevent astronomically large numbers and negative exponents
    if b < 0 or b > max_exp:
        return None
    if a == 0 and b == 0:
        return None  # 0^0 is undefined here
    try:
        result = a**b
    except (OverflowError, ValueError):
        return None
    return result


# Default operator registry (all defined; enabled state is set at runtime via config)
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
        function=_safe_div,
        commutative=False,
        enabled=False,
        description="Integer division (exact only)",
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
        description="Modulo",
    ),
}

# Canonical order for display in menus
OPERATOR_ORDER: list[str] = ["+", "-", "*", "/", "^", "%"]
