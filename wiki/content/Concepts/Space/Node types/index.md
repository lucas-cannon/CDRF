---
title: Node types
tags: [node]
---
> **Lives in:** the [[Concepts/Space/index|space]]. A [[Nodes|node]] of a robot is one part of a type.

## Summary
A node type is a kind of part: a knee, a foot, a torso. It says where other parts plug into it, what it looks like,
what it weighs and what it can sense. Every knee in a robot is a node of the one `Knee` type, each with its own
feature values.

The walker's knee, cut down:

```json
"Knee": {
  "features":   {"length": {…}},
  "graph":      {"ports": {"in": {"type": "knee_in"}, "out": {"type": "knee_out"}}},
  "frames":     {"ports": {"in": {}, "out": {"xyz": ["${length}", 0, 0]}}},
  "shapes":     {"geometry": {"link": {"capsule": {"radius": "${knee_radius}", "length": "${length}"}, …}}},
  "collision":  {"shapes": {"link": {}}},
  "materials":  {"shapes": {"link": {"material": "plastic"}}},
  "rigid_body": {},
  "sensors":    {"sensors": {"tip": {"kind": "force", "pose": {…}}}}}
```

## Details
Besides its [[Features]], all that a node type says comes from schemas, each under its own name. A type leaves out
those that have nothing to say of it.

| Schema | Says | Page |
|---|---|---|
| `graph` | the ports, each with its type | [[Ports]] |
| `frames` | where each port is, and where a part is held to the world | [[Ports]], [[Anchors]] |
| `shapes`, `visual`, `collision` | its geometry, and which of it is drawn and collides | [[Concepts/Space/Node types/Body/Shapes\|Shapes]] |
| `materials`, `contact` | what its shapes are made of, and how they touch | [[Concepts/Space/Materials\|Materials]] |
| `mass`, `rigid_body` | what it weighs, stated or worked out | [[Concepts/Space/Node types/Body/index\|Body]] |
| `sensors` | what it senses, and where | [[Concepts/Space/Node types/Sensors\|Sensors]] |
| `joints`, `joint_limits`, `drives` and the like | how it moves against the world, when it is anchored | [[Anchors]] |
| `symmetries` | the turns that leave it the same | [[Reference/30 Symmetries\|§33 Symmetries]] |
| `rigid_merging` | whether a simulator may merge it into the part it is fixed to | [[Reference/31 Rigid merging\|§34 Rigid merging]] |

Everything with a place is given in the part's **node frame**.

A motor is not on the part that carries it: it is on the join whose joint it drives, and may say at which end it is
mounted. See [[Concepts/Space/Node types/Drives|Drives]].

Names may contain `/` to group a family (`Foot/Flat`, `Foot/Ball`) for [[Patterns]] to match.

## Rules
- In a space with `frames`, every port has a pose, `{}` included.
- A part with `rigid_body` data must have a mass of more than 0.
- Expressions read the type's own features, its other fields, and [[Parameters]].

## In simulators
In MJCF a node is a body named by its node id, unless it is merged into the body of a part it can't move against. See
[[Output names]]. The converters for VSim and URDF are not on this branch.

## Reference
- [[Reference/08 Graph#10.1 Ports|§10.1 Ports]], and the schemas above: [[Reference/index|Reference]]

## Contains
- [[Ports]]: where edges attach
- [[Concepts/Space/Node types/Body/index|Body]]: shapes and mass
- [[Concepts/Space/Node types/Sensors|Sensors]]: what a part senses
- [[Concepts/Space/Node types/Drives|Drives]]: motors, which are now on edge types
- [[Anchors]]: holding a node to the world
- [[Root]]: the node a piece of a robot is laid out from
- [[Sites]]: format 4.0's marked spots

## Relates To
- [[Concepts/Space/index|Space]]: parent
- [[Nodes]]: one part of a type, in a robot
- [[Concepts/Space/Edge types/index|Edge types]]: how node types join
