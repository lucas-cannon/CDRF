---
title: Joints
tags: [leaf]
---
> **Lives in:** the [[Concepts/Space/index|space]], on an [[Concepts/Space/Edge types/index|edge type]], or on a node type for a part that is
> [[Anchors|anchored]]. An edge of a robot may set its own start and range.

## Summary
A joint is one way two joined parts, or a part and the world, can move against each other: a turn or a slide. Each
knee in the walker swings on one hinge. This is the one at the torso:

```json
"torso_knee": {
  "joints":         {"joints": {"hinge": {"type": "revolute", "axis": [0, 1, 0]}}, "moves": "leg", "initial": {"hinge": 0.5}},
  "joint_limits":   {"stops": {"hinge": [-1.5, 1.5]}, "effort": {"hinge": 3.4}, "velocity": {"hinge": 6.81}},
  "joint_dynamics": {"damping": {"hinge": 0.137}, "armature": {"hinge": 0.0001}},
  "drives":         {"drives": {"motor": {"joint": "hinge", "end": "leg", "control": "torque", …}}}, …}
```

## Details
Each joint has a name, and every schema that says something of it uses that name.

- **`joints`**: what moves.
  - `type` is `revolute` (a turn) or `prismatic` (a slide). `axis` is a direction in the join frame, through its origin.
  - `moves` names the end that a positive value moves. It fixes the sign and no more: neither end is the parent.
  - `order` lists joints in series, the first nearest the end that is held. Each axis is carried along by the joints
    before it. The walker's torso has three in series, to the world.
  - `initial` is where a simulation starts. An edge may set its own: the walker's right leg starts at −0.5 rad.
  - `zero_offset` says how far the joint has moved, from the pose its ends are written in, when it reads 0. It turns
    the robot's zero, not its parts.
- **`joint_limits`**: how far, how hard and how fast.
  - `stops` are mechanical: they stay where they are on the parts when a zero offset changes.
  - `range` is the values the joint may take, as it reads. An edge may set its own. `limits` is what both allow.
  - `effort` and `velocity` cap it either way.
- **`joint_dynamics`**: `damping`, dry `friction` and `armature`.
- **`springs`**: a `stiffness` and a `rest` that the joint is pulled towards.
- **`drives`**: what drives it. A joint without one is passive. See [[Concepts/Space/Node types/Drives|Drives]].

In Python, `cdrf.robot_joints(robot)` lists a robot's joints, and `cdrf.poses(robot, {("edges", "e0", "hinge"): 0.5})`
gives every part's place with joints at those values.

In format 4.0 a joint took its axis, limits and damping from the drive that turned it. There were also `continuous`
hinges, now a `revolute` joint without limits, and `spherical` and `universal` joints. A ball joint can't be written
yet, and a universal joint is two revolute ones in series.

## Rules
- A revolute joint without limits turns without end; a prismatic one slides without end.
- An `initial` outside the limits is refused. Without one, a joint starts at 0, or at the nearest value its limits
  allow.
- An `initial` or `range` that an edge sets replaces its type's whole map.
- An edge type with a zero offset needs `frames` data, `{}` being enough.

## In simulators
In MJCF, from the [[MJCF converter]], a joint is named `<edge>/<k>` and its actuator takes the same name:

| | Written as |
|---|---|
| revolute, prismatic | a hinge, a slide |
| the limits | `range` |
| `effort` | `actuatorfrcrange` |
| `velocity` | dropped |
| damping, friction, armature | `damping`, `frictionloss`, `armature` |
| spring | `stiffness` and `springref` |
| zero offset | in the geometry, so readings and targets need no change |
| a start other than 0 | dropped: the file starts every joint at 0 |

Joints in series get a **stage** body between them (`<edge>/0.stage`), with the mass that `solver.stage` states or a
small default. The converters for VSim and URDF are not on this branch.

## Reference
- [[Specification/23 Joints|§26 Joints]]
- [[Specification/24 Joint limits|§27 Joint limits]] · [[Specification/25 Joint dynamics|§28 Joint dynamics]] ·
  [[Specification/26 Springs|§29 Springs]]

## Relates To
- [[Concepts/Space/Edge types/index|Edge types]]: parent
- [[Concepts/Space/Node types/Drives|Drives]]: what drives a joint
- [[Edges]]: each edge's own start and range
- [[Anchors]]: joints to the world
