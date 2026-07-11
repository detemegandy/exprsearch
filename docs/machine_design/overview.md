# Decimal Number Machine — Design Overview

This document describes the machine that **replaces** the expression-search approach.
Instead of finding a minimum-operation arithmetic expression for each target number,
this machine encodes the target in decimal and builds it from digit × place-value products.

See also: [`beltmatic_mechanics.md`](../beltmatic_mechanics.md)

---

## Core idea: decimal decomposition

For any target number T with decimal digits d₉d₈…d₁d₀:

```
T = d₉·10⁹ + d₈·10⁸ + … + d₁·10¹ + d₀·10⁰
```

The machine evaluates this sum continuously. Changing a target = reconnecting which digit extractor feeds each column.

---

## Machine pipeline

```
[Extractors 0–9, 10]  →  [Config Panel]  →  [Multipliers]  →  [Adder Tree]  →  [HOME]
                               ↑
                  [Place Value Generators: 10¹…10⁹]
```

---

## Config panel

- **1 row per chain** × **10 columns** (one per decimal digit position: 10⁰ to 10⁹).
- Each cell is one belt connection point.
- **To set chain to target T:** for each digit position k, connect the extractor for digit d_k to column k.
- Zero digits: connect the `0` extractor to that column.
- Priority chain: 4 chains wired identically to the same number, each outputting to its own HOME slot.

### Worked example: chain = 10,500,298

| Position | 10⁷ | 10⁶ | 10⁵ | 10⁴ | 10³ | 10² | 10¹ | 10⁰ |
|----------|-----|-----|-----|-----|-----|-----|-----|-----|
| Digit    | 1   | 0   | 5   | 0   | 0   | 2   | 9   | 8   |
| Connect  | ext(1) | ext(0) | ext(5) | ext(0) | ext(0) | ext(2) | ext(9) | ext(8) |

---

## Single chain internals (400W × ~20D block)

The chain flows from north (config panel) to south (HOME). Each level is one machine row:

```
y+20  [Config panel]   10 connection columns (one per digit position)
      ↕ belt routing
y+16  [Multiplier level]  10 digit columns × 10 parallel × 4×4 tilable blocks
                           = 400 cells wide × 4 cells deep
      ↕ routing
y+13  [Adder L1]       5 pair-additions (cols 0+1, 2+3, 4+5, 6+7, 8+9)
y+11  [Adder L2]       3 additions (merge L1 outputs)
y+9   [Adder L3]       2 additions
y+7   [Adder L4]       1 final addition → single belt out
      ↕ belt to HOME
y+3   HOME north face
```

- **Width: 400 cells** (E-W, due to 10 cols × 10 parallel multipliers × 4-wide block)
- **Depth: ~20 cells** (N-S, config panel to HOME)
- **Lag from human input to HOME: ~20 cells** (pipeline clears after every reconfiguration)
- Each chain is one copy-paste template placed individually (not tiled with adjacent chains).

---

## Machine components per chain

| Component | Count | Notes |
|-----------|-------|-------|
| 4×4 multiplier blocks | 100 | 10 digit cols × 10 parallel |
| Adder banks (5 adders each) | 11 | 5 at L1, 3 at L2, 2 at L3, 1 at L4 |
| Extractor connections | 10 | 1 per digit column (0 extractor for zero digits) |

---

## Place value generators

One shared generator per face. Built once, rotated 90° for each face.

```
10¹ = extractor(10)                 [no multiplication]
10² = extractor(10) × extractor(10) [1 multiplier]
10³ = extractor(10) × 10²           [1 multiplier]
...
10⁹ = extractor(10) × 10⁸          [1 multiplier]
```

8 multiplier stages. 10 parallel per stage for 8/s. One stage: 40W × 4D. Full generator: 40W × 32D.

---

## Belt allocation (16-chain build — standard)

| Category | Chains | HOME slots | Throughput |
|----------|--------|-----------|-----------|
| Normal numbers | 15 | 15 × 1 | 120/s |
| Priority number | 1 (4 output belts) | 4 | 32/s |
| **Total** | **16** | **19/24** | **152/s** |

- Priority ratio: 32 / (120/15) = **4:1 exactly**
- 5 HOME slots unused
- 16 distinct targets served simultaneously

The priority chain produces 4× the throughput of a normal chain: it outputs 4 belts to HOME (not 4 separate chains — 1 chain with 4 parallel output lanes).

### Comparison with expanded builds

| Option | Chains | HOME slots | Throughput | Targets | Priority ratio |
|--------|--------|-----------|-----------|---------|----------------|
| **Standard** | **16** | **19/24** | **152/s** | **16** | **4:1** |
| +3 normal | 19 | 22/24 | 176/s | 19 | 4:1 |
| Full 24 | 20 | 24/24 | 192/s | 20 | 4:1 |

All options use the same 400×20 chain template. Extra builds = extra pastes only.

---

## Layout

Each chain: 400W × 20D. Oriented for the face it feeds.

**North and south faces** (chains flow N-S, natural orientation):
- North: config panels at y = +23 (3 + 20)
- South: config panels at y = −23

E/W faces would require rotating the chain 90°, making it 20W × 400D and placing config panels at x = ±403 — far from extractors. Not recommended. Use N/S faces only, with all 24 chains split across north and south.

### Build order

1. **Build 4×4 multiplier block** by hand (1 multiplier + routing belts). ~10 min.
2. Tile ×10 → 40×4 digit column mult bank.
3. Tile ×10 → 400×4 full multiplier level.
4. **Build 10×2 adder bank** by hand (5 adders side by side).
5. Add 4 adder levels above the multiplier level (paste bank, adjust routing per level).
6. Add config panel inputs at top → complete **400×20 chain template**.
7. Paste chain ×24 (12 on north face, 12 on south face).
8. Build place value generator (40×32), rotate ×2 (north and south).
9. Wire digit extractors to config panels per target number.

---

## Open questions

- [ ] Exact cell-level layout of the 4×4 multiplier block (belt routing detail)
- [ ] How place value feed belts enter the chain module from the side without crossing digit belts
- [ ] Extractor placement: 24 chains span ~4800 cells E-W — confirm 20+ extractor nodes available across that range
- [ ] Priority chain: 4 separate identical chains vs 1 chain with 4-way output splitter?
