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
[Extractors 1–9]  →  [Config Panel]  →  [Multipliers]  →  [Adder Tree]  →  [Sink]
                           ↑
                  [Place Value Generators: 10¹…10⁹]
```

---

## Config panel

- **16 rows** (one per chain) × **10 columns** (one per decimal digit position: 10⁰ to 10⁹).
- Each cell is one belt connection point.
- **To set chain N to target T:** for each digit position k, connect the extractor for digit d_k to cell (N, k). Leave cells for zero digits connected to the zero source (1−1=0).
- Priority chain is always row 1 (hardwired at 4× throughput via 4 parallel copies).

### Worked example: chain 3 = 10,500,298

| Position | 10⁷ | 10⁶ | 10⁵ | 10⁴ | 10³ | 10² | 10¹ | 10⁰ |
|----------|-----|-----|-----|-----|-----|-----|-----|-----|
| Digit    | 1   | 0   | 5   | 0   | 0   | 2   | 9   | 8   |
| Connect  | ext(1) | 0-src | ext(5) | 0-src | 0-src | ext(2) | ext(9) | ext(8) |

---

## Single chain internals (10W × 6D block)

```
y+5  [Config panel]   col0  col1  col2  col3  col4  col5  col6  col7  col8  col9
y+4  [Multipliers]    d0×1  d1×10 d2×100 ...                              d9×10⁹
y+3  [Add pairs L1]   s01        s23        s45        s67        s89
y+2  [Add groups L2]  s0123                 s4567                 (s89 pass)
y+1  [Reduce L3]      s01234567             s89
y+0  [Final add L4]   ← target number out →
```

- **Depth: 6 levels** from config panel to output.
- **Lag from human input to sink: 6 belt squares** (config panel → output belt → sink face).
- Each level reduces the width: 10 → 10 → 5 → 3 → 2 → 1.

---

## Place value generators

Chain of multiplications, built once per face and rotated with the face block:

```
ext(2) × ext(5) = 10
10 × 10 = 100
10 × 100 = 1000
...
10 × 10⁸ = 10⁹
```

9 machines total. Feeds into the multiplier row (L1) of each chain in the face block.

---

## Layout (copy-paste optimised)

| Face | Chains | x range | y range | Rotation |
|------|--------|---------|---------|----------|
| North | 4 normal | −20..20 | 4..9 | 0° |
| South | 4 normal | −20..20 | −9..−4 | 180° |
| East | 4 normal | 4..9 | −20..20 | 90° CW |
| West | 4 (priority) | −9..−4 | −20..20 | 270° CW |

Config panels sit at distance **9 cells from origin** (3 sink half-width + 6 pipeline depth).

### Build order

1. Build 1 chain module (10×6) — the only manual step
2. Tile ×4 → 40×6 face block (3 drag-pastes)
3. Place north block at y = 4..9
4. Rotate 180° → place south block at y = −9..−4
5. Rotate 90° → place east block at x = 4..9
6. Rotate 270° → place west block at x = −9..−4 (wire all 4 west chains to same number = priority)
7. Build + rotate PV generator module × 4
8. Wire digit extractors to config panels (local extractors, one zone per face)

---

## Output routing

19 output belts: 15 normal × 1 belt + priority × 4 belts.
- North face: 4 outputs, at x positions aligned to 4 of the 6 north sink inputs
- South face: 4 outputs
- East face: 4 outputs
- West face: 4 outputs (priority)
- 5 sink slots remain empty

Throughput: 19 × 8 = **152/s**. Priority ratio: 4:1 exactly.

---

## Open design questions

- [ ] Exact cell layout inside the 10×6 chain module (belt routing, machine placement)
- [ ] How place value feed belts enter the module without collision (must work for all 4 rotations)
- [ ] Output belt routing: east/west chain outputs need horizontal routing to reach aligned sink inputs
- [ ] Zero source placement within module
