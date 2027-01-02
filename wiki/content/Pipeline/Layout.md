---
title: Layout
tags: [leaf]
---
## Summary
A layout is where every node of a robot is in the world, at rest: with every joint at zero. It starts from the robot's
[[Root|roots]] and walks out along the edges. The walker has one root, its torso, and the tree runs from it through
the knees down to the feet.

## Details
1. **Roots.** Every separate piece of a robot marks one node as its root. An anchored root is at its
   [[Anchors|anchor]]; one without an anchor is at the world's origin.
2. **Tree.** From each root the edges are followed breadth first, in the order of `edges` and from either end.
3. **Loops.** An edge left over closes a loop. The layout lists it and doesn't check that the two parts meet.
4. **Places.** Each step puts the next part where the ports and the edge type's ends say, with the joints at zero. A
   joint's zero offset is already in the ends, so it counts.

The choice of root changes no part's place relative to the others, only how the robot is written as a tree.

```python
lay = cdrf.layout(walker)
lay.roots           # ["torso"]
lay.order           # ["torso", "l0", "r0", "l1", "f1", "f0"]: each after the one it was reached from
lay.tree["l0"]      # ("torso", "e0")
lay.loops           # []
lay.pose["f0"].p    # (0.03, 0, -0.09), in the world
```

In the file's own terms it is the field `frames.layout`, worked out and never written. Constraints reach it through
functions such as `frames.depth()` and `frames.position(id)`. `cdrf.poses(walker, {("edges", "e0", "hinge"): 0.5})`
gives the same places with joints moved.

Format 4.0 chose a base by itself when a file named no root: the first anchored node, else the first.

## Rules
- A piece with no root, or with two, is refused when the file is read.
- Loops and several pieces are fine here. A converter may refuse them: the [[MJCF converter]] refuses a loop.

## Reference
- [[Specification/15 Frames#18.3 Roots|§18.3 Roots]] · [[Specification/15 Frames#18.4 The layout|§18.4 The layout]]

## Relates To
- [[Pipeline/index|Pipeline]]: parent
- [[Root]]: where it starts
- [[Anchors]]: where an anchored root is
- [[Pipeline/Converters/index|Converters]]: they write bodies in this order
