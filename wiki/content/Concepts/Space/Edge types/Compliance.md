---
title: Compliance
tags: [leaf]
---
> **Format 4.0.** No schema of format 5.0 holds compliance yet. This page describes that of format 4.0. Links to other
> pages lead to the new form.

> **Lives in:** the [[Concepts/Space/index|space]], on an [[Concepts/Space/Edge types/index|edge type]].

## Summary
Real joins aren't perfectly stiff: a 3D-printed clip flexes, a bolted joint gives a little. Compliance puts a
spring and damper on the directions a join is *supposed* to hold, so a rigid edge can still give slightly. The
gripper's soft pad is held this way:

```json
"compliance": {"stiffness": [1e4, 1e4, 1e4, 20, 20, 20], "damping": [5, 5, 5, 0.05, 0.05, 0.05]}
```

## Details
- `stiffness` and `damping` are 6-vectors, x y z then rx ry rz, in the parent port frame, acting at the mate.
  `damping` defaults to zeros.
- They act only on the axes no joint frees: on a hinge about y, the ry entry does nothing.

## In simulators
No converter writes compliance yet; all three report it. A converter may later emulate it as stiff, damped joints,
and must report the emulation.

## Reference
- [[Reference/05 Materials and edge types#7.2 Edge types|§7.2 Edge types]]

## Relates To
- [[Concepts/Space/Edge types/index|Edge types]]: parent
- [[Concepts/Space/Edge types/Joints|Joints]]: the axes compliance leaves alone
- [[Sidecar]]: where reports go
