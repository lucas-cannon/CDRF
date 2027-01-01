---
title: "§18 Frames"
tags: [leaf]
---
<!-- wiki -->
## Summary
The `frames` schema: where each port is on its part, how two joined ports sit, which parts are held to the world, and from
these where every part of a robot is at rest.
<!-- /wiki -->
## 18. Frames

`frames` is a standard schema (§14), version 1.0. It builds on `graph` only. The core has no geometry, so the types that
other schemas use for positions and rotations are defined here.

A **frame** is a place and an orientation. Three sorts matter:

- the **node frame**: each node's own;
- the **join frame**: each edge's own, in which both of its ports sit;
- the **world frame**: the robot's. Where the world frame itself is put, in a simulator or a room, is not part of CDRF.

### 18.1 Geometric types

| Type | Value | Meaning |
|---|---|---|
| `frames.Point` | 3 numbers, m | a position |
| `frames.Direction` | 3 numbers | a direction, of length 1 within 1e-6 |
| `frames.Pose` | the object below | a frame, given in another frame |

A **pose** has:

| Field | Value | Default | Meaning |
|---|---|---|---|
| `xyz` | point | `[0, 0, 0]` | the frame's origin |
| `rpy` | 3 numbers, rad | `[0, 0, 0]` | its turns about the fixed x, y and z axes, in that order (URDF): `R = Rz(yaw)·Ry(pitch)·Rx(roll)` |

1. A pose of frame A given *in* frame B takes a point's coordinates `p` in A to `R·p + xyz` in B.
2. `{}` is the pose of a frame that coincides with the one it is given in.
3. A direction that is not of length 1 is refused, not scaled. A program may rely on its length.
4. `rpy` is the one way to write a rotation. A quaternion is refused. (Format 4.0 also took `quat`, as `[x, y, z, w]`; the
   sections still on it show that.)

### 18.2 Ports, joins and anchors

On a node type:

| Field | Value | Default | Meaning |
|---|---|---|---|
| `frames.ports` | port name → pose | `{}` | each port, in the node frame |
| `frames.anchor` | pose | none: not held | where the node is held to the world: its node frame, in the world frame. Settable (§3.5) |

On a node of a robot:

| Field | Value | Default | Meaning |
|---|---|---|---|
| `frames.root` | bool | `false` | its piece of the robot is laid out from this node (§18.3) |

On an edge type:

| Field | Value | Default | Meaning |
|---|---|---|---|
| `frames.ends` | end name → pose | `{}` | the port at each end, in the join frame |

```json
"Knee": {"graph": {"ports": {"in": {"type": "knee_in"}, "out": {"type": "knee_out"}}},
         "frames": {"ports": {"in": {}, "out": {"xyz": ["${length}", 0, 0]}}}},
"bent": {"graph": {"ends": {"upper": {"port_type": ["knee_out"]}, "lower": {"port_type": ["knee_in"]}}},
         "frames": {"ends": {"lower": {"rpy": [0, "${pi/6}", 0]}}}},
"torso": {"type": "Torso", "frames": {"root": true, "anchor": {"xyz": [0, 0, 0.5]}}}
```

1. In a space that names `frames`, every port of every node type **must** have a pose, `{}` included, so that a
   forgotten one is found. A type with a pose that waits for a robot (§14.7) is checked there.
2. An end that is left out has its port on the join frame. With both left out, the two ports coincide, axes and all.
3. Neither end comes first. The two poses say how the ports sit *at rest*: with every joint, if a schema gives the edge any,
   at zero. How a joint moves them is that schema's to say: `joints` (§26) in the standard ones.
4. Any node **may** have an anchor, and any number of them. A node's own comes before its type's. A node of a type with an
   anchor can't be let go again, so an anchor that some robots do without goes on their nodes.
5. An anchor says where a node is held, and no more. Unless another schema gives it joints to the world, as `joints` does (§26), it can't move.
6. The type of `frames.ends` is `frames.Ends`. A schema that turns a join at rest, as a joint's offset does, changes that
   type (§14.4). It then works for an end with no pose written, but not for an edge type without `frames` data.

### 18.3 Roots

A robot is laid out from its **roots**, one for each separate piece. The file says which they are; nothing is assumed:

1. In every separate piece of a robot, exactly one node **must** have `"root": true`. A piece with none or with more than
   one is refused. An anchor makes no node a root, and a root needs no anchor.
2. An anchored root is at its anchor. A root that is not anchored is at the world's origin, unturned: a robot does not say where a
   loose piece starts.
3. From each root the edges are followed breadth first, in the order of `edges`, from either end. The edges used make a tree;
   an edge left over closes a loop.
4. The roots come in the order of `nodes`, each before what is reached from it.

The choice of root changes no node's place relative to the others in its piece, unless a loop does not close at rest.
A piece whose root is not anchored starts at the world's origin even if another of its nodes is anchored (§18.4, rule 2).

### 18.4 The layout

On a robot, worked out and never written (§14.4):

| Field | Value | Meaning |
|---|---|---|
| `frames.layout` | list, in the order of §18.3 | every node once, each after the one it was reached from |
| `frames.layout.*.node` | node id | the node |
| `frames.layout.*.parent` | node id | the node it was reached from; none for a root |
| `frames.layout.*.edge` | edge id | the edge it was reached by; none for a root |
| `frames.layout.*.position` | 3 numbers, m | its node frame's origin in the world |
| `frames.layout.*.rotation` | 3 rows of 3 numbers | its rotation in the world: `rotation·p + position` is the point `p` in the world |

1. It is the robot at rest, with every joint at zero.
2. It does not check that a loop closes, nor that an anchor of a node that is not a root is where that node ends up. Either may be meant:
   joints can make up the difference.
3. It is worked out from poses as other schemas have changed them, and is not itself changed (§14.4).

### 18.5 Functions

Expressions and constraints call these as `frames.<name>(…)`. All of them need a robot.

| Function | Gives |
|---|---|
| `roots()` | the roots, in the order of `nodes`, each as §16 describes |
| `parent(id)` | the node that one was reached from; `None` for a root |
| `children(id)` | the nodes reached from it |
| `subtree(id)` | the node and all that hangs from it |
| `depth()`, `depth(id)` | the number of edges from a node to its root; without an id, the most of any node |
| `position(id, point=[0, 0, 0])` | where a point given in a node's frame is in the world, at rest |

```json
{"expr": "len(frames.roots()) == 2", "description": "two fingers, not joined to each other"}
```

A pose that reads one of these depends on itself, and is refused. Each call reads the whole layout, so a constraint that calls
one for every node of a robot with hundreds of them may meet the reader's time limit (§3.1).
<!-- wiki -->

In Python, `cdrf.layout(robot)` gives the same with transforms (`cdrf.Tf`): `.roots`, `.order`, `.tree`, `.loops` and `.pose`.

## Relates To
- [[Reference/index|Reference]]: parent
- [[Reference/08 Graph|§10 Graph]]: the ports and ends it gives poses to
- [[Reference/11 Schemas|§14 Schemas]]: settable and derived fields, value types and their checks
- [[Frames and units]] · [[Anchors]] · [[Root]] · [[Layout]]: the same ideas in plain words, still as in format 4.0
<!-- /wiki -->
