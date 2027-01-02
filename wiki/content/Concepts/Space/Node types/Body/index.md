---
title: Body
tags: [node]
---
> **Lives in:** the [[Concepts/Space/index|space]], on a [[Concepts/Space/Node types/index|node type]].

## Summary
A body is what a part is physically made of: its shapes, and its mass. The walker's knee is a capsule of plastic, as
long as the knee's `length`, that is drawn, collides, and is filled to give the knee its mass:

```json
"Knee": {"shapes":     {"geometry": {"link": {"pose": {"xyz": ["${length/2}", 0, 0], "rpy": [0, "${pi/2}", 0]},
                                              "capsule": {"radius": "${knee_radius}", "length": "${length}"}}}},
         "visual":     {"shapes": {"link": {"color": [0.8, 0.3, 0.2, 1]}}},
         "collision":  {"shapes": {"link": {}}},
         "materials":  {"shapes": {"link": {"material": "plastic"}}},
         "rigid_body": {}, …}
```

## Details
- **One shape, many uses.** A shape is stated once, under a name. Other schemas then say what it is for: drawn,
  touched, or made of plastic. See [[Concepts/Space/Node types/Body/Shapes|Shapes]].
- **Rigid body.** A part with `rigid_body` data, `{}` being enough, moves as one piece and has a mass, stated or
  worked out from its shapes. See [[Mass and inertia]].
- **No rigid body.** A part without that data need not have a mass, even with shapes: a file that is only about where
  things are needs none.
- **Deformable bodies** have no schema in format 5.0 yet. See [[Deformable bodies]] for format 4.0's.

## Rules
- A part with `rigid_body` data and no mass, neither stated nor to be worked out, is refused.

## In simulators
In MJCF, parts that can't move against each other become one body, with their masses together. A part without
`rigid_body` data adds no mass, and that is reported when it has shapes or a stated mass. The converters for VSim and
URDF are not on this branch.

## Reference
- [[Reference/22 Rigid body|§25 Rigid body]]

## Contains
- [[Concepts/Space/Node types/Body/Shapes|Shapes]]: geometry, by name
- [[Mass and inertia]]: stated, or from shapes
- [[Deformable bodies]]: format 4.0's volumes, shells and cables

## Relates To
- [[Concepts/Space/Node types/index|Node types]]: parent
- [[Concepts/Space/Materials|Materials]]: what shapes are made of
- [[Concepts/Space/Collision|Collision]]: what can touch what
