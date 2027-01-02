---
title: Edges
tags: [leaf]
---
> **Lives in:** a robot's [[Concepts/Graph/index|graph]]. Its type, the permission, lives in the space.

## Summary
An edge is one join in a robot, between two ports: this knee hangs off that slot of the torso. It names the
[[Concepts/Space/Edge types/index|edge type]] that allows it, and says which node and port is at each of its two ends:

```json
"e0": {"type": "torso_knee", "graph": {"ends": {"torso": {"node": "torso", "port": "slot0"},
                                                "leg":   {"node": "l0",    "port": "in"}}}},
"e3": {"type": "torso_knee", "graph": {"ends": {"torso": {"node": "torso", "port": "slot1"},
                                                "leg":   {"node": "r0",    "port": "in"}}},
       "joints": {"initial": {"hinge": -0.5}}}
```

## Details
- **Ends.** The edge type names them, here `torso` and `leg`. Both are always written out. Neither is the parent: an
  edge has no direction.
- **`features`** sets the edge type's features.
- **Fields of its own.** An edge may set what its type leaves to it: where its joints start (`joints.initial`; above,
  the right leg starts at −0.5 rad where the type says 0.5), and its own range for them (`joint_limits.range`). Each
  replaces the type's whole map, so a join with two joints states both.

## Rules
- The port at each end must exist, and be of a [[Ports|port type]] that end takes.
- A port carries at most one edge.

## In simulators
In MJCF an edge's joints are named `<edge>/<k>`, counting from 0. A rigid edge usually merges its two parts into one
body. A converter may enter an edge from either end: the joints are the same, and a positive value moves the same
part. The converters for VSim and URDF are not on this branch.

## Reference
- [[Specification/08 Graph#10.2 Ends|§10.2 Ends]]

## Relates To
- [[Concepts/Graph/index|Graph]]: parent
- [[Concepts/Space/Edge types/index|Edge types]]: the permission
- [[Concepts/Space/Edge types/Joints|Joints]]: what an edge's start and range are about
