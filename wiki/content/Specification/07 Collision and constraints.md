---
title: "§9 Collision and constraints"
tags: [leaf]
---
<!-- wiki -->
## Summary
Where collision is stated, and the boolean rules every robot must keep.
Plain-words versions: [[Concepts/Space/Collision|Collision]], [[Core/How a schema works|Constraints]].
<!-- /wiki -->
## 9. Collision and constraints

### 9.1 Collision
<!-- wiki -->
What this is → [[Concepts/Space/Collision|Collision]]
<!-- /wiki -->

What can touch what is said by the `collision` schema (§21).

### 9.2 Constraints
<!-- wiki -->
What this is → [[Core/How a schema works|Constraints]]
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
- [[Concepts/Space/Collision|Collision]] · [[Core/How a schema works|Constraints]]: in plain words
<!-- /wiki -->
