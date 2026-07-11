# Archived: Expression-Search Approach

The expression-search solver in `src/exprsearch/` is **superseded** by the decimal
number machine described in `docs/machine_design/overview.md`.

## Why this solver is no longer needed

The solver finds the minimum number of arithmetic operations to reach a target integer
from a set of inputs (1–9). This was useful when building ad-hoc machines for individual
targets. The new approach does not need it because:

- The decimal machine encodes **any** integer up to 2³²−1 directly from its decimal digits.
- Changing a target requires only reconnecting belt lanes on the config panel — no
  expression search, no rebuild of arithmetic chains.
- The per-target build time is O(1) (one reconnect per changed digit), not O(ops) per target.

## What the solver does (for reference)

- Takes a set of input numbers and a target integer.
- Finds the shortest sequence of `+`, `−`, `×`, `/` operations to reach the target.
- All intermediates are kept non-negative (matching Beltmatic belt constraints).
- Runs as a persistent TUI; results are cached across sessions.

## Status

The code is kept as-is for historical reference. It is not maintained going forward.
