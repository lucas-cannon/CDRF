---
title: Slider cranks
tags: [leaf]
---
> **Format 4.0.** No schema of format 5.0 holds slider-cranks, and no plan has them yet. This page describes those of
> format 4.0. Links to other pages lead to the new form.

> **Lives in:** the [[Concepts/Space/index|space]], a kind of
> [[Concepts/Space/Hyperedge types/index|hyperedge type]].

## Summary
A slider-crank is a connecting rod, as between a piston and a crankshaft: a linear actuator pushes, and the rod turns
that into rotation. CDRF models the rod as a way to pass on force: a drive pushes a pin along a rail, and a rod of
fixed length passes the push to the crank. An illustration (neither example has one):

```json
"piston": {"kind": "slider_crank", "members": {"arm": {"node": "Arm"}, "base": {"node": "Base"}},
           "crank": "arm.pin", "slider": "base.rail", "rod_length": 0.05,
           "drive": {"control": "torque", "gear": 10}}
```

## Details
- **Sites.** `crank` is where the rod joins the part it moves. `slider` is where the rail starts, and its z is the
  rail's direction. Both are `role.site`.
- **The pin isn't a part.** It is the point on the rail, `rod_length` from the crank, that is behind the crank along
  z. It has no mass, and the slider site itself doesn't move along the rail.
- **Nothing is held in place.** The rod only passes on the drive's force. With the drive off, the parts move as if it
  weren't there. Rods that hold parts together need closed loops, which no converter writes yet.
- **The drive** acts on the pin's travel, its distance from the slider site along z (negative behind it). Positive
  force pushes the pin along z. A `position` drive's target is a travel, and a `velocity` drive's is the pin's speed.
  `effort` caps the force on the pin, after `gear`.

## Rules
- `rod_length` is more than 0.
- The drive is required.

## In simulators
| | VSim | MJCF | URDF |
|---|---|---|---|
| slider-crank | reported | an actuator named after it, with `cranksite`, `slidersite` and `cranklength` | reported |

- **MJCF drives** are `torque`, `position` or `velocity`. [[Concepts/Space/Node types/Drives|Drives]] covers their forces, their stability and
  which ones can't be written. Without its drive, all that is left of a slider-crank is its two sites; the drive is
  reported.
- **MJCF reach.** The rod can't reach the rail when the crank is farther from the rail's line than `rod_length`.
  MuJoCo gives no warning: it puts the pin level with the crank and still applies the force. Just within reach, a
  small push can put a very large force on the crank. Pick a `rod_length` with room to spare in every pose.

## Reference
- [[Reference/06 Hyperedge types|§8 Hyperedge types]]
- [[Reference/09 Converters#11.8 Couplings, tendons and slider-cranks in MJCF|§11.8 Couplings, tendons and slider-cranks in MJCF]]

## Relates To
- [[Concepts/Space/Hyperedge types/index|Hyperedge types]]: parent
- [[Sites]]: the crank and the rail
- [[Concepts/Space/Node types/Drives|Drives]]: what pushes the pin
