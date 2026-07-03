"""Tests for the DP search engine."""

from __future__ import annotations

import pytest

from exprsearch.config import SearchConfig
from exprsearch.expression import BinaryExpr, Literal
from exprsearch.render import render_expression
from exprsearch.search import SearchResult, search


def _run(target: int, inputs: list[int], ops: list[str], max_ops: int = 10) -> SearchResult:
    config = SearchConfig(
        inputs=frozenset(inputs),
        target=target,
        enabled_ops=ops,
        max_ops=max_ops,
    )
    result = None
    for event in search(config):
        if isinstance(event, SearchResult):
            result = event
    assert result is not None
    return result


class TestSimpleCases:
    def test_target_in_inputs(self):
        r = _run(5, [1, 5, 9], ["+", "-", "*"])
        assert r.found
        assert r.ops_used == 0
        assert isinstance(r.node, Literal)
        assert r.node.value == 5

    def test_single_addition(self):
        r = _run(3, [1, 2], ["+"])
        assert r.found
        assert r.ops_used == 1
        assert r.node is not None
        assert r.node.value == 3

    def test_single_multiplication(self):
        r = _run(6, [2, 3], ["*"])
        assert r.found
        assert r.ops_used == 1

    def test_not_reachable(self):
        # Can only make 1+1=2 or 1*1=1, can't make 7 with 2 ops from just [1]
        r = _run(7, [1], ["+", "*"], max_ops=2)
        assert not r.found

    def test_subtraction(self):
        r = _run(1, [3, 2], ["-"])
        assert r.found
        assert r.ops_used == 1


class TestKnownResults:
    def test_301_from_1_to_9(self):
        """301 should be reachable from 1-9 with +,-,* in 5 ops."""
        r = _run(301, list(range(1, 10)), ["+", "-", "*"], max_ops=6)
        assert r.found
        assert r.ops_used <= 5
        assert r.node is not None
        assert r.node.value == 301

    def test_100_from_1_to_9(self):
        r = _run(100, list(range(1, 10)), ["+", "-", "*"])
        assert r.found
        # 100 = 9+1 * ... many ways; verify it's correct
        assert r.node is not None
        assert r.node.value == 100

    def test_expression_evaluates_correctly(self):
        """Any found expression's .value should equal target."""
        for target in [12, 36, 100, 255]:
            r = _run(target, list(range(1, 10)), ["+", "-", "*"])
            assert r.found
            assert r.node is not None
            assert r.node.value == target


class TestDivision:
    def test_quotient(self):
        # 6 / 2 = 3 (quotient output)
        r = _run(3, [6, 2], ["/"])
        assert r.found
        assert r.ops_used == 1
        assert r.node is not None
        assert r.node.value == 3

    def test_remainder_free_with_division(self):
        # 7 / 2 = 3 remainder 1; both quotient (3) and remainder (1) reachable in 1 op
        r = _run(1, [7, 2], ["/"])
        assert r.found
        assert r.ops_used == 1
        assert r.node is not None
        assert r.node.value == 1  # remainder, rendered as 7%2

    def test_non_exact_quotient_still_works(self):
        # 7 / 2 = 3 (floor quotient), reachable even though not exact
        r = _run(3, [7, 2], ["/"])
        assert r.found
        assert r.ops_used == 1

    def test_division_enables_downstream_from_remainder(self):
        # With inputs [7, 2] and / enabled, can reach 3 (quotient) and 1 (remainder).
        # With + also enabled, can then reach 4 = 3+1 in 2 ops total.
        r = _run(4, [7, 2], ["/", "+"])
        assert r.found
        assert r.ops_used <= 2


class TestExponentiation:
    def test_simple_power(self):
        r = _run(8, [2, 3], ["^"])
        assert r.found
        assert r.ops_used == 1

    def test_power_of_power(self):
        r = _run(256, [2], ["^", "*"], max_ops=5)
        assert r.found
        assert r.node is not None
        assert r.node.value == 256
