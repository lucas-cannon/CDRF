---
title: Frames and units
tags: [leaf]
---
> **Lives in:** both, wherever a position or rotation is written. The `frames` schema defines them.

## Summary
Everything is in SI units (metres, kilograms, seconds, radians), and every position is a **frame**: a place plus a
rotation, written relative to something. The walker's torso has two leg slots, 3 cm either side, each turned a
quarter turn about y:

```json
"frames": {"ports": {"slot0": {"xyz": ["${0.03 * scale}", 0, 0], "rpy": [0, "${pi/2}", 0]}, …}}
```

## Details
- **Pose.** A frame given in another one is a **pose**: `{"xyz": [x, y, z], "rpy": [roll, pitch, yaw]}`. Leaving out
  `xyz` means no move, and leaving out `rpy` no turn, so `{}` is a frame that coincides with the one it is given in.
- **`rpy`** is URDF's convention: fixed axes, x then y then z, so `R = Rz(yaw)·Ry(pitch)·Rx(roll)`. It is the one way
  to write a rotation.
- **Point and direction.** A point is three numbers in metres. A direction, such as a joint's axis, is three numbers
  of length 1.
- **Relative to what.** Three sorts of frame matter:
  - the **node frame**, a part's own: ports, shapes, sensors and the centre of mass are given in it;
  - the **join frame**, an edge's own, in which the ports at its two ends sit, and the axes of its joints are given;
  - the **world frame**, the robot's own, in which an [[Anchors|anchor]] is given.
- **Units.** m, kg, s, rad, N, N·m, Pa. Angles are always radians, which is why the walker writes `${pi/2}`.

The core of CDRF has no geometry. Every other schema that needs a position uses the types of `frames`, so they all
mean the same by one.

## Rules
- A direction that is not of length 1 within 1e-6 is refused, not scaled.
- A quaternion is refused. Format 4.0 took one, as `quat`.

## In simulators
The [[MJCF converter]] writes every body parallel to its [[Root|root]]'s node frame, with rotations as MuJoCo's `quat`
(w first). The converters for VSim and URDF are not on this branch.

## Reference
- [[Specification/15 Frames#18.1 Geometric types|§18.1 Geometric types]]: pose, point, direction
- [[Specification/01 Terms and files#2. Files|§2 Files]]: units

## Relates To
- [[Concepts/index|Concepts]]: parent
- [[Ports]]: the frames edges attach to
- [[Concepts/Space/Edge types/index|Edge types]]: how two ports sit in a join
- [[Layout]]: where every part ends up
