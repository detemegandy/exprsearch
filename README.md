# exprsearch

Optimal solver for [Beltmatic](https://store.steampowered.com/app/2282450/Beltmatic/) — finds the **minimum number of binary operations** needed to reach a target integer from a set of input numbers.

Runs as a persistent terminal UI: add multiple targets, toggle operators, and edit inputs on the fly. All intermediates are kept non-negative (matching Beltmatic's belt constraints), and your session is saved automatically.

---

## Screenshot

![exprsearch TUI](screenshots/main.svg)

*Left panel: operator toggles and input set. Right panel: targets solved in ascending order with minimum-op expressions.*

---

## Installation

Requires Python 3.12+. Install with [uv](https://docs.astral.sh/uv/):

```bash
git clone https://github.com/detemegandy/exprsearch
cd exprsearch
uv sync
```

---

## Usage

### Interactive TUI (default)

```bash
uv run exprsearch
```

Restores your last session automatically. Targets are solved in ascending order in a background thread. Changing any config option re-solves all targets immediately.

#### Pre-load targets or config from the command line

```bash
# Open TUI with targets pre-loaded
uv run exprsearch --target 29 --target 301 --target 619

# Override operators and inputs
uv run exprsearch --target 1000 --inputs "1-9" --ops "+,-,*,/"

# Override max search depth
uv run exprsearch --max-ops 12
```

CLI flags override the saved session for that run only; the session is updated when you quit.

### Batch / non-interactive mode

```bash
uv run exprsearch --no-tui --target 301 --inputs "1-9" --ops "+,-,*"
uv run exprsearch --no-tui --target 301 --target 619 --inputs "1-9" --save results.json
```

---

## Key bindings

| Key | Action |
|-----|--------|
| `a` | Add a new target |
| `d` / `Delete` / `Backspace` | Remove the selected target |
| `e` | Edit the input set |
| `Space` | Toggle the focused operator checkbox |
| `↑` / `↓` | Navigate the solutions table |
| `Tab` / `Shift+Tab` | Move focus between panels |
| `q` | Quit (session saved automatically) |

---

## Operators

| Symbol | Operation | Notes |
|--------|-----------|-------|
| `+` | Addition | Commutative |
| `-` | Subtraction | Result must be ≥ 0 |
| `*` | Multiplication | Commutative |
| `/` | Division | Outputs **both** quotient (`a/b`) and remainder (`a%b`) for the cost of one operation — matching Beltmatic's division building |
| `^` | Exponentiation | Exponents capped at 20 |
| `%` | Modulo (standalone) | Use when modulo has a separate cost |

> **Division note:** enabling `/` gives both `floor(a÷b)` and `a mod b` simultaneously for free, because Beltmatic's division building has two output belts.

---

## Division example

![exprsearch with division enabled](screenshots/division.svg)

---

## Algorithm

**Iterative-deepening DP** (breadth-first over operation count):

- `levels[i]` maps every integer value reachable in exactly `i` operations to its cheapest expression.
- Level 0 = the raw inputs.
- To build level `n`: for every budget split `(left_ops + right_ops + 1 = n)`, enumerate all value pairs from those levels, apply every enabled operator, and record new values. First-found wins; values already known at a lower level are skipped.
- Division adds both the quotient and remainder to the level in a single pass.
- **All intermediates must be ≥ 0** — negative values are discarded, matching Beltmatic's non-negative belt constraint.
- Commutative operators (`+`, `*`) skip `(a, b)` when `a > b`, halving their search space.
- Search stops the moment the target appears at the current level — this is provably the minimum op count.

### Complexity

| Factor | Growth |
|--------|--------|
| Values per level | ≈ O(V² × \|ops\|) |
| Memory | O(V_total) across all levels |
| Worst case | Exponential in `max_ops` |

In practice: inputs 1–9 with +/−/× explore ~20 000 values in under 200 ms for targets reachable in 5 ops.

---

## Session persistence

Config is saved to `~/.config/exprsearch/session.json` on every quit:

```json
{
  "enabled_ops": ["+", "-", "*"],
  "inputs": [1, 2, 3, 4, 5, 6, 7, 8, 9],
  "targets": [29, 301, 619],
  "max_ops": 10,
  "max_abs_value": 10000000
}
```

---

## Development

```bash
uv sync --all-extras
uv run pytest
uv run ruff check src/
```

---

## License

MIT
