---
title: Constraints
tags: [leaf]
---
> **Lives in:** the [[Concepts/Space/index|space]]; checked on every robot.

## Summary
A constraint is a rule a robot must keep that a range alone can't say. A walker knee's length and the radius of its
knees each have a range, but a knee must also be longer than it is wide:

```json
"constraints": [
  {"on": {"node": ["Knee"]}, "expr": "length >= 2 * knee_radius", "description": "a knee is longer than it is wide"},
  {"expr": "graph.is_tree()", "description": "the walker is one piece with no loop"},
  {"expr": "len(drives.all()) <= 8", "description": "at most eight motors"}
]
```

## Details
- **What it is.** An [[Expressions|expression]], written without `${…}`, that must come out as `True`.
- **With `on`**, it is checked for each element of the types its [[Patterns]] pick: nodes, edges or hyperedges. It
  reads what an expression on that type would.
- **Without `on`**, it is checked once for each robot, and reads [[Parameters]], the robot's fields and the schemas'
  functions.
- **Across a join.** On an edge type, it reads the parts at both ends.
  `{"on": {"edge": ["knee_knee"]}, "expr": "lower.length <= upper.length"}` would make every leg taper. Format 4.0 had
  [[Not yet ported from format 4.0|`where`]] for that.
- **Counting and adding up.** `len(graph.nodes(["Knee"])) <= 6`, or
  `sum([n.feature("length") for n in graph.nodes(["Knee"])]) <= 0.3`. There are no built-in budgets.
- **More than one expression can say** goes in a rule of the space's own schema, written in Starlark.

## Rules
- A robot that breaks a constraint is invalid. `cdrf check` names the element and the constraint.
- The result must be true or false: a number or text is refused.
- The space's types are not held to it at their defaults, only the robots are. But an expression that can't be worked
  out is refused in the space already.

## In simulators
Nothing of a constraint reaches a simulator. A robot that breaks one is refused before it can be converted.

## Reference
- [[Specification/07 Collision and constraints#9.2 Constraints|§9.2 Constraints]]
- [[Specification/11 Schemas#14.5 Starlark: rules and functions|§14.5 Starlark: rules and functions]]: rules of a schema

## Relates To
- [[Concepts/Space/index|Space]]: parent
- [[Features]]: ranges are the simpler kind of rule
- [[Expressions]]: what a constraint is written in
