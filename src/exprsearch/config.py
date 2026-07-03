"""Search configuration dataclass."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class SearchConfig:
    inputs: frozenset[int]
    target: int
    enabled_ops: list[str] = field(default_factory=lambda: ["+", "-", "*"])
    max_ops: int = 10
    max_abs_value: int = 10_000_000
    max_exponent: int = 20
