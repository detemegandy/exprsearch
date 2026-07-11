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
- **Belts cannot pass through machine cells.** Routes must go around machines.
- Split 2-way (each gets ½) or 3-way (each gets ⅓). Lossless and perfectly balanced.
- **Equal N-way split only possible when N = 2^a × 3^b** (e.g. 2, 3, 4, 6, 8, 9, 12, …).
- Merge: output capped at 8/s; back-pressure if over capacity.
- Different integers can share a belt lane. Bridges (yellow) allow belt crossings.

### Extractors
- Placed on a fixed source node; outputs one integer value, up to 12 belt lanes.
- **Available source integers: 1–9 only.** No 0 node, no 10 node.
- **~4 nodes per value per 500×500 area.** Distance from extractor to machine does not affect throughput; only belt distance from human config panel to HOME matters for reconfiguration lag.

### Machines

**Belt rules for all machines:**
- **Both inputs must be filled (rate > 0) for the machine to produce output.**
- An empty input = machine output rate = 0 (chain stops).
- Output rate = min(rate_A, rate_B).

| Machine | Shape | Throughput | Color | Notes |
|---------|-------|-----------|-------|-------|
| Adder | 2×2 cells | 2/s per machine | Green | Inputs: two sides; output: third side |
| Multiplier | 4×1 cells | 0.8/s per machine | Blue | Inputs at outside ends (E/W); output from middle (N/S) |
| Subtractor | 4×4 L-shape | 1/s per machine | Magenta | 4×4 bbox minus one 2×2 corner; output at inner corner |

**Multiplier detail (4×1 horizontal):**
```
← A_in | body | body | B_in →
           ↓ output (south)
```
- Input A: enters WEST face of leftmost cell
- Input B: enters EAST face of rightmost cell
- Output: exits SOUTH (or NORTH) face of middle cells 1–2

**Subtractor detail (4×4 L-shape, one 2×2 quadrant missing):**
```
[arm_A][arm_A][      ][      ]
[arm_A][arm_A][      ][      ]  ← missing top-right 2×2 quadrant
[body ][body ][body  ][arm_B ]
[body ][body ][body  ][arm_B ]
```
- Input A: top arm (top-left 2×2 quadrant)
- Input B: right arm (right column, bottom 2 rows)
- Output: exits at inner corner (east face of col 1 / south face of row 1)
- Computes: A − B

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
10  = ext(2) × ext(5)   [1 multiplier — first step of PV generator]
100 = 10 × 10
...
10⁹ = 10 × 10⁸          [8th multiplier step]
```
9 multiplications total. PV generator built once per face.

### Zero digit solution
No 0 extractor. Must use subtractor: `ext(1) − ext(1) = 0` at 1/s.

For a zero-digit column to match chain throughput (7.2/s):
- Need 7.2/s of zeros feeding 9 multipliers (each gets 0.8/s)
- 8 subtractors each at 1/s → merged 8/s → split 9-way → 0.89/s → each mult runs at 0.8/s → 9 × 0.8 = 7.2/s ✓
- **Cost: 8 subtractors per zero-digit column per chain**
- Worst case (9 zero digits, e.g. target = 3): 72 subtractors
- Average case (~2 zeros per number): 16 subtractors per chain

### Chain module (one per target number)
- **9 parallel multipliers per digit column** (= 3-way × 3-way split = 9 equal sub-belts)
  - 9 × 0.8/s = 7.2/s per digit column (each multiplier saturated at 0.8/s by split inputs)
- **Width per digit column:** 9 multipliers × 4 cells + 8 gaps × 1 cell = 44 cells
- **Total chain width:** 10 cols × 44 = 440 cells wide — fits in 512 ✓
- **Chain depth:** split tree (~4D) + multiplier row (1D) + merge (~4D) + adder tree (~14D) ≈ 25D
- Config panel at ~28 cells from HOME (3 + 25)
- **Lag from config change to HOME:** ~25 cells
- Each chain pasted individually (440W fits in 512 per copy)
- Chain throughput: **7.2/s** → 500k items in ~69,400 s ≈ 19.3 hours

### Belt allocation (standard build — 16 targets)
| Category | Chains | HOME slots | Throughput |
|----------|--------|-----------|-----------|
| Normal numbers | 15 | 15 × 1 | 108/s |
| Priority number | 1 (4 output belts) | 4 | 28.8/s |
| **Total** | **16** | **19/24** | **136.8/s** |

Priority ratio: 28.8 / (108/15) = **4:1 exactly**. 5 HOME slots unused.

### Build order (small modules first)
1. **Multiplier (4×1):** lay one by hand
2. **Tile 9× → digit column multiplier row** (with 1-cell gaps: 44W × 1D)
3. **Add 9-way split tree above** (3×3 levels: ~4D)
4. **Add 9-to-1 merge below** (~4D)  
5. **Digit column module complete:** 44W × ~9D
6. **Tile 10× → full multiplier level:** 440W × 9D
7. **Adder bank (5 adders, 10W × 2D):** lay one by hand
8. **Stack 4 adder levels** (L1-L4) below multiplier level
9. **Add config panel and output belt → complete 440W × ~25D chain template**
10. **Zero module (8 subtractors → zero belt):** built once per chain
11. Paste chain ×16
12. **Place value generator** (9 steps): built once, rotated for each face

### Layout orientation
Chains on **north and south faces only** (chains flow N-S, config panels at y ≈ ±28).
E/W face chains would need 90° rotation, pushing config panels to x ≈ ±(3+25) ≈ ±28 — actually this is fine! Since depth is only ~25, rotating for E/W faces places the config panel at x = ±28, which is close. **All 4 faces are viable.** 8 chains per face, or distribute 15+4 across faces as needed.
