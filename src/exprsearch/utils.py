"""Utility functions for parsing user input."""

from __future__ import annotations

import re


def parse_numbers(text: str) -> list[int]:
    """Parse a string of numbers into a list of ints.

    Supports ranges (1-9), comma-separated, space-separated, and mixed.
    """
    # Tokenize: find all range patterns and standalone numbers
    # A range is two integers joined by a hyphen with no sign issues.
    # We handle negative numbers carefully: only treat 'a-b' as range when
    # both a and b are non-negative integers (Beltmatic inputs are positive).
    tokens = re.split(r"[,\s]+", text.strip())
    result: list[int] = []
    range_pattern = re.compile(r"^(-?\d+)-(-?\d+)$")
    for token in tokens:
        if not token:
            continue
        m = range_pattern.match(token)
        if m:
            start, end = int(m.group(1)), int(m.group(2))
            step = 1 if end >= start else -1
            result.extend(range(start, end + step, step))
        else:
            result.append(int(token))
    return result
