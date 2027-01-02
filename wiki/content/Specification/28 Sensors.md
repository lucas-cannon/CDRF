---
title: "§31 Sensors"
tags: [leaf]
---
<!-- wiki -->
## Summary
The `sensors` schema: which sensors a part carries, and where on it they are.
<!-- /wiki -->
## 31. Sensors

`sensors` is a standard schema (§14), version 1.0. It builds on `frames`, and on the `graph` whose node types it is put on. On a node type:

| Field | Value | Default | Meaning |
|---|---|---|---|
| `sensors.sensors` | name → sensor | `{}` | the sensors |
| `sensors.sensors.*.kind` **req** | below | — | what it reads |
| `sensors.sensors.*.pose` | pose (§18.1) | `{}` | the sensor's frame, in the node frame |
| `sensors.sensors.*.noise` | ≥ 0 | `0` | standard deviation of the Gaussian noise added to each reading, in the reading's unit |
| `sensors.sensors.*.camera.fov` **req** | ≥ 0, rad | — | field of view, up and down |
| `sensors.sensors.*.camera.resolution` **req** | 2 integers ≥ 1 | — | width and height, in pixels |
| `sensors.sensors.*.max_range` | ≥ 0, m | unlimited | the furthest a rangefinder reads |

| `kind` | Reads |
|---|---|
| `force`, `torque` | the load that the node passes on towards the root of its piece (§18.3), in the sensor's frame |
| `imu` | acceleration and turning speed |
| `touch` | the normal force on the node's shapes near the sensor |
| `camera` | an image, looking along the sensor's +x |
| `rangefinder` | the distance along +x |
| `magnetometer` | the magnetic field |
| `velocimeter` | the linear velocity of the sensor's frame |
| `frame` | the pose of the sensor's frame |

<!-- snippet: examples/walker.cdrf | space.node_types.Knee.sensors -->
```json
"sensors": {
  "sensors": {
    "tip": {"kind": "force", "pose": {"xyz": ["${length}", 0, 0]}}
  }
}
```
<!-- /snippet -->

1. A sensor has `camera` when its kind is `camera`, and only then. Only a `rangefinder` **may** have `max_range`.
2. A joint's position, speed and effort can always be observed, and need no sensor.
<!-- wiki -->

## Relates To
- [[Specification/index|Specification]]: parent
- [[Specification/15 Frames|§18 Frames]]: poses, and the root
- [[Concepts/Space/Node types/Sensors|Sensors]]: the same idea in plain words
<!-- /wiki -->
