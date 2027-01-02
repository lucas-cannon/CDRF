---
title: "§27 Joint limits"
tags: [leaf]
---
<!-- wiki -->
## Summary
The `joint_limits` schema: how far, how hard and how fast a joint may go. It tells mechanical stops from a chosen range, and a robot may
set a range tighter than its type's.
<!-- /wiki -->
## 27. Joint limits

`joint_limits` is a standard schema (§14), version 1.0. It builds on `joints`, and on the `graph` whose types it is put on. It needs no drive: the limits are the joint's.

On an edge type or a node type:

| Field | Value | Default | Meaning |
|---|---|---|---|
| `joint_limits.stops` | joint name → `[lowest, highest]`, rad or m | `{}`: none | mechanical stops, measured from the pose the ends are written in |
| `joint_limits.range` | joint name → `[lowest, highest]`, rad or m | `{}`: any value | the values the joint may take, as it reads. Settable (§3.5) |
| `joint_limits.effort` | joint name → ≥ 0, N·m or N | `{}`: unlimited | the most torque or force that may drive the joint, either way |
| `joint_limits.velocity` | joint name → ≥ 0, rad/s or m/s | `{}`: unlimited | its highest speed, either way |
| `joint_limits.limits` | joint name → `[lowest, highest]`, rad or m | worked out | stops and range together, as the joint reads |

<!-- snippet: examples/walker.cdrf | space.edge_types.knee_knee.joint_limits -->
```json
"joint_limits": {
  "stops": {"hinge": [-1.5, 1.5]},
  "effort": {"hinge": 3.4},
  "velocity": {"hinge": 6.81}
}
```
<!-- /snippet -->

1. **Stops and range.** A joint's zero offset `o` (§26.1) turns the robot's zero, not its parts. So stops stay where they are on the parts and
   read `[lowest − o, highest − o]`, while a range is in the joint's own reading and does not depend on `o`. A joint that hits
   something has stops; a joint that could turn on, but is kept to a window by its controller, has only a range.
2. `limits` holds each joint with either: the values that both allow. A joint that isn't in it has no limit, and a revolute one then turns
   without end. This is the field to read for a joint's limits.
3. Stops and range that share no value are refused, and so is a pair whose first number is the higher.
4. An `initial` (§26.1) outside the joint's limits is refused, whether the robot or the type states it. A joint with none starts at 0, or where 0 is not
   allowed, at the nearest value that is.
5. **A robot's own range** is written on its edge or node. It takes the place of the type's whole `range` map (§3.5), so for joints
   in series it states each. The type's stops still hold. Nothing checks that it is tighter than the type's range.
6. Effort is measured at the joint, after any gear. It holds for whatever drives the joint, and is worth stating for a joint nothing drives.

<!-- snippet: examples/schemas/limit_sweep.json | robots.walker.edges.e1 | keep joint_limits -->
```json
"e1": {"joint_limits": {"range": {"hinge": [-0.4, 1.1]}}, …}
```
<!-- /snippet -->
<!-- wiki -->

## Relates To
- [[Specification/index|Specification]]: parent
- [[Specification/23 Joints|§26 Joints]]: the joints it limits, and the zero offset
- [[Specification/29 Limit sweep|§32 Limit sweep]]: how a robot's range was found
- [[Specification/27 Drives|§30 Drives]]: what the effort limit holds back
<!-- /wiki -->
