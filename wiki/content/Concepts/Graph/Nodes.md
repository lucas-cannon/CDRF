---
title: Nodes
tags: [leaf]
---
> **Lives in:** a robot's [[Concepts/Graph/index|graph]]. Its type lives in the space.

## Summary
A node is one part in a robot: this knee, that foot. It names its [[Concepts/Space/Node types/index|node type]] and
sets that type's features:

```json
"l0": {"type": "Knee", "features": {"length": 0.05}},
"f1": {"type": "Foot/Ball", "features": {"pattern": "spotted"}},
"torso": {"type": "Torso", "frames": {"root": true, "anchor": {}}}
```

## Details
- **Its id** (`l0`) names it everywhere else: edges, components and a converter's output point at it.
- **`features`** sets features; any not set take their default.
- **A schema's data** may sit on a node too: what is true of this one part, such as being the [[Root]], or a field
  that its type leaves to it, such as where it is [[Anchors|anchored]].

## Rules
- The type must exist, and every value must be in its domain.
- Ids use `[A-Za-z0-9_-]`.

## In simulators
In MJCF a node is a body of its own name, unless it is merged into the body of the part it is rigidly joined to. The
[[Output names|converter's result]] says which body each node is in. MuJoCo keeps the name `world`, so a node called
that is refused. The converters for VSim and URDF are not on this branch.

## Reference
- [[Specification/08 Graph|§10 Graph]]
- [[Specification/01 Terms and files#2.1 Robots|§2.1 Robots]]: what every instance has

## Relates To
- [[Concepts/Graph/index|Graph]]: parent
- [[Concepts/Space/Node types/index|Node types]]: what a node is one of
- [[Core/Values|Feature values]]: how unset values are found
