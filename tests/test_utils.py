"""Tests for the number-parsing utility."""

from __future__ import annotations

import pytest

from exprsearch.utils import parse_numbers


class TestParseNumbers:
    def test_single_number(self):
        assert parse_numbers("5") == [5]

    def test_comma_separated(self):
        assert parse_numbers("1,3,7") == [1, 3, 7]

    def test_space_separated(self):
        assert parse_numbers("1 3 7") == [1, 3, 7]

    def test_range_ascending(self):
        assert parse_numbers("1-5") == [1, 2, 3, 4, 5]

    def test_range_single(self):
        assert parse_numbers("3-3") == [3]

    def test_range_1_to_9(self):
        assert parse_numbers("1-9") == list(range(1, 10))

    def test_mixed_range_and_single(self):
        assert parse_numbers("1-3,7") == [1, 2, 3, 7]

    def test_mixed_range_space_and_single(self):
        assert parse_numbers("1-3 7 9") == [1, 2, 3, 7, 9]

    def test_multiple_ranges(self):
        assert parse_numbers("1-3,5-7") == [1, 2, 3, 5, 6, 7]

    def test_whitespace_handling(self):
        assert parse_numbers("  1 , 2 , 3  ") == [1, 2, 3]

    def test_negative_number(self):
        assert parse_numbers("-5") == [-5]

    def test_large_number(self):
        assert parse_numbers("1000") == [1000]
