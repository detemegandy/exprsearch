# Beltmatic Decimal Factory

This repo designs a machine in the game [Beltmatic](https://store.steampowered.com/app/2282450/Beltmatic/) that continuously produces 16 target integers and routes them to HOME.

Full mechanics: `docs/beltmatic_mechanics.md` | Machine design: `docs/machine_design/overview.md`

---

## Game mechanics quick reference

### Grid and HOME
- 2D integer grid. Positive Y = north, positive X = east.
- **HOME** (sink): 6×6 cells centred at (0,0), corners at (±3, ±3).
  - 24 belt input slots (6 per face × 4 faces).
  - Max throughput: 192/s (24 lanes × 8/s). Accepts any integer mix on any lane.
  - Always demanding 16 distinct target integers simultaneously.
  - One target is **priority**: gets 4× the throughput of a normal number.

### Belts
- Max 8 items/second per belt lane.
- Split 2-way (each gets ½) or 3-way (each gets ⅓). Lossless and perfectly balanced.
- **Equal N-way split only possible when N = 2^a × 3^b** (e.g. 2,3,4,6,8,9,12,…). 10-way equal split is impossible.
- Merge: output capped at 8/s; back-pressure if over capacity.
- Different integers can share a belt lane. Bridges allow crossings.

### Extractors
- Placed on a fixed source node; outputs one integer value, up to 12 belt lanes.
- **Available source integers: 1–9 only.** No 0 node, no 10 node.
- **~4 nodes per value per 500×500 area.** Distance from extractor to machine does not affect quality; only the belt distance from human config panel to HOME matters for lag.

### Machines (only adder and multiplier are used in this design)
| Machine | Shape | Throughput | Notes |
|---------|-------|-----------|-------|
| Adder | 2×2 cells | 2/s per machine | 5 in parallel (4+1 buffer) for 8/s |
| Multiplier | 4×1 cells | 0.8/s per machine | 12 in parallel (12-way split) for 8/s |

**Multiplier layout:** `[A_in][body][body][B_in]` — inputs at outside ends (cells 0 and 3), output exits perpendicular from middle cells (1–2). With routing belts (B bridges over A, output bridges over both), forms a **4×4 tilable block**.

### Copy-paste
- Max zone: 512×512 cells per copy.
- Rotations: 0°, 90°, 180°, 270°. No reflection.
- Tiling: a copy smaller than 512 can be re-stamped at multiples of its own dimension (total ≤ 512).

---

## Design decisions

### Decimal decomposition
Each chain computes `T = Σ dₖ × 10ᵏ` continuously. Reconnecting digit extractor belts at the config panel changes the target.

### Place values
Only 1–9 extractors exist. `10` must be computed:

```
10  = ext(2) × ext(5)               [1 multiplier]
100 = 10 × 10                        [1 multiplier]
...
10⁹ = 10 × 10⁸                      [1 multiplier]
```

9 multiplications total (one more step than if ext(10) were available).

### Zero digit — OPEN PROBLEM
No 0 extractor exists. All arithmetic combinations of 1–9 with + and × yield results ≥ 1. **Zero is unproducible** without a subtractor. This means zero-digit columns cannot contribute 0 × 10ᵏ = 0 to the sum. Possible resolutions:
- If the game treats a disconnected adder input as 0 (pass-through), leave zero columns unconnected.
- Otherwise, rethink the adder tree structure so disconnected inputs are skipped.

### Chain module (one per target number)
- **Size: 480W × ~25D cells** (updated from earlier estimates)
  - 12-way split tree for each digit column: ~4D
  - Multiplier level: 10 cols × 12 parallel × 4×4 blocks = 480W × 4D
  - Output merge tree per digit column: ~3D
  - Adder tree (4 levels × 2D + routing): ~14D
  - Config panel: 1D
- Config panel sits ~28 cells from HOME centre (3 + 25).
- Lag from human reconnection to HOME: ~25 cells.
- Each chain is one copy-paste (not tiled with neighbours).

### Why 12 parallel multipliers (not 10)
Equal 10-way belt split is impossible (10 ≠ 2^a × 3^b). Use 12-way split (= 3 × 2 × 2):
- 12 multipliers each receive 8/12 = 0.667/s input (below their 0.8/s max)
- 12 × 0.667 = **8/s output** — full belt utilisation ✓
- 12 × 4 = 48W per digit column. 10 columns × 48 = 480W total — fits in 512 ✓

### Belt allocation (standard build — 16 targets)
| Category | Chains | HOME slots | Throughput |
|----------|--------|-----------|-----------|
| Normal numbers | 15 | 15 × 1 | 120/s |
| Priority number | 1 (4 output belts) | 4 | 32/s |
| **Total** | **16** | **19/24** | **152/s** |

Priority ratio: **4:1 exactly**. 5 HOME slots unused.

### Build order (small modules first)
1. **4×4 multiplier block** (hand-build) → tile ×12 → one digit column mult bank → tile ×10 → full 480W multiplier level
2. **12-way split tree** (hand-build, ~4D) → reuse for each digit column input
3. **10×2 adder bank** (5 adders, hand-build) → assemble 4 adder levels
4. Wire config panel + output belt → complete **480×25 chain template**
5. Paste chain ×16
6. **Place value generator** (hand-build, ~9 multiplier steps) — shared across all chains on one face

### Layout orientation
Chains on **north and south faces only** (chains flow N-S, config panels at y ≈ ±28).
E/W face chains would require 90° rotation, pushing config panels to x ≈ ±403. Not practical.
