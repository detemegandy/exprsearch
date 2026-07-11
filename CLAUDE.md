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
- Merge: output capped at 8/s; back-pressure if over capacity.
- Different integers can share a belt lane. Bridges allow crossings.

### Extractors
- Placed on a fixed source node; outputs one integer value, up to 12 belt lanes.
- Available source integers: **0, 1–9, and 10**. 20+ nodes per value in any 500×500 area.

### Machines (only adder and multiplier are used in this design)
| Machine | Shape | Throughput | Notes |
|---------|-------|-----------|-------|
| Adder | 2×2 cells | 2/s per machine | Use 5 in parallel (4+1 buffer) for 8/s |
| Multiplier | 4×1 cells | 0.8/s per machine | Use 10 in parallel for 8/s |

**Multiplier layout:** `[A_in][body][body][B_in]` — inputs at outside ends (cells 0 and 3), output exits perpendicular from middle cells (1–2). With routing belts (B bridges over A, output bridges over both), forms a **4×4 tilable block**.

### Copy-paste
- Max zone: 512×512 cells per copy.
- Rotations: 0°, 90°, 180°, 270°. No reflection.
- Tiling: a copy smaller than 512 can be re-stamped at multiples of its own dimension (total ≤ 512).

---

## Design decisions

### Decimal decomposition
Each chain computes `T = Σ dₖ × 10ᵏ` continuously. Reconnecting digit extractor belts at the config panel changes the target.

- **Zero digit**: extractor on `0` node (no subtractor needed).
- **Place values**: extractor(10) feeds the PV generator. `10² = ext(10)×ext(10)`, `10³ = ext(10)×10²`, …, `10⁹ = ext(10)×10⁸`. **8 multiplications** (not 9).

### Chain module (one per target number)
- **Size: 400W × ~20D cells**
  - Multiplier level: 10 digit columns × 10 parallel 4×4 blocks = 400W × 4D
  - Adder tree (4 levels at 2D each + routing): ~14D
  - Config panel + output: 2D
- Config panel sits ~23 cells from HOME centre (3 + 20).
- Lag from human reconnection to HOME: ~20 cells.
- Each chain is one copy-paste (not tiled with neighbours).

### Belt allocation (standard build — 16 targets)
| Category | Chains | HOME slots | Throughput |
|----------|--------|-----------|-----------|
| Normal numbers | 15 | 15 × 1 | 120/s |
| Priority number | 1 (4 output belts) | 4 | 32/s |
| **Total** | **16** | **19/24** | **152/s** |

Priority ratio: **4:1 exactly**. 5 HOME slots unused.
Expanding: paste 3 more normal chains → 19 chains, 22/24 slots, 176/s.

### Build order (small modules first)
1. **4×4 multiplier block** (hand-build) → tile ×10 → 40×4 digit column bank → tile ×10 → 400×4 multiplier level
2. **10×2 adder bank** (5 adders, hand-build) → assemble 4 adder levels
3. Wire config panel → complete **400×20 chain template**
4. Paste chain ×16 (standard) or ×19 (expanded)
5. **Place value generator** (40×32, hand-build) → rotate for each face

### Layout orientation
Chains on **north and south faces only** (chains flow N-S, config panels at y = ±23). Rotating chains for E/W faces would push config panels to x = ±403, too far from extractors.
