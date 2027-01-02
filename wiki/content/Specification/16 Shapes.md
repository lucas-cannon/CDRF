---
title: "§19 Shapes"
tags: [leaf]
---
<!-- wiki -->
## Summary
The `shapes` schema: the geometry of a part, as shapes with names. Other schemas say by name which of them are drawn, collide
or are made of what.
<!-- /wiki -->
## 19. Shapes

`shapes` is a standard schema (§14), version 1.0. It builds on `graph` and `frames`. It says what a part's geometry is, and
nothing of what it is for: a shape on its own is neither drawn, nor collides, nor weighs anything.

### 19.1 Fields

On a node type:

| Field | Value | Default | Meaning |
|---|---|---|---|
| `shapes.geometry` | name → shape | `{}` | the part's shapes |
| `shapes.geometry.*.pose` | pose (§18.1) | `{}` | the shape's frame, in the node frame |
| `shapes.geometry.*.`*kind* **req** | one of §19.2 | — | what shape it is |

<!-- snippet: examples/walker.cdrf | space.node_types.Knee | keep shapes, visual, collision -->
```json
"Knee": {
  "shapes": {
    "geometry": {
      "link": {
        "pose": {"xyz": ["${length/2}", 0, 0], "rpy": [0, "${pi/2}", 0]},
        "capsule": {"radius": "${knee_radius}", "length": "${length}"}
      }
    }
  },
  "visual": {"shapes": {"link": {"color": [0.8, 0.3, 0.2, 1]}}},
  "collision": {"shapes": {"link": {}}},
  …
}
```
<!-- /snippet -->

1. A shape has exactly one kind.
2. A shape is stated once, however many schemas use it. When what is drawn differs from what collides, they are two
   shapes.
3. The type of a shape is `shapes.Shape`, for other schemas to use. They point at a part's shapes with
   `item<shapes.shape>` (§14.3).

### 19.2 Kinds

Each is given in the shape's own frame:

| Kind | Fields, all **req** but `scale` | Meaning |
|---|---|---|
| `box` | `size` | full lengths along x, y and z; centred |
| `sphere` | `radius` | centred |
| `cylinder` | `radius`, `length` | axis along z; centred |
| `capsule` | `radius`, `length` | axis along z; centred; `length` leaves out the two round caps |
| `ellipsoid` | `radii` | half lengths along x, y and z; centred |
| `mesh` | `file`, `scale` | a triangle mesh |

1. Lengths are in metres, and **must** be more than 0.
2. A mesh's `file` is a path in the space's files table (§4.2). Its unit is the metre.
3. A mesh's `scale` has three numbers, along the mesh's own axes, applied before the shape's `pose`. It is `[1, 1, 1]` by
   default. None is 0, and a negative one mirrors the mesh. (Format 4.0 had one scale for a whole body, along the node's axes.)
<!-- wiki -->

## Relates To
- [[Specification/index|Specification]]: parent
- [[Specification/15 Frames|§18 Frames]]: the pose of a shape
- [[Specification/17 Visual|§20 Visual]] · [[Specification/18 Collision|§21 Collision]] · [[Specification/20 Materials|§23 Materials]] · [[Specification/21 Contact|§24 Contact]]: what is said of a shape
- [[Concepts/Space/Node types/Body/Shapes|Shapes]]: in plain words
<!-- /wiki -->
