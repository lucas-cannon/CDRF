---
title: "§9 Collision and constraints"
tags: [leaf]
---
<!-- wiki -->
## Summary
Which shapes collide with which, and the boolean rules every graph must keep.
Plain-words versions: [[Concepts/Space/Collision|Collision]], [[Constraints]].
<!-- /wiki -->
## 9. Collision and constraints

### 9.1 Collision

> **Format 4.0.** This section describes the format before it was split into schemas. Rigid shapes now have `collision` (§21).
<!-- wiki -->
What this is → [[Concepts/Space/Collision|Collision]]
<!-- /wiki -->

```json
"collision": {"groups": {"palm": {"collides_with": ["world"]}, "finger": {"collides_with": ["world", "finger"]}},
              "exclude": [["Palm", "@phalanx"]]}
```

| Field | Value | Default | Meaning |
|---|---|---|---|
| `groups` | name → `{"collides_with": [group, …]}` | `{}` | collision groups; the list holds this space's groups, `default` or `world` |
| `exclude` | list of `[pattern, pattern]` | `[]` | pairs of node-type patterns whose nodes never collide |

1. Every collision shape is in one group: the one it names, else `default`, which collides with everything.
2. Two shapes collide when either's group lists the other's (collision is symmetric); `world` means everything
   outside this graph.
3. The two nodes of an edge never collide unless its type says `collide: true`.
4. A converter **may** report a rule its simulator cannot express exactly.

### 9.2 Constraints
<!-- wiki -->
What this is → [[Constraints]]
<!-- /wiki -->

```json
"constraints": [
  {"expr": "graph.is_tree()", "description": "the walker is one piece with no loop"},
  {"on": {"node": ["Knee"]}, "expr": "length >= 2 * knee_radius"}
]
```

| Field | Value | Default | Meaning |
|---|---|---|---|
| `expr` **req** | an expression, written without `${…}` | — | must be `True` |
| `on` | one kind → patterns (§3.4) over its types | the robot | checked for each instance of those types; else once for each robot |
| `description` | text | — | what the reader says when it fails |

1. The result **must** be a bool; a number or string does not count as true or false.
2. The expression reads what §3.2 says: on an instance, what an expression on its type reads; for the robot,
   parameters, fields and functions.
3. A robot that breaks a constraint is invalid. The space's types are checked at their defaults for whether the expression can
   be worked out, not for whether it holds.
4. What an expression can't say, a rule of the space's own schema can (§14.5).

<!-- wiki -->

## Relates To
- [[Specification/index|Specification]]: parent
- [[Concepts/Space/Collision|Collision]] · [[Constraints]]: in plain words
<!-- /wiki -->
