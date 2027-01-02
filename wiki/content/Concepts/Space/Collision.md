---
title: Collision
tags: [leaf]
---
> **Lives in:** both. Types and the [[Core/A file|space]] say what can touch what; a robot may keep more of its own parts apart.

## Summary
Collision says which shapes of a part can touch things, and which parts are never checked against each other. By
default every part collides with every other except those it is joined to. The walker needs nothing more than to say
which shapes collide:

```json
"Knee": {"collision": {"shapes": {"link": {}}}, …}
```

An illustration of the rest: no palm hits its own fingers, and in one robot a fingertip may pass through a motor.

```json
"space": {"collision": {"exclude": [{"node_types": [["Palm"], ["re:Finger/.*"]]}]}, …},
"robots": {"hand": {"collision": {"exclude": [{"nodes": ["tip_1", "motor_5"]}]}, …}}
```

## Details
- **Shapes.** `collision.shapes` lists which of a part's [[Concepts/Space/Node types/Body/Shapes|Shapes]] collide, each with an optional `group` and, for a
  mesh, how `convex` to take it.
- **Joined parts.** The two nodes of an edge never collide, unless the edge type says `"collision": {"collide": true}`.
- **Left out.** `exclude` on the space lists pairs of [[Core/Values|Patterns]] over node types. `exclude` on a robot lists pairs
  of its nodes.
- **Groups.** `collision.groups` on the space names groups of shapes, and for each the groups it collides with. A
  shape that names none is in `default`, which collides with everything. `world` means everything outside the robot
  (the floor, objects).
- **Either way round.** Two shapes can touch when *either* group lists the other.
- **Nothing on friction.** What happens when two shapes touch is the `contact` schema's: see [[Concepts/Space/Materials|Materials]].

In Python, `cdrf.collision_pairs(robot)` gives the pairs of nodes to check.

## Rules
- Shapes, groups, types and nodes named must exist. `default` and `world` can't be defined.
- The shapes of one node never collide with each other.
- A robot's own `exclude` is not in the [[Core/Space hash|Space hash]].

## In simulators
In MJCF, from the [[MJCF converter]]:

| | Written as |
|---|---|
| joined by one joint | nothing: MuJoCo skips a body and the one it hangs on. An `<exclude>` when the one it hangs on can't move at all, where MuJoCo doesn't skip them |
| joined by joints in series | `<exclude>` |
| kept apart by an `exclude` | `<exclude>` |
| groups | `contype` and `conaffinity` bits; more than 29 groups are refused |
| `collide: true` across one joint | works when the one it hangs on can't move at all, else dropped and reported |
| `convex` other than `hull` | the hull, reported as emulated |

Skipping is per body, so it also covers parts merged into the two bodies. A foot merged into a shin can't hit the
thigh, though no edge joins them; that is reported.
Parts that can't move against each other are reported only when their edge says `collide: true`.

The converters for VSim and URDF are not on this branch.

## Reference
- [[Specification/18 Collision|§21 Collision]]

## Relates To
- [[Core/A file|Space]]: parent
- [[Concepts/Space/Node types/Body/Shapes|Shapes]]: what collides
- [[Concepts/Space/Materials|Materials]]: what happens where shapes touch
- [[Concepts/Space/Edge types/index|Edge types]]: `collide` on a join
