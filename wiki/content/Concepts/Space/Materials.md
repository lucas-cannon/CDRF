---
title: Materials
tags: [leaf]
---
> **Lives in:** the [[Core/A file|space]], in a section of its own, `material_types`. Shapes name a material; a robot never does.

## Summary
A material says what a shape is made of: how heavy it is for its size, how grippy, how bouncy, how soft on contact.
The walker uses one plastic for everything:

```json
"material_types": {"plastic": {"materials": {"density": 1000},
                               "contact": {"surface": {"friction": {"static": 1.0, "dynamic": 1.0}, "restitution": 0}}}}
```

Each part says which of its shapes are made of it, and the flat foot gives its sole a better grip:

```json
"Foot/Flat": {"materials": {"shapes": {"sole": {"material": "plastic"}}},
              "contact": {"shapes": {"sole": {"friction": {"static": 1.5, "dynamic": 1.2}}}}, …}
```

## Details
Two schemas share the work:

- **`materials`** has the materials themselves, with their **density** (kg/m³), and which one each shape is made of.
  Density gives mass: see [[Mass and inertia]].
- **`contact`** says how a material's **surface** touches others:
  - `friction`: `static` and `dynamic` coefficients, plus `torsional` and `rolling` (in metres);
  - `restitution`: 0 (no bounce) to 1;
  - `stiffness` (N/m) and `damping` (N·s/m) of a soft contact;
  - `margin` (m): how far apart two shapes start to touch.

**One shape's own surface.** `contact.shapes` on a node type gives a shape what it has instead of its material's. Each
entry is replaced on its own, but `friction` is taken whole: overriding it with just `dynamic` drops the material's
`static` too. `contact.surfaces` holds the result for each shape.

A material may have [[Core/Values|Features]] and read [[Core/Values|Parameters]], so a robot can change a density by a parameter.

Format 4.0 also had settings for one simulator on a material, a default material for the space, and elasticity for
[[Not yet ported from format 4.0|deformable bodies]]. None is in format 5.0.

## Rules
- A shape has at most one material. One without says nothing of what it is made of.
- What a surface leaves unstated is not stated: the simulator's own value holds, and the converter reports it.

## In simulators
In MJCF, from the [[MJCF converter]]:

| | Written as |
|---|---|
| density | nothing: every body's mass and inertia are worked out and written |
| friction | `friction`, with `dynamic` (else `static`) as MuJoCo's sliding coefficient. A `static` that differs is dropped. `condim` is set when `torsional` or `rolling` is stated above 0 |
| `stiffness` and `damping` | `solref`, which needs both: one alone is dropped. Reported as emulated, since MuJoCo scales them by mass |
| `margin` | `margin` |
| `restitution` | dropped |

How two touching surfaces combine is up to the simulator. The converters for VSim and URDF are not on this branch.

## Reference
- [[Specification/20 Materials|§23 Materials]]
- [[Specification/21 Contact|§24 Contact]]

## Relates To
- [[Core/A file|Space]]: parent
- [[Concepts/Space/Node types/Body/Shapes|Shapes]]: what names a material
- [[Mass and inertia]]: how density becomes mass
- [[Concepts/Space/Collision|Collision]]: which shapes can touch
- [[Sidecar]]: where reports go
