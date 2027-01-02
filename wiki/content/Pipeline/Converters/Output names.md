---
title: Output names
tags: [leaf]
---
## Summary
Every name in a converter's output comes from the robot's ids by fixed rules, so you can find a part in the
simulator by its name in the file. The walker's first knee is body `l0`, and the hinge above it is joint `e0/0`.

## Details
In MJCF, the only target on this branch ([[Specification/09 Converters#11.2 Names and bodies|§11.2]]):

| In the robot | Name in the output |
|---|---|
| node `n` | body `n` |
| joint number `k` of edge `e`, and its drive | `e/k` |
| joint number `k` of node `n` to the world, and its drive | `n.anchor/k` |
| sensor `s` of node `n` | `n.s` (an imu's are `n.s.acc` and `n.s.gyro`, a frame's `n.s.pos` and `n.s.quat`) |
| number `i` of the shapes that collide, or are drawn | `n.collision<i>`, `n.visual<i>` |
| the stage after joint `j` | `j.stage` |

A part merged into another's body has no body of its own: `made.body_of["l0"]` says which body a part is in. The
result also says which part each name came from, such as `made.joints["e0/0"]`, which is `("edges", "e0", "hinge")`.

Action and observation order are not part of CDRF: a controller maps names to indices itself.

### In format 4.0
The VSim and URDF converters, which are not on this branch, name things so:

| Graph element | Name in the output |
|---|---|
| node `n` | link/body `n` |
| joint `k` of edge `e` | `e/k` |
| anchor joint `k` of node `n` | `n.anchor/k` |
| site `s` of node `n`, and its sensor | `n.s` (MJCF: an imu's sensors are `n.s.acc` and `n.s.gyro`, a frame's `n.s.pos` and `n.s.quat`) |
| wrap at site `s` of node `n` (MJCF) | the geom `n.s.wrap` |
| hyperedge `h` | `h` (a coupling in VSim and URDF has no name: it is part of its follower joint) |
| actuator of a joint or hyperedge | the joint's or hyperedge's name |
| fixed joint of a rigid edge, kept as its own body | `e` |
| stage link after joint `j` | `j.stage` |
| what pins an anchored base `n` to the world | VSim: the link `n.anchor`, when the anchor has joints. URDF: the link `world`, with a fixed joint `n.anchor` when it has none |

Their result has `link_of` for `body_of`.

## Reference
- [[Specification/09 Converters#11.2 Names and bodies|§11.2 Names and bodies]]

## Relates To
- [[Pipeline/Converters/index|Converters]]: parent
- [[Nodes]] · [[Edges]]: where ids come from
