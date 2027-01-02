---
title: "§22 Mass"
tags: [leaf]
---
<!-- wiki -->
## Summary
The `mass` schema: a part's mass, centre of mass and inertia, as stated by the author. It needs no shapes.
<!-- /wiki -->
## 22. Mass

`mass` is a standard schema (§14), version 1.0. It builds on `graph` and `frames`. On a node type:

| Field | Value | Default | Meaning |
|---|---|---|---|
| `mass.total` **req** | ≥ 0, kg | — | the part's mass |
| `mass.com` | point (§18.1) | `[0, 0, 0]` | its centre of mass, in the node frame |
| `mass.inertia` | `ixx`, `iyy`, `izz` **req**; `ixy`, `ixz`, `iyz`, default `0`; kg·m² | none: a point mass | its inertia about the centre of mass, along the node's axes |

<!-- snippet: examples/schemas/mass.json | space.node_types.Motor.mass -->
```json
"mass": {
  "total": 0.023,
  "com": [0, 0, 0.015],
  "inertia": {"ixx": 3.5e-6, "iyy": 3.5e-6, "izz": 2e-6}
}
```
<!-- /snippet -->

1. `ixy`, `ixz` and `iyz` are the entries of the inertia matrix, signs included.
2. An inertia that no real body has is refused: no principal moment may be more than the other two together. A part in
   100,000 of the mean of the three is allowed for rounding.
3. A part whose size varies states its mass in expressions. (Format 4.0's `scaling` is gone.) Or it states none, and `rigid_body`
   works one out from its shapes (§25).
4. A node type without `mass` data doesn't state a mass, which is not the same as having none.
<!-- wiki -->

## Relates To
- [[Specification/index|Specification]]: parent
- [[Specification/22 Rigid body|§25 Rigid body]]: a mass worked out from shapes
- [[Schemas/mass|mass]]: in plain words
<!-- /wiki -->
