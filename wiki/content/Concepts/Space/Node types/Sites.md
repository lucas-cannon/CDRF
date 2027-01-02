---
title: Sites
tags: [leaf]
---
> **Format 4.0.** Format 5.0 has no sites. This page describes those of format 4.0. In the new form a sensor has a pose
> of its own ([[Concepts/Space/Node types/Sensors|Sensors]]), and tendon routes and thrusters have no schema yet. Links to other pages lead to the new
> form.

> **Lives in:** the [[Concepts/Space/index|space]], on a [[Concepts/Space/Node types/index|node type]].

## Summary
A site is a marked spot on a part that isn't a socket: somewhere to put a sensor, route a tendon, or push with a
thruster. The walker's knee has a force sensor at its tip:

```json
"sites": {"tip": {"xyz": ["${length}", 0, 0], "sensor": {"kind": "force"}}}
```

## Details
A site is a frame (`xyz` and `rpy` or `quat` inline) plus, optionally:
- **`sensor`**: what it measures. See [[Concepts/Space/Node types/Sensors|Sensors]].
- **`wrap`**: a sphere or cylinder a spatial tendon wraps around. See [[Tendons]].

Sites are also where tendon routes pass (`{"site": "base.anchor0"}`), where a slider-crank's crank and rail
are, and where a site-transmission drive pushes.

## Rules
- Site ids are unique within the node type.
- A hyperedge names sites as `role.site`; they must exist.

## In simulators
Sites with a sensor the converter supports are written, named `<node>.<site>`. MJCF also writes the sites a tendon
runs through, a slider-crank's two sites, and each wrap it uses as the geom `<node>.<site>.wrap`, which doesn't
collide. See [[Output names]].

## Reference
- [[Reference/04 Node types#6.2 Sites **E**|§6.2 Sites]]

## Relates To
- [[Concepts/Space/Node types/index|Node types]]: parent
- [[Concepts/Space/Node types/Sensors|Sensors]]: what a site measures
- [[Tendons]]: routes and wraps
- [[Slider cranks]]: the crank and the rail
- [[Concepts/Space/Node types/Drives|Drives]]: site transmissions
