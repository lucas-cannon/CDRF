---
title: "§24 Contact"
tags: [leaf]
---
<!-- wiki -->
## Summary
The `contact` schema: friction, bounce and softness where two shapes touch, stated for a material or for one shape.
<!-- /wiki -->
## 24. Contact

`contact` is a standard schema (§14), version 1.0. It builds on `graph`, `shapes` and `materials`. Which shapes can touch is said by
`collision` (§21).

### 24.1 Surfaces

| Field | On | Value | Default | Meaning |
|---|---|---|---|---|
| `contact.surface` | a material (§23) | surface | `{}` | how shapes of it touch |
| `contact.shapes` | a node type | shape name (§19) → surface | `{}` | what one shape has instead |

A **surface** has:

| Field | Value | Default | Meaning |
|---|---|---|---|
| `friction.static` | ≥ 0 | not stated * | coefficient before it slips |
| `friction.dynamic` | ≥ 0 | not stated | coefficient while it slips |
| `friction.torsional` | ≥ 0, m | not stated | resistance to spinning on the spot |
| `friction.rolling` | ≥ 0, m | not stated | resistance to rolling |
| `restitution` | 0 … 1 | not stated | bounce |
| `stiffness` | ≥ 0, N/m | not stated | spring of a soft contact |
| `damping` | ≥ 0, N·s/m | not stated | damper of a soft contact |
| `margin` | ≥ 0, m | not stated | distance at which contact starts |

\* What is not stated takes the simulator's own value, or its converter's, which the converter **must** report (§11.4).

```json
"material_types": {"plastic": {"contact": {"surface": {"friction": {"static": 1, "dynamic": 1}, "restitution": 0}}}},
"node_types": {"Foot/Flat": {"contact": {"shapes": {"sole": {"friction": {"static": 1.5, "dynamic": 1.2}}}}}}
```

1. How the surfaces of two shapes that touch combine is up to the simulator.
2. There are no settings here for one simulator only. (Format 4.0 had `mujoco` and `vsim`.)

### 24.2 The surface of a shape

On a node type, worked out and never written (§14.4):

| Field | Value | Meaning |
|---|---|---|
| `contact.surfaces` | shape name → surface | each shape with a material or a surface of its own |

Each of `friction`, `restitution`, `stiffness`, `damping` and `margin` is the shape's own where it states one, else its material's.
`friction` is taken whole: a shape that states only `dynamic` drops the material's other coefficients.
<!-- wiki -->

## Relates To
- [[Specification/index|Specification]]: parent
- [[Specification/20 Materials|§23 Materials]]: the materials it puts data on
- [[Specification/18 Collision|§21 Collision]]: which shapes can touch
- [[Concepts/Space/Materials|Materials]]: in plain words
<!-- /wiki -->
