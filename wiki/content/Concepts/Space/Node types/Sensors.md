---
title: Sensors
tags: [leaf]
---
> **Lives in:** the [[Concepts/Space/index|space]], on a [[Concepts/Space/Node types/index|node type]].

## Summary
A sensor is what a part senses, and where on it. It tells the controller something the joints don't: a `touch` sensor
says that a foot is on the ground, and the walker's knee feels the load through it with `force`. Joint angles, joint
speeds and motor forces can always be observed and need no sensor.

```json
"sensors": {"sensors": {"tip": {"kind": "force", "pose": {"xyz": ["${length}", 0, 0]}}}}
```

## Details
Each sensor has a name, a `kind` and a `pose` in the node frame.

| `kind` | Reads |
|---|---|
| `force`, `torque` | the load the node passes on towards the [[Root]], in the sensor's frame |
| `imu` | acceleration and turning speed |
| `touch` | the normal force on the node's shapes near the sensor |
| `camera` | an image along the sensor's +x; needs `camera` with its `fov` and `resolution` |
| `rangefinder` | the distance along +x, up to `max_range` if it gives one |
| `magnetometer` | the magnetic field |
| `velocimeter` | the linear velocity of the sensor's frame |
| `frame` | the pose of the sensor's frame |

`noise` is the standard deviation of Gaussian noise added to the reading; default 0.

In format 4.0 a sensor sat on a named spot of the part, a [[Not yet ported from format 4.0|site]].

## Rules
- A sensor has `camera` when its kind is `camera`, and only then.
- Only a `rangefinder` may have `max_range`.

## In simulators
In MJCF, from the [[MJCF converter]]:

| | Written as |
|---|---|
| `force`, `torque`, `magnetometer`, `velocimeter` | the sensor of that name. A force or torque is what the rest of the robot does to the part, so a part held up reads its weight upwards |
| `imu` | an accelerometer and a gyro |
| `frame` | a position and a quaternion |
| `touch` | a touch sensor that feels its whole body; reported as emulated when other parts that collide are in that body |
| `camera`, `rangefinder` | dropped |
| `noise` | dropped |

A part with sensors, and with mass or shapes that collide, keeps a body of its own, and so does any part with a
`force` or `torque` sensor. The converters for VSim and URDF are not on this branch.

## Reference
- [[Specification/28 Sensors|§31 Sensors]]

## Relates To
- [[Concepts/Space/Node types/index|Node types]]: parent
- [[Frames and units]]: the pose of a sensor
- [[Root]]: the way `force` and `torque` read
