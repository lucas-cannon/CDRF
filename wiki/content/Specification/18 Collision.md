---
title: "§21 Collision"
tags: [leaf]
---
<!-- wiki -->
## Summary
The `collision` schema: which of a part's shapes collide, and which parts are never checked against each other, for a whole
space or for one robot.
<!-- /wiki -->
## 21. Collision

`collision` is a standard schema (§14), version 1.0. It builds on `graph` and `shapes`. It says what can touch what. What happens
when they do is said by `contact` (§24).

### 21.1 Shapes that collide

On a node type:

| Field | Value | Default | Meaning |
|---|---|---|---|
| `collision.shapes` | shape name (§19) → collider | `{}` | the shapes that collide |
| `collision.shapes.*.group` | text | `"default"` | the group it is in (§21.2) |
| `collision.shapes.*.convex` | `hull`, `decompose`, `exact` | `"hull"` | a mesh only: collide its convex hull, convex pieces that make it up, or the mesh as it is |

A program that can't do what `convex` asks **must** say so.

### 21.2 What is left out

| Field | On | Value | Default | Meaning |
|---|---|---|---|---|
| `collision.collide` | an edge type | bool | `false` | whether the two nodes it joins collide with each other |
| `collision.exclude` | the space | list of `{"node_types": [patterns, patterns]}` (§3.4) | `[]` | no node of the first collides with one of the second |
| `collision.groups` | the space | name → `{"collides_with": [group, …]}` | `{}` | groups of shapes, and the groups each collides with |
| `collision.exclude` | a robot | list of `{"nodes": [node id, node id]}` | `[]` | these two nodes don't collide with each other |

```json
"space": {"collision": {"exclude": [{"node_types": [["Palm"], ["re:Finger/.*"]]}]}, …},
"robots": {"hand": {"collision": {"exclude": [{"nodes": ["tip_1", "motor_5"]}]}, …}}
```

1. `collides_with` lists groups of the space, `default` and `world`; it is required. `world` is everything outside the robot.
   A shape's `group` **must** be `default` or one of the space's groups.
2. `default` and `world` are always there, and **must not** be defined. `default` collides with everything.
3. A robot's own `exclude` is not in the space hash: robots of one space may differ in it.

### 21.3 Pairs of nodes

Two different nodes of a robot can collide when all of these hold:

1. each has at least one shape that collides;
2. no edge joins them, except of a type with `collide: true`;
3. no `exclude`, of the space or of the robot, has the pair, in either order;
4. some shape of one and some shape of the other are in groups that collide: one of the two groups is `default`, or either lists the other.

Two shapes collide when their nodes can, and their groups do. The shapes of one node never collide with each other. So any set of pairs of
nodes that are not joined can be asked for, by leaving the others out in the robot's `exclude`.
<!-- wiki -->

In Python, `cdrf.collision_pairs(robot)` gives the pairs, in the order of `nodes`.

## Relates To
- [[Specification/index|Specification]]: parent
- [[Specification/16 Shapes|§19 Shapes]]: the shapes it names
- [[Specification/21 Contact|§24 Contact]]: what happens where two shapes touch
- [[Concepts/Space/Collision|Collision]]: in plain words
<!-- /wiki -->
