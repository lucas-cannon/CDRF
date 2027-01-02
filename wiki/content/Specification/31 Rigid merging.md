---
title: "§34 Rigid merging"
tags: [leaf]
---
<!-- wiki -->
## Summary
The `rigid_merging` schema: which parts a simulator may merge into one body with the part they are rigidly joined to. Merging makes a simulation
faster; keeping a part apart lets a program find it in the simulator.
<!-- /wiki -->
## 34. Rigid merging

`rigid_merging` is a standard schema (§14), version 1.0. It builds on `graph`.

On the space:

| Field | Value | Default | Meaning |
|---|---|---|---|
| `rigid_merging.merge` | bool | `true` | for the parts that say nothing themselves |

On a node type, and a node may set its own (§3.5):

| Field | Value | Default | Meaning |
|---|---|---|---|
| `rigid_merging.merge` | bool | the space's | whether the part may merge into the one it was reached from (§18.3) |

<!-- snippet: examples/schemas/rigid_merging.json | space -->
```json
"space": {
  "rigid_merging": {"merge": false},
  "node_types": {"Bracket": {"rigid_merging": {"merge": true}}}
}
```
<!-- /snippet -->

1. What a node says comes first, then its type, then the space. Without any of them, or without the schema, parts merge.
2. `false` keeps the part as a body of its own, named after it, even when it has no mass and no shapes. Parts further out may still merge into it.
3. `true` only allows it. It removes no joint, and a converter keeps a part apart when its sensors need that (§11.2).
4. It changes how a robot is simulated, not what it is: motion and total mass are the same either way.
<!-- wiki -->

## Relates To
- [[Specification/index|Specification]]: parent
- [[Specification/09 Converters|§11 Converters]]: where it is used, and what else keeps a part apart
- [[Specification/22 Rigid body|§25 Rigid body]]: the parts that are bodies
<!-- /wiki -->
