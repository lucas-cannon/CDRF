---
title: Mass and inertia
tags: [leaf]
---
> **Lives in:** the [[Concepts/Space/index|space]], on a [[Concepts/Space/Node types/index|node type]].

## Summary
A part's mass comes one of two ways. Usually from its shapes: each weighs its volume times its density, as if solid.
The walker's plastic knee gets heavier as it gets longer, with nothing written but that it is a rigid body:

```json
"Knee": {"materials": {"shapes": {"link": {"material": "plastic"}}}, "rigid_body": {}, …}
```

Or the part states its mass and inertia outright, which is what you do when you've weighed the real thing. An
illustration:

```json
"mass": {"total": 0.023, "com": [0, 0, 0.015], "inertia": {"ixx": 3.5e-6, "iyy": 3.5e-6, "izz": 2e-6}}
```

## Details
- **Stated** (`mass`). The part has exactly that `total`, centre of mass `com` (in the node frame) and `inertia`
  (about the centre of mass, along the node's axes), whatever its shapes. `com` defaults to the node's origin, and
  with no `inertia` the part is a point mass.
- **From shapes** (`rigid_body`). Each shape that collides counts `density × volume`, filled evenly. Where two
  overlap, both count.
  - The density is `rigid_body.density` for the whole body, else the shape's [[Concepts/Space/Materials|material]]'s.
  - `"solid": "visual"` fills the shapes that are drawn instead.
  - A mesh is filled as its convex hull when it collides as one, else as it is, and it must then be closed.
- **The result** is `rigid_body.inertial`: `mass`, `com` and `inertia`. In Python,
  `robot.element("nodes", "l0").field("rigid_body.inertial")["mass"]` is 0.00656 kg for the walker's 5 cm knee.
- **A part whose size varies** states its mass in expressions, or takes it from its shapes. Format 4.0 had rules
  (`scaling`) for how a stated mass follows a mesh's scale.

## Rules
- A rigid body must have a mass of more than 0. A shape that counts, with no density from anywhere, is refused.
- An inertia that no real body has is refused.

## In simulators
CDRF works out mass and inertia itself, and the [[MJCF converter]] always writes them out. MuJoCo takes no inertia of
0: a point mass gets 1e-10 kg·m², a reported default. The converters for VSim and URDF are not on this branch.

## Reference
- [[Specification/19 Mass|§22 Mass]]
- [[Specification/22 Rigid body#25.2 Mass|§25.2 Mass]]

## Relates To
- [[Concepts/Space/Node types/Body/index|Body]]: parent
- [[Concepts/Space/Materials|Materials]]: density
- [[Concepts/Space/Node types/Body/Shapes|Shapes]]: what has volume
