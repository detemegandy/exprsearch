"""Immutable expression DAG nodes."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Literal:
    value: int


@dataclass(frozen=True)
class BinaryExpr:
    op: str
    left: ExprNode
    right: ExprNode
    value: int


ExprNode = Literal | BinaryExpr
