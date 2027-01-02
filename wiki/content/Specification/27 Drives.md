---
title: "§30 Drives"
tags: [leaf]
---
<!-- wiki -->
## Summary
The `drives` schema: the motors and other actuators, each with a pointer to the joint it drives.
<!-- /wiki -->
## 30. Drives

`drives` is a standard schema (§14), version 1.0. It builds on `joints`, and on the `graph` whose types it is put on. On an edge type, for the joints of the join, or a node type, for those
to the world:

| Field | Value | Default | Meaning |
|---|---|---|---|
| `drives.drives` | name → drive | `{}` | the drives |
| `drives.drives.*.joint` **req** | joint name, on the same type | — | the joint it drives |
| `drives.drives.*.end` | end name; edge types only | not stated | the end whose part it is mounted in |
| `drives.drives.*.control` | `torque`, `position`, `velocity` | not stated | what an action asks for |
| `drives.drives.*.gear` | number | `1` | torque or force at the joint for an action of 1, under `torque` control |
| `drives.drives.*.action_range` | `[lowest, highest]` | unlimited | an action is clipped to it |
| `drives.drives.*.time_constant` | ≥ 0, s | `0` | lag of the first order from action to torque or force |
| `drives.drives.*.gains` | `kp`, `ki`, `kd`, each ≥ 0 | not stated | for `position` and `velocity` control, where the action is the target |

<!-- snippet: examples/walker.cdrf | space.edge_types.knee_knee.drives -->
```json
"drives": {
  "drives": {
    "motor": {
      "joint": "hinge",
      "end": "lower",
      "control": "torque",
      "gear": 0.93,
      "action_range": [-1, 1]
    }
  }
}
```
<!-- /snippet -->

1. A joint that no drive points at is passive.
2. Two drives **must not** point at one joint.
3. A drive has no axis, limits or damping of its own: they are the joint's (§26–28). Its torque or force is held to `joint_limits.effort`.
4. `control` left out says that the joint is driven, and not how. A program that needs to know **must** ask for it, not guess.
5. `gains` need `position` or `velocity` control. A target is in the joint's own reading.
6. `end` changes nothing in how the joint moves. It is for what depends on where the motor is.

Expressions and constraints call `drives.all()`, or `drives.all(control="torque")`; a control there is not is refused. It needs a robot, and gives a list of dictionaries with
`edge`, `node`, `drive`, `joint` and `control`, in the order of `joints.all()` (§26.3).

<!-- snippet: examples/walker.cdrf | space.constraints.2 -->
```json
{
  "expr": "len(drives.all()) <= 8",
  "description": "at most eight motors"
}
```
<!-- /snippet -->
<!-- wiki -->

Not in this version, though format 4.0 had them: pneumatic, muscle and adhesion drives, thrust at a site, and drives on tendons.

## Relates To
- [[Specification/index|Specification]]: parent
- [[Specification/23 Joints|§26 Joints]]: what a drive points at
- [[Specification/24 Joint limits|§27 Joint limits]]: effort and velocity
- [[Concepts/Space/Node types/Drives|Drives]]: the same idea in plain words
<!-- /wiki -->
