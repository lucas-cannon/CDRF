---
title: "§25 Rigid body"
tags: [leaf]
---
<!-- wiki -->
## Summary
The `rigid_body` schema: a part as one rigid body that a simulator can move. It brings a part's shapes and mass together, and works out
the mass from the shapes when none is stated.
<!-- /wiki -->
## 25. Rigid body

`rigid_body` is a standard schema (§14), version 1.0. It builds on `graph`, `shapes`, `visual`, `collision`, `mass` and `materials`.

### 25.1 Fields

On a node type:

| Field | Value | Default | Meaning |
|---|---|---|---|
| `rigid_body.density` | ≥ 0, kg/m³ | its materials' densities | the density of the whole body |
| `rigid_body.solid` | `collision`, `visual` | `"collision"` | which shapes are filled to work out a mass: those that collide or those that are drawn |

```json
"Foot/Flat": {"shapes": {…}, "collision": {"shapes": {"sole": {}}}, "materials": {…}, "rigid_body": {}},
"Bracket": {"shapes": {…}, "visual": {"shapes": {"cad": {}}}, "rigid_body": {"density": 1059, "solid": "visual"}}
```

A node type with `rigid_body` data, `{}` included, is a rigid body, and **must** have a mass of more than 0, stated or worked out. One
without it need not, even if it has shapes: a file for kinematics alone needs no masses.

### 25.2 Mass

On a node type, worked out and never written (§14.4):

| Field | Value | Meaning |
|---|---|---|
| `rigid_body.inertial.mass` | kg | the body's mass |
| `rigid_body.inertial.com` | 3 numbers, m | its centre of mass, in the node frame |
| `rigid_body.inertial.inertia` | 3 rows of 3 numbers, kg·m² | its inertia about the centre of mass, along the node's axes |

1. With `mass` data (§22), it is what that states, and `density` and `solid` do nothing.
2. Without, it is the sum over the shapes `solid` picks, each filled evenly. Where two overlap, both count.
3. A shape's density is `rigid_body.density`, else its material's. A shape with neither is refused. (Format 4.0 took it to
   weigh nothing.)
4. A mesh that collides as its `hull` (§21.1) is filled as its hull. Any other is filled as it is, and **must** be closed, with
   its triangles facing outward. A closed piece inside out is taken away, as a cavity is.
<!-- wiki -->

## Relates To
- [[Specification/index|Specification]]: parent
- [[Specification/16 Shapes|§19 Shapes]] · [[Specification/17 Visual|§20 Visual]] · [[Specification/18 Collision|§21 Collision]] · [[Specification/19 Mass|§22 Mass]] · [[Specification/20 Materials|§23 Materials]]: what it brings together
- [[Concepts/Space/Node types/Body/index|Body]] · [[Mass and inertia]]: in plain words
<!-- /wiki -->
