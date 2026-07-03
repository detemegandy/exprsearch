"""Tests for expression rendering / parenthesization."""

from __future__ import annotations

import pytest

from exprsearch.expression import BinaryExpr, Literal
from exprsearch.render import render_expression


def lit(n: int) -> Literal:
    return Literal(n)


def binop(op: str, left: object, right: object, value: int | None = None) -> BinaryExpr:
    lv = left.value if hasattr(left, "value") else 0
    rv = right.value if hasattr(right, "value") else 0
    ops = {"+": lambda a, b: a + b, "-": lambda a, b: a - b, "*": lambda a, b: a * b,
           "/": lambda a, b: a // b, "^": lambda a, b: a ** b, "%": lambda a, b: a % b}
    v = value if value is not None else ops[op](lv, rv)
    return BinaryExpr(op=op, left=left, right=right, value=v)  # type: ignore[arg-type]


class TestLiterals:
    def test_literal(self):
        assert render_expression(lit(42)) == "42"

    def test_negative_literal(self):
        assert render_expression(lit(-5)) == "-5"


class TestSimpleOps:
    def test_addition(self):
        e = binop("+", lit(2), lit(3))
        assert render_expression(e) == "2+3"

    def test_subtraction(self):
        e = binop("-", lit(5), lit(3))
        assert render_expression(e) == "5-3"

    def test_multiplication(self):
        e = binop("*", lit(4), lit(5))
        assert render_expression(e) == "4*5"

    def test_division(self):
        e = binop("/", lit(6), lit(2))
        assert render_expression(e) == "6/2"


class TestPrecedenceParens:
    def test_add_inside_multiply_no_parens(self):
        # (2+3)*4 — addition inside multiplication → needs parens on left
        inner = binop("+", lit(2), lit(3))
        e = binop("*", inner, lit(4), value=20)
        assert render_expression(e) == "(2+3)*4"

    def test_multiply_inside_add_no_parens(self):
        # 2*3+4 — multiplication inside addition → no parens needed
        inner = binop("*", lit(2), lit(3))
        e = binop("+", inner, lit(4), value=10)
        assert render_expression(e) == "2*3+4"

    def test_right_side_subtraction_needs_parens(self):
        # 5-(3-1) — right sub has same precedence as parent sub → parens
        inner = binop("-", lit(3), lit(1))
        e = binop("-", lit(5), inner, value=3)
        assert render_expression(e) == "5-(3-1)"

    def test_left_side_same_precedence_no_parens(self):
        # (5-3)-1 — left operand same precedence, no parens needed
        inner = binop("-", lit(5), lit(3))
        e = binop("-", inner, lit(1), value=1)
        assert render_expression(e) == "5-3-1"

    def test_power_precedence(self):
        # 2^3*4 — power inside mul → no parens on left
        inner = binop("^", lit(2), lit(3))
        e = binop("*", inner, lit(4), value=32)
        assert render_expression(e) == "2^3*4"

    def test_add_inside_power_needs_parens_on_right(self):
        # 2^(3+1) — right child of ^ with same or lower prec gets parens
        inner = binop("+", lit(3), lit(1))
        e = binop("^", lit(2), inner, value=16)
        assert render_expression(e) == "2^(3+1)"

    def test_subtract_right_addition(self):
        # 9-(8+8) — right child of - is addition → parens
        inner = binop("+", lit(8), lit(8))
        e = binop("-", lit(9), inner, value=-7)
        assert render_expression(e) == "9-(8+8)"


class TestComplexExpressions:
    def test_nested_expression(self):
        # 9*9*4-(8+8+7) = 324 - 23 = 301
        nine = lit(9)
        four = lit(4)
        eight = lit(8)
        seven = lit(7)
        nine_sq = binop("*", nine, nine, value=81)
        left = binop("*", nine_sq, four, value=324)
        eight_plus_eight = binop("+", eight, eight, value=16)
        right = binop("+", eight_plus_eight, seven, value=23)
        expr = binop("-", left, right, value=301)
        s = render_expression(expr)
        assert s == "9*9*4-(8+8+7)"
