---
title: Anchors
tags: [leaf]
---
> **Lives in:** both. A robot's [[Nodes|node]] says where it is held to the world, or its type does for every node of it.

## Summary
An anchor is where a part is held to the world. Without joints of its own the part is held still; with them it can
slide or turn from there. The walker's torso can slide in x and z and turn about y, which is how a 2D walker is
tested. Its type has the joints:

```json
"Torso": {"joints": {"joints": {"x": {"type": "prismatic", "axis": [1, 0, 0]},
                                "z": {"type": "prismatic", "axis": [0, 0, 1]},
                                "pitch": {"type": "revolute", "axis": [0, 1, 0]}},
                     "order": ["x", "z", "pitch"]}, …}
```

and the robot holds the torso at the world's origin:
`"torso": {"type": "Torso", "frames": {"root": true, "anchor": {}}}`. Leave the anchor out, and the same torso floats
free.

## Details
- **`frames.anchor`** is a [[Frames and units|pose]] in the world frame. On a node it holds that node; on a node type,
  every node of the type, though a node may set its own.
- **Joints to the world** are a node type's `joints`, written as on an edge type (see [[Concepts/Space/Edge types/Joints|Joints]]) but without `moves`:
  the world is always held. They do nothing while a node has no anchor. Limits, springs and drives go beside them: the
  torso's `joint_limits.range` keeps it within 100 m.
- **Any number of nodes** may be anchored. An anchor makes no node the [[Root]], and a root needs none.

In format 4.0 an anchor was a feature whose options each listed joints. In the new form a part that some robots hold
and others don't has its anchor on the nodes.

## Rules
- A node of a type with an anchor can't be let go again.
- Joints to the world have no zero offset: the anchor is where the node is at rest.
- Where the world frame itself is put, in a simulator or a room, is not part of CDRF.

## In simulators
In MJCF the joints of an anchor are between the world and the root's body, named `<node>.anchor/<k>`, with a stage
body between each two. A root without an anchor gets a `<freejoint/>`. An anchored node that isn't a root is refused.
The converters for VSim and URDF are not on this branch.

## Reference
- [[Specification/15 Frames#18.2 Ports, joins and anchors|§18.2 Ports, joins and anchors]]
- [[Specification/23 Joints#26.1 Fields|§26.1 Fields]]: joints to the world

## Relates To
- [[Concepts/Space/Node types/index|Node types]]: parent
- [[Root]]: often the anchored part
- [[Concepts/Space/Edge types/Joints|Joints]]: how it may move from there
- [[Layout]]: where an anchored root starts
