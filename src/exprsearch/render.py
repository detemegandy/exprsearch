"""Render expression DAG to a minimal-parentheses string."""

from __future__ import annotations

from exprsearch.expression import BinaryExpr, ExprNode, Literal

# Operator precedence (higher = binds tighter)
_PREC: dict[str, int] = {
    "^": 4,
    "*": 3,
    "/": 3,
    "%": 3,
    "+": 2,
    "-": 2,
}


def _prec(op: str) -> int:
    return _PREC.get(op, 0)


def render_expression(node: ExprNode) -> str:
    """Convert an expression DAG to a minimal-parentheses infix string."""
    if isinstance(node, Literal):
        return str(node.value)

    parent_prec = _prec(node.op)
    left_str = render_expression(node.left)
    right_str = render_expression(node.right)

    # Left child: parenthesize if its precedence is strictly less than parent's
    if isinstance(node.left, BinaryExpr) and _prec(node.left.op) < parent_prec:
        left_str = f"({left_str})"

    # Right child: parenthesize if its precedence is <= parent's (left-associative)
    # Special case: for - and /, always parenthesize right if it is + or -
    if isinstance(node.right, BinaryExpr):
        right_prec = _prec(node.right.op)
        if right_prec <= parent_prec or (node.op in ("-", "/") and node.right.op in ("+", "-")):
            right_str = f"({right_str})"

    return f"{left_str}{node.op}{right_str}"
