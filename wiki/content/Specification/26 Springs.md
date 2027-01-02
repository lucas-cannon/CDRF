---
title: "§29 Springs"
tags: [leaf]
---
<!-- wiki -->
## Summary
The `springs` schema: a spring that pulls a joint towards a value.
<!-- /wiki -->
## 29. Springs

`springs` is a standard schema (§14), version 1.0. It builds on `joints`, and on the `graph` whose types it is put on. On an edge type or a node type:

| Field | Value | Default | Meaning |
|---|---|---|---|
| `springs.joints` | joint name → spring | `{}`: none | the joints with a spring |
| `springs.joints.*.stiffness` **req** | ≥ 0, N·m/rad or N/m | — | torque or force for each unit from `rest` |
| `springs.joints.*.rest` | rad or m | `0` | the value it pulls towards, as the joint reads |

<!-- snippet: examples/schemas/springs.json | space.edge_types.knee_knee.springs -->
```json
"springs": {"joints": {"hinge": {"stiffness": 0.2, "rest": 0.1}}}
```
<!-- /snippet -->

1. A spring's damper is the joint's `damping` (§28).
2. `rest` is in the joint's own reading, so a zero offset (§26.1) moves it along.
<!-- wiki -->

## Relates To
- [[Specification/index|Specification]]: parent
- [[Specification/23 Joints|§26 Joints]]: the joints it is about
- [[Specification/25 Joint dynamics|§28 Joint dynamics]]: damping
<!-- /wiki -->
