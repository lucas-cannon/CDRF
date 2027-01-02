---
title: Hyperedge types
tags: [node]
---
> **Lives in:** the [[Concepts/Space/index|space]]. A [[Hyperedges|hyperedge]] of a robot binds one to particular nodes
> or edges.

## Summary
A hyperedge type is a kind of relation over several nodes or edges, each playing a named **role**. An edge joins two
parts; a relation such as "these two joints curl together" can span as many as it needs. An illustration, since the
walker has none:

```json
"curl": {"graph": {"roles": {"leader": {"edge": ["knuckle"]}, "follower": {"edge": ["knuckle"]}}}}
```

and a robot binds one:
`"c0": {"type": "curl", "graph": {"members": {"leader": {"edge": "e0"}, "follower": {"edge": "e1"}}}}`.

## Details
- **Roles.** Each takes either nodes or edges, whose types its [[Patterns]] pick.
- **Inside it,** expressions read a member's features by its role's name: `leader.length`.
- **What it does.** `graph` says only that these belong together. What the relation does to the robot is for a schema
  that builds on `graph`, and no standard one does that yet. A space can bring its own.
- **Mechanisms of format 4.0.** There, a hyperedge type was one of three mechanisms: [[Not yet ported from format 4.0|couplings]], [[Not yet ported from format 4.0|tendons]] and
  [[Not yet ported from format 4.0|slider cranks]]. Couplings and tendons wait for a second version of the new form. `examples/gripper.cdrf`, which
  has both, is still in format 4.0 and is refused until then.

## Rules
- Every role has one member in each hyperedge, of a type it allows.

## In simulators
The [[MJCF converter]] drops every hyperedge and reports it. The converters for VSim and URDF are not on this branch.

## Reference
- [[Specification/08 Graph#10.3 Roles and members|§10.3 Roles and members]]

## Relates To
- [[Concepts/Space/index|Space]]: parent
- [[Hyperedges]]: one in a robot
