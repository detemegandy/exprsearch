"""Core DP search engine for finding minimum-operation expressions."""

from __future__ import annotations

from collections.abc import Generator
from dataclasses import dataclass

from exprsearch.config import SearchConfig
from exprsearch.expression import BinaryExpr, ExprNode, Literal
from exprsearch.operations import ALL_OPERATORS


@dataclass
class LevelStats:
    level: int
    value_count: int


@dataclass
class SearchResult:
    found: bool
    node: ExprNode | None
    ops_used: int
    total_values: int
    levels_stats: list[LevelStats]


def _in_range(value: int, config: SearchConfig) -> bool:
    return config.min_value <= value <= config.max_abs_value


def search(
    config: SearchConfig,
) -> Generator[LevelStats | SearchResult, None, None]:
    """DP search yielding LevelStats per level, then a final SearchResult."""
    ops = [ALL_OPERATORS[sym] for sym in config.enabled_ops if sym in ALL_OPERATORS]

    # levels[i] = dict mapping value -> ExprNode using exactly i ops
    levels: list[dict[int, ExprNode]] = []

    # Level 0: just the literal inputs
    level0: dict[int, ExprNode] = {}
    for v in config.inputs:
        if v not in level0:
            level0[v] = Literal(v)
    levels.append(level0)

    stats: list[LevelStats] = [LevelStats(0, len(level0))]
    yield stats[0]

    if config.target in level0:
        yield SearchResult(
            found=True,
            node=level0[config.target],
            ops_used=0,
            total_values=len(level0),
            levels_stats=stats,
        )
        return

    total_values = len(level0)

    for n in range(1, config.max_ops + 1):
        level_n: dict[int, ExprNode] = {}

        # left_ops + right_ops + 1 == n  =>  left_ops + right_ops == n - 1
        for left_ops in range(n):
            right_ops = n - 1 - left_ops
            left_level = levels[left_ops]
            right_level = levels[right_ops]

            for op in ops:
                for lv, l_node in left_level.items():
                    for rv, r_node in right_level.items():
                        # Skip symmetric duplicate for commutative ops
                        if op.commutative and lv > rv:
                            continue

                        result = op.apply(lv, rv)
                        if result is None:
                            continue
                        if not _in_range(result, config):
                            continue
                        if result not in level_n and not any(result in lev for lev in levels):
                            level_n[result] = BinaryExpr(
                                op=op.symbol,
                                left=l_node,
                                right=r_node,
                                value=result,
                            )

                        # Paired byproduct (e.g. division also yields remainder for free)
                        if op.secondary_symbol:
                            secondary = op.apply_secondary(lv, rv)
                            if (
                                secondary is not None
                                and _in_range(secondary, config)
                                and secondary not in level_n
                                and not any(secondary in lev for lev in levels)
                            ):
                                level_n[secondary] = BinaryExpr(
                                    op=op.secondary_symbol,
                                    left=l_node,
                                    right=r_node,
                                    value=secondary,
                                )

        levels.append(level_n)
        total_values += len(level_n)
        ls = LevelStats(n, len(level_n))
        stats.append(ls)
        yield ls

        if config.target in level_n:
            yield SearchResult(
                found=True,
                node=level_n[config.target],
                ops_used=n,
                total_values=total_values,
                levels_stats=stats,
            )
            return

    yield SearchResult(
        found=False,
        node=None,
        ops_used=config.max_ops,
        total_values=total_values,
        levels_stats=stats,
    )
