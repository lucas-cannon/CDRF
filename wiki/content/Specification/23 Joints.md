---
title: "§26 Joints"
tags: [leaf]
---
<!-- wiki -->
## Summary
The `joints` schema: how the two parts of a join move against each other, which end a positive value moves, where a joint
reads zero and where a simulation starts. A part held to the world can have joints too.
<!-- /wiki -->
## 26. Joints

`joints` is a standard schema (§14), version 1.0. It builds on `graph` and `frames`. An edge type without its data is
rigid. What else can be said of a joint is in schemas of its own: limits (§27), damping and friction (§28), springs (§29), drives (§30).

### 26.1 Fields

On an edge type, for the joints of the join; and on a node type, for those between the world and a node that is anchored (§18.2):

| Field | Value | Default | Meaning |
|---|---|---|---|
| `joints.joints` | name → joint | `{}` | the joints, each by a name of its own on this type |
| `joints.joints.*.type` **req** | `revolute`, `prismatic` | — | turns about its axis, or slides along it |
| `joints.joints.*.axis` **req** | direction (§18.1) | — | its axis, through the origin of the join frame and given in it; on a node type, of the anchor's frame |
| `joints.order` | list of joint names | `[]` | the joints in series, the first being nearest the end that is held, or the world. With two or more it **must** list each once |
| `joints.moves` **req** | end name; edge types only | — | the end that a positive value moves, with the other held still |
| `joints.zero_offset` | joint name → rad or m; edge types only | `{}`: 0 for each | how far a joint has moved, from the pose the ends are written in, when it reads 0 |
| `joints.initial` | joint name → rad or m | `{}`: 0 for each, or as near as its limits allow (§27) | where a simulation starts, as the joint reads. Settable (§3.5) |

<!-- snippet: examples/walker.cdrf | space.edge_types.knee_knee | keep graph, joints -->
```json
"knee_knee": {
  "graph": {
    "ends": {
      "upper": {"port_type": ["knee_out"]},
      "lower": {"port_type": ["knee_in"]}
    }
  },
  "joints": {
    "joints": {"hinge": {"type": "revolute", "axis": [0, 1, 0]}},
    "moves": "lower"
  },
  …
}
```
<!-- /snippet -->

1. **Neither end is the parent.** `moves` fixes only the sign: turning `lower` by +0.1 about the axis is turning `upper` by −0.1 about it.
   Which node is the root (§18.3) changes neither the sign nor the value.
2. A revolute joint turns by the right-hand rule. Whether it can turn without end is said by its limits (§27).
3. A node type's joints are there only while a node has an anchor. Without one the node is loose, and they do nothing. They have no
   zero offset: the anchor is where the node is at rest.
4. A ball joint can't be written yet. A universal joint is two revolute joints in series.
5. An `initial` that a robot gives takes the place of the whole map of its type (§3.5), so for joints in series it states each.

### 26.2 Motion

Let `E_held` and `E_moved` be the poses of the two ends as `frames.ends` gives them **in the file**, and let joints 1 to n be in
order, reading `q` with zero offsets `o`. The moved end's port, in the frame of the held end's port, is

```
E_held⁻¹ · J₁(q₁ + o₁) · … · Jₙ(qₙ + oₙ) · E_moved
```

where `J(v)` turns by `v` about the joint's axis or slides by `v` along it. Each axis is therefore carried along by the joints before it.
For a node held to the world, its frame in the world is `A · J₁(q₁) · … · Jₙ(qₙ)`, with `A` its anchor.

1. **At rest** means that every joint reads 0. `joints` changes `frames.Ends` (§14.4), so that `frames.ends`, `frames.layout` and all that
   reads them have the moved end where it is at rest, `J₁(o₁) · … · Jₙ(oₙ) · E_moved`.
2. An edge type with a zero offset therefore **must** have `frames` data, `"frames": {}` being enough.
3. A schema that changes values is always required (§14.6), so a file can't mark `joints` optional.

### 26.3 Functions

Expressions and constraints call `joints.all()`, or `joints.all(type="revolute")`; a type there is not is refused. It needs a robot, and gives a list of dictionaries with
`edge`, `node`, `joint` and `type`: the edges' joints in the order of `edges`, then those of anchored nodes. One of `edge` and `node` is `None`.
So `len(joints.all()) <= 12`, as a constraint, allows at most twelve joints.
<!-- wiki -->

In Python, `cdrf.robot_joints(robot)` gives every joint with the nodes it holds and moves, and its axis and pivot at rest;
`cdrf.poses(robot, values)` gives every node's place with the joints at given values. It follows the layout's tree, so it does not solve for the
joints that close a loop.

## Relates To
- [[Specification/index|Specification]]: parent
- [[Specification/15 Frames|§18 Frames]]: the join frame, the ends' poses and anchors
- [[Specification/24 Joint limits|§27 Joint limits]] · [[Specification/25 Joint dynamics|§28 Joint dynamics]] · [[Specification/26 Springs|§29 Springs]] · [[Specification/27 Drives|§30 Drives]]: what else is said of a joint
- [[Concepts/Space/Edge types/Joints|Joints]]: the same idea in plain words
<!-- /wiki -->
