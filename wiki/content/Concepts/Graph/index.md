---
title: Graph
tags: [node]
---
> **Lives in:** both. A robot holds its nodes, edges and hyperedges; the [[Core/A file|space]] holds their types.

## Summary
A graph is the parts of a robot and how they are joined: its nodes, edges and hyperedges. Where the
[[Core/A file|space]] says what's allowed, the graph says what is there. A design search produces robots,
each with its own graph; a converter turns one into a simulator file.

The walker's graph is a torso with two legs, a two-knee leg ending in a flat foot and a one-knee leg ending in a
spotted ball foot:

```json
"robots": {"walker": {"space": {"name": "examples/walker", "hash": "sha256:8227…"},
                      "parameters": {"scale": 1.0, "knee_radius": 0.006},
                      "nodes": {"torso": {"type": "Torso", "frames": {"root": true, "anchor": {}}},
                                "l0": {"type": "Knee", "features": {"length": 0.05}}, "l1": {"type": "Knee", …},
                                "f0": {"type": "Foot/Flat"}, "r0": {"type": "Knee"}, "f1": {"type": "Foot/Ball", …}},
                      "edges": {"e0": {"type": "torso_knee", "graph": {"ends": {"torso": {"node": "torso", "port": "slot0"},
                                                                                "leg": {"node": "l0", "port": "in"}}}}, …}}}
```

## Details
- **A schema like any other.** `graph` says which parts there are and what is joined to what, and nothing of where
  they are or how they move. Other schemas add that. It declares three kinds of element: node, edge and hyperedge.
- **A robot is more than its graph.** A file holds its robots by name under `robots`, any number of them, all of one
  space. Each names its space by name and [[Core/Space hash|Space hash]]; `path` says where the space is when it is in another file.
  Besides [[Nodes]], [[Edges]] and [[Hyperedges]], a robot sets [[Core/Values|Parameters]] and may have data of its own, such as
  the named groups of parts in `components`. How each value is found is on [[Core/Values|Feature values]].
- **Not a tree.** The two ends of an edge have names and no order, and a robot may branch, loop or be in separate
  pieces. Each piece marks one node as its [[Root]], from which it is laid out: see [[Layout]].
- **Asking about it.** Constraints call `graph.nodes()`, `graph.edges()`, `graph.neighbors(id)`,
  `graph.is_connected()` and `graph.is_tree()`.

## Rules
A robot is valid when all of these hold. `cdrf check` reports every problem it can find, not just the first (but an
invalid space stops it before the robots):
1. its space is found, and its name and hash match;
2. every type it names exists, and every value is of its type and in range;
3. every edge has both ends, each a port that exists and is of a [[Ports|port type]] that end takes;
4. no port has two edges;
5. every hyperedge fills each role with a member of a type the role allows;
6. the rules of every schema it is read with hold, such as one root in each piece;
7. every [[Core/How a schema works|constraint]] of the space holds.

Loops, separate pieces and a robot with no parts are all valid. A space that wants otherwise says so, as the walker
does with `graph.is_tree()`. A converter may still refuse what its simulator can't build.

## In simulators
The [[MJCF converter]] refuses a loop, and writes each separate piece as a tree of bodies of its own. Hyperedges are
dropped and reported. The converters for VSim and URDF are not on this branch.

## Reference
- [[Specification/08 Graph|§10 Graph]]
- [[Specification/01 Terms and files#2.1 Robots|§2.1 Robots]]

## Contains
- [[Nodes]]: parts
- [[Edges]]: joins
- [[Hyperedges]]: relations over several parts or joins
- [[Core/Values|Feature values]]: how each value is found

## Relates To
- [[Core/index|Core]]: parent
- [[Core/A file|Space]]: what a robot draws from
- [[Core/Reading a robot|Reading a robot]]: how it is checked
