---
title: Shapes
tags: [leaf]
---
> **Lives in:** the [[Concepts/Space/index|space]], on a [[Concepts/Space/Node types/index|node type]].

## Summary
Shapes are the geometry of a part: boxes, spheres, capsules, meshes, each with a name. On its own a shape is neither
drawn nor touched; other schemas say that, by the shape's name. The walker's flat foot is one small box, its `sole`,
which collides:

```json
"shapes":    {"geometry": {"sole": {"pose": {"xyz": [0.01, 0, 0]}, "box": {"size": [0.02, 0.012, 0.004]}}}},
"collision": {"shapes": {"sole": {}}}
```

## Details
A shape has a `pose` in the node frame and exactly one kind, given in the shape's own frame:

| Kind | Fields | Notes |
|---|---|---|
| `box` | `size` | full lengths, centred |
| `sphere` | `radius` | |
| `cylinder` | `radius`, `length` | axis along z, centred |
| `capsule` | `radius`, `length` | axis along z, centred; `length` leaves out the round caps |
| `ellipsoid` | `radii` | half lengths |
| `mesh` | `file`, `scale` | an [[Assets\|asset]], in metres; `scale` is along the mesh's own axes, and a negative one mirrors it |

What a shape is for:

- **`visual.shapes`** lists those that are drawn, each with a `color` (rgba, 0–1) or a `texture`. A part with no
  `visual` data says nothing of its looks, and a program may show the shapes that collide.
- **`collision.shapes`** lists those that collide: see [[Concepts/Space/Collision|Collision]]. A mesh may say how: as its convex `hull` (the
  default), in convex pieces (`decompose`), or `exact`.
- **`materials.shapes`** and **`contact.shapes`** say what each is made of and how it touches: see [[Concepts/Space/Materials|Materials]].

When what is drawn differs from what collides, they are two shapes.

## Rules
- A schema can only name shapes that the part has.
- Lengths are more than 0, and no number of a `scale` is 0.

## In simulators
In MJCF, from the [[MJCF converter]], a shape that collides and is drawn becomes two geoms:

| | Written as |
|---|---|
| box, sphere, cylinder, capsule, ellipsoid | the same kind |
| `mesh` | a mesh; colliding, its convex hull, reported as emulated when `convex` asks for more |
| `color` | `rgba` |
| `texture` | dropped |

A mesh of fewer than 4 points, a flat one that collides, and a file that isn't STL, OBJ or MSH are refused. The
converters for VSim and URDF are not on this branch.

## Reference
- [[Specification/16 Shapes|§19 Shapes]]
- [[Specification/17 Visual|§20 Visual]] · [[Specification/18 Collision#21.1 Shapes that collide|§21.1 Shapes that collide]]

## Relates To
- [[Concepts/Space/Node types/Body/index|Body]]: parent
- [[Concepts/Space/Materials|Materials]]: what a shape is made of
- [[Concepts/Space/Collision|Collision]]: which shapes can touch
- [[Mass and inertia]]: shapes give a mass
