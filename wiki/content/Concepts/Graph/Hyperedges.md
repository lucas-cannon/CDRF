---
title: Hyperedges
tags: [leaf]
---
> **Lives in:** a robot's [[Concepts/Graph/index|graph]]. Its type lives in the space.

## Summary
A hyperedge is one relation in a robot over several nodes or edges, each with a role in it. Two finger joints that
curl together would be one. An illustration, since the walker has none:

```json
"c0": {"type": "curl", "graph": {"members": {"leader": {"edge": "e0"}, "follower": {"edge": "e1"}}}}
```

## Details
- `members` gives each role of the [[Concepts/Space/Hyperedge types/index|hyperedge type]] its member: a node or an
  edge.
- `features` sets the type's features.
- A hyperedge says only that its members belong together. What the relation *does* is for another schema to say, and
  no standard schema does yet: [[Not yet ported from format 4.0|couplings]], [[Not yet ported from format 4.0|tendons]] and [[Not yet ported from format 4.0|slider cranks]] are still of format 4.0.

## Rules
- Every role has one member, of a type the role allows.
- Hyperedges join nothing: a robot held together only by one is in pieces.

## In simulators
The [[MJCF converter]] drops hyperedges and reports each. The converters for VSim and URDF are not on this branch.

## Reference
- [[Specification/08 Graph#10.3 Roles and members|§10.3 Roles and members]]

## Relates To
- [[Concepts/Graph/index|Graph]]: parent
- [[Concepts/Space/Hyperedge types/index|Hyperedge types]]: what it is one of
