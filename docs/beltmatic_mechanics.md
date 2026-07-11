# Beltmatic Game Mechanics

Complete reference for the mechanics relevant to designing a decimal number production machine.

---

## Grid

- The game world is a 2D integer grid.
- Cells are addressed as `(x, y)` with positive Y = north, positive X = east.
- The sink in the reference machine is centred at `(0, 0)` occupying `x ∈ [-3, 3]`, `y ∈ [-3, 3]` (6×6 cells, corners at `(±3, ±3)`).

---

## Belts

- Belts run along grid edges in cardinal directions (N/S/E/W).
- **Maximum throughput: 8 items/second per belt lane.**
- Items on a belt are whole integers; a belt can carry any integer (including negative intermediates).
- A belt **cannot overlap** another belt. Belts cross via **bridges** (one bridge per crossing; costs one extra cell of height).
- A single belt lane can carry different integer values in sequence — the sink accepts any mix.

### Splitting

A belt can be forked into **2** or **3** equal sub-streams (throughput split evenly):

| Split | Each output gets |
|-------|-----------------|
| 2-way | 1/2 of input rate |
| 3-way | 1/3 of input rate |

Splits are lossless and perfectly balanced.

### Merging

When multiple belts merge into one output belt:
- The output belt receives items from all inputs, up to its 8/s capacity.
- If total input rate ≤ 8/s: all items flow through (no back-pressure).
- If total input rate > 8/s: the output is capped at 8/s and **back-pressure propagates upstream**, slowing all inputs equally.
- A merger is perfectly balanced: each contributing input gets an equal share of the output capacity.

---

## Extractors

- An extractor is placed on a **source number node** in the game world.
- Each extractor produces **one fixed integer** (the node's value). The number cannot be changed once placed; to change, place a different extractor elsewhere.
- Each extractor produces **up to 12 belt lanes** of output simultaneously.
- Source nodes are scattered randomly, but **there are 20+ nodes per integer value in a 500×500 area**, so any digit (1–9) can effectively be placed near any part of the machine.
- Available source integers: `1` through `9` (and `0` via arithmetic — see below).

---

## Arithmetic Machines

Binary operation machines take two input belt lanes and produce one output belt lane:

| Machine | Output |
|---------|--------|
| Adder | A + B |
| Subtractor | A − B |
| Multiplier | A × B |
| Divider | A ÷ B (integer division) |

- Rate: output rate = `min(rate_A, rate_B)`.
- Intermediates can be **negative** (useful for building zero: `1 − 1 = 0`).
- The game does **not** allow negative values to enter the sink; keep all sink-bound outputs ≥ 1.

### Zero source

`1 − 1 = 0` — one subtractor machine produces a permanent zero stream. Used as the default "digit not connected" value in the decimal input panel.

### Place value generators

Build the decimal place values as a chain of multiplications from extractors:

```
10  = extractor(2) × extractor(5)   [or extractor(9) + extractor(1)]
100 = 10 × 10
1000 = 10 × 100
...
10^9 = 10 × 10^8
```

9 multiplications total for 10¹ through 10⁹. One shared chain per machine face (rotated with that face).

---

## Sink

- **Size: 6×6 cells.**
- **24 belt input slots** (6 per face × 4 faces).
- **Accepts any mix of integers on any belt lane** — a single belt can carry 25, then 290, then 8, all going to the same sink slot.
- **Maximum throughput: 192 items/second** (24 lanes × 8/s per lane).
- The sink tracks totals per integer value; it does not care which belt lane delivers a given value.
- At any time the sink is demanding **16 distinct target numbers**.
- One of these 16 numbers is the **priority number**, always at the same configuration slot. Priority gets 4× the throughput of each normal number.

### Belt allocation (simple approach — recommended)

| Category | Chains | Output belts | Throughput |
|----------|--------|-------------|-----------|
| Normal numbers | 15 | 15 × 1 belt | 15 × 8 = 120/s |
| Priority number | 1 (×4 copies) | 4 belts | 32/s |
| **Total** | **16** | **19 belts** | **152/s** |

5 sink slots are left empty. This achieves exactly 4:1 priority ratio.

The full LCM balancer (filling all 24 slots, 192/s) requires ~850 extra machines for a 26% throughput gain — not worth it given that batches take ~17 hours regardless.

---

## Target numbers

- Range: `1` to `2^32 − 1 = 4,294,967,295` (up to 10 decimal digits).
- A typical batch requires **500k of each number** before switching.
- At 8/s per normal chain: 500,000 ÷ 8 = **62,500 seconds ≈ 17.4 hours per batch**.
- Batch time is dominated by the slowest (normal) chain, not routing latency.

---

## Copy-Paste

- **Zone: 512×512 cells** maximum per copy operation.
- **Rotation: 90° increments** (so 0°, 90°, 180°, 270° are all available).
- **No reflection / mirroring.**
- **Tiling**: if the pasted region is smaller than 512 in a direction, the paste can be dragged and re-stamped at integer multiples of the region's dimension in that direction, as long as the total covered length stays ≤ 512.
  - Example: a 10-wide module can be tiled at x = 0, 10, 20, …, 500 (up to 50 copies).

### Implication for machine design

Build **one chain module** (10W × 6D). Rotation gives all four face orientations:

| Rotation | Feeds | Config panel position |
|----------|-------|----------------------|
| 0° | North face | Top of block |
| 90° CW | East face | Right of block |
| 180° | South face | Bottom of block |
| 270° CW | West face | Left of block |

Tile ×4 per face → 4 chains per face × 4 faces = **16 chains built from 1 template**.
