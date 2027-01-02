---
title: Root
tags: [leaf]
---
> **Lives in:** a robot, on one of its [[Nodes|nodes]].

## Summary
The root is the node a robot is laid out from: "start here". Every separate piece of a robot marks exactly one. The
walker is one piece, and its root is the torso:

```json
"torso": {"type": "Torso", "frames": {"root": true, "anchor": {}}}
```

## Details
- **Always stated.** A reader never picks a root by itself, from an [[Anchors|anchor]] or from the order of the file.
  A robot of two fingers that aren't joined has two roots.
- **Any node may be one.** Its type doesn't have to allow it.
- **Where it is.** An anchored root is at its anchor. A root without one starts at the world's origin.
- **What it changes.** Which node is the root changes no part's place relative to the others, nor the sign of a joint.
  It decides how the robot is written as a tree, and which way is "towards the root" for a force sensor.
- **Asking for it.** Constraints call `frames.roots()`, `frames.parent(id)`, `frames.children(id)`,
  `frames.subtree(id)` and `frames.depth()`.

In format 4.0 a robot named one root, its type had to allow it, and without one the first anchored node was taken.

## Rules
- A piece with no root, or with more than one, is refused.

## In simulators
In MJCF each root is a body directly under the world, and its piece hangs from it as a tree. An anchored node that is
*not* a root is refused. The converters for VSim and URDF are not on this branch.

## Reference
- [[Specification/15 Frames#18.3 Roots|§18.3 Roots]]

## Relates To
- [[Concepts/Space/Node types/index|Node types]]: parent
- [[Anchors]]: how a node is held to the world
- [[Layout]]: what starts from the root
