# exprsearch

Optimal solver for [Beltmatic](https://store.steampowered.com/app/2282450/Beltmatic/) — finds the **minimum number of binary operations** needed to reach a target integer from a set of input numbers.

```
$ exprsearch --target 301 --inputs 1-9 --ops +,-,*
Level 0: 9 unique values
Level 1: 36 unique values
Level 2: 179 unique values
Level 3: 1,072 unique values
Level 4: 5,731 unique values
Level 5: 12,683 unique values
╭──────── SUCCESS ────────╮
│ Target:          301    │
│ Min operations:  5      │
│ Expression:  9*9*4-(8+8+7) │
│ Total values:  19,710   │
│ Elapsed:       0.142s   │
╰─────────────────────────╯
```

## Installation

Requires Python 3.12+. Install with [uv](https://docs.astral.sh/uv/):

```bash
git clone https://github.com/detemegandy/exprsearch
cd exprsearch
uv sync
```

Or install directly:

```bash
uv tool install git+https://github.com/detemegandy/exprsearch
```

## Usage

### Interactive mode

```bash
uv run exprsearch
```

Prompts for target, inputs, operators, and limits.

### Non-interactive mode

```bash
uv run exprsearch --target 301 --inputs "1-9" --ops "+,-,*"
uv run exprsearch --target 1024 --inputs "1-9" --ops "+,-,*,^"
uv run exprsearch --target 999 --inputs "1,3,5,7,9" --max-ops 8
```

### Flags

| Flag | Default | Description |
|---|---|---|
| `--target` / `-t` | (prompt) | Target integer |
| `--inputs` / `-i` | (prompt) | Input numbers — ranges `1-9`, comma or space-separated |
| `--ops` | `+,-,*` | Enabled operators: `+`, `-`, `*`, `/`, `^`, `%` |
| `--max-ops` / `-n` | `10` | Maximum operation depth to search |
| `--max-abs-value` | `10000000` | Discard intermediates beyond this absolute value |
| `--save PATH` | — | Write solution as JSON |
| `--graphviz` | — | Print Graphviz DOT for the expression DAG |

### Operators

| Symbol | Operation | Notes |
|---|---|---|
| `+` | Addition | Commutative |
| `-` | Subtraction | |
| `*` | Multiplication | Commutative |
| `/` | Integer division | Exact only (no remainder) |
| `^` | Exponentiation | Non-negative exponents only |
| `%` | Modulo | |

## Algorithm

**Iterative deepening DP** (breadth-first over operation count):

- `levels[i]` is a dictionary mapping each integer value to the cheapest expression that produces it using exactly `i` binary operations.
- Level 0 contains the raw inputs.
- To compute level `n`: for every split `(left_ops, right_ops)` where `left_ops + right_ops + 1 = n`, enumerate all `(lv, rv)` pairs from those levels, apply every enabled operator, and record new values (deduplication: first-found wins; a value already known at a lower level is skipped).
- Commutative operators (`+`, `*`) skip `(lv, rv)` when `lv > rv` — `A op B` and `B op A` produce the same result, so we only generate one.
- Search stops as soon as the target is found at the current level, which guarantees the minimum operation count.

### Complexity

| Dimension | Growth |
|---|---|
| Values per level | Roughly O(V²·|ops|) where V is the total known values |
| Memory | O(V_total) — all levels kept for lookup |
| Worst case | Exponential in `max_ops` |

In practice, inputs 1–9 with +/−/× explore ~20 000 values in under 200ms for targets reachable in 5 ops.

### Limitations

- Only integer arithmetic (no floats).
- Division requires no remainder.
- Exponentiation is limited by `--max-abs-value`.
- The search is exhaustive at each depth; for very large `max_ops` (> 12) and many operators it may run for a long time or exhaust memory.

## Development

```bash
uv sync --all-extras
uv run pytest
uv run ruff check src/
```

## License

MIT
