---
title: Drives
tags: [leaf]
---
> **Lives in:** the [[Concepts/Space/index|space]], on the [[Concepts/Space/Edge types/index|edge type]] whose joint it drives, or on a
> [[Concepts/Space/Node types/index|node type]] for a joint to the world.

## Summary
A drive is what drives a joint, such as a motor. It points at its joint. In the walker every hinge has a small torque
motor; this is the one between two knees, mounted in the lower one:

```json
"knee_knee": {"drives": {"drives": {"motor": {"joint": "hinge", "end": "lower", "control": "torque",
                                              "gear": 0.93, "action_range": [-1, 1]}}}, …}
```

## Details
- **Control.** `torque` (the action is a torque or force), or `position` and `velocity` (the action is a target, with
  `gains` `kp`, `ki` and `kd`). Left out, the joint is driven and nobody has said how.
- **Scaling.** Under `torque` control, `gear` turns an action `u` into `gear·u` N·m or N. `action_range` clips the
  action, and `time_constant` adds a first-order lag.
- **Where it is mounted.** `end` names the end whose part carries the motor. It changes nothing in how the joint
  moves; it is for what depends on where the motor is.
- **What is not here.** The axis, limits, damping and armature are the [[Concepts/Space/Edge types/Joints|joint]]'s, in schemas of their own,
  and hold whether or not anything drives it. So is the most torque: `joint_limits.effort`, measured at the joint,
  after the gear.
- **Asking about it.** Constraints call `drives.all()`, as the walker's `len(drives.all()) <= 8` does.

In format 4.0 a drive was on a part, and a joint said whose drive turned it and took its axis and limits from there.
Pneumatic, muscle and adhesion drives, thrust at a site and drives on [[Not yet ported from format 4.0|tendons]] were format 4.0's too, and have no
schema yet.

## Rules
- Every drive points at a joint of the same type, and no two at one joint. A joint without one is passive.
- `gains` need `position` or `velocity` control.

## In simulators
In MJCF, from the [[MJCF converter]], an actuator with its joint's name:

| | Written as |
|---|---|
| `torque` | `<motor>` with `gear` |
| `position` | `<position>`: `kp`, and `kd` as `kv` |
| `velocity` | `<velocity>`: `kp` as `kv` |
| `action_range` | `ctrlrange` |
| `joint_limits.effort` | the joint's `actuatorfrcrange` |
| no `control`; `position` or `velocity` without `kp` | the drive is dropped |
| `time_constant`, `ki`, `kd` of a `velocity` drive | dropped |

With action `u`, joint position `q` and speed `q̇`:
- **Forces.** `position` applies `kp·(u − q) − kd·q̇`, and `velocity` applies `kp·(u − q̇)`. `effort` caps both.
- **Gear.** For those two `u` is the target itself, so a `gear` other than 1 is dropped and reported.
- **Stability.** Strong damping on a light part can go unstable: the joint jitters, misses its target or blows up.
  `effort` can hide it by capping the force, so MuJoCo may give no warning. It happens with MuJoCo's default
  integrator, Euler, roughly when `kd·timestep` (`kp·timestep` for a `velocity` drive) is over twice the joint's
  effective inertia, armature included. Lower the gain, shorten the time step, or state the `implicit` integrator in
  `solver` ([[Specification/32 Solver|§35]]).

The converters for VSim and URDF are not on this branch.

## Reference
- [[Specification/27 Drives|§30 Drives]]
- [[Specification/24 Joint limits|§27 Joint limits]]: effort and velocity

## Relates To
- [[Concepts/Space/Node types/index|Node types]]: parent
- [[Concepts/Space/Edge types/Joints|Joints]]: what a drive points at
- [[Concepts/Space/Edge types/index|Edge types]]: where most drives are
- [[Anchors]]: joints to the world can have drives
