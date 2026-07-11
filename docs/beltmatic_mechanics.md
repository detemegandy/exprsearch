# Beltmatic Game Mechanics

Complete reference for the mechanics relevant to designing a decimal number production machine.

---

## Grid

- The game world is a 2D integer grid.
- Cells are addressed as `(x, y)` with positive Y = north, positive X = east.
- **HOME** (the sink) is centred at `(0, 0)` occupying `x ∈ [-3, 3]`, `y ∈ [-3, 3]` (6×6 cells, corners at `(±3, ±3)`).

---

## Belts

- Belts run along grid edges in cardinal directions (N/S/E/W).
- **Maximum throughput: 8 items/second per belt lane.**
- Items on a belt are whole integers; a belt can carry any integer.
- A belt **cannot overlap** another belt. Belts cross via **bridges** (one bridge per crossing).
- A single belt lane can carry different integer values in sequence — HOME accepts any mix.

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
- Source nodes are scattered randomly, but **there are 20+ nodes per integer value in a 500×500 area**, so any digit (0–9, and 10) can be placed near any part of the machine.
- Available source integers: `0`, `1` through `9`, and `10`.

---

## Arithmetic Machines

Binary operation machines take two input belt lanes and produce one output belt lane.
Output rate: `min(rate_A, rate_B)`.

Only **adders** and **multipliers** are used in this machine. No subtractors, no dividers.

### Adder

- **Shape: 2×2 cells.**
- **Throughput: 2 items/second per machine.**
- For 8/s: use **4 adders in parallel** (4 × 2 = 8/s). Add **1 extra** = **5 total** per 8/s addition step.
- One adder bank (5 side by side): **10W × 2D cells**.

### Multiplier

- **Shape: 4×1 cells.**
- Cell layout: `[A_in][body][body][B_in]`
  - Inputs at outside ends (cells 0 and 3).
  - Output exits perpendicular from middle cells (1–2), pointing N or S.
- **Throughput: 0.8 items/second per machine.**
- For 8/s: use **10 multipliers in parallel** (10 × 0.8 = 8/s).
- With routing belts (A belt direct, B belt bridges over A, output bridges over A+B), each unit forms a **4×4 tilable block**.
- One digit-column multiplier bank (10 units): **40W × 4D cells**.

### Zero source

Place an extractor on a `0` source node. No arithmetic needed.

### Place value generators

`10` is available directly from an extractor on a `10` source node. Build higher place values:

```
10¹ = extractor(10)                 [no multiplication needed]
10² = extractor(10) × extractor(10) [1 multiplier]
10³ = extractor(10) × 10²           [1 multiplier]
...
10⁹ = extractor(10) × 10⁸          [1 multiplier]
```

8 multiplications total. One shared place value generator per machine face (rotated with that face).

---

## HOME (Sink)

- **Size: 6×6 cells.** Centred at origin.
- **24 belt input slots** (6 per face × 4 faces).
- **Accepts any mix of integers on any belt lane.**
- **Maximum throughput: 192 items/second** (24 lanes × 8/s).
- At any time the machine serves up to **21 distinct target numbers** (full 24-chain build).
- One target is the **priority number**, which gets 4 dedicated HOME slots (4× throughput).

### Belt allocation

| Build option | Chains | HOME belts | Throughput | Targets served |
|--------------|--------|-----------|-----------|---------------|
| Minimal | 19 | 19/24 | 152/s | 16 (15 normal + 1 priority) |
| +3 normal | 22 | 22/24 | 176/s | 19 (18 normal + 1 priority) |
| **Full** | **24** | **24/24** | **192/s** | **21 (20 normal + 1 priority)** |

All options preserve exact **4:1 priority ratio** (4 priority belts, 1 belt per normal chain).
Full build recommended: same chain template for all options, only more pastes needed.

---

## Target numbers

- Range: `1` to `2^32 − 1 = 4,294,967,295` (up to 10 decimal digits).
- A typical batch requires **500k of each number** before switching.
- At 8/s per normal chain: 500,000 ÷ 8 ≈ **17.4 hours per batch**.
- Batch time is dominated by the slowest chain, not routing latency.

---

## Copy-Paste

- **Zone: 512×512 cells** maximum per copy operation.
- **Rotation: 90° increments** (0°, 90°, 180°, 270°).
- **No reflection / mirroring.**
- **Tiling**: if the pasted region is smaller than 512 in a direction, the paste can be dragged and re-stamped at integer multiples of the region's dimension in that direction (total ≤ 512).
  - Example: a 40-wide module can be tiled at x = 0, 40, 80, …, 480 (up to 12 copies).

### Small-module build strategy (hand-build smallest unit, tile upward)

| Module | Size | How to reuse |
|--------|------|-------------|
| Single multiplier block | 4×4 | Tile ×10 → digit column mult bank (40×4) |
| Digit column mult bank | 40×4 | Tile ×10 → full multiplier level (400×4) |
| Adder bank (5 adders) | 10×2 | Paste ×5 → one adder level (50×2) |
| Full chain | 400×20 | Paste ×21 for all chains (each separately) |
| Place value generator | ~48×32 | Rotate ×4 for all faces |
