---
title: "§28 Joint dynamics"
tags: [leaf]
---
<!-- wiki -->
## Summary
The `joint_dynamics` schema: what resists a joint's motion.
<!-- /wiki -->
## 28. Joint dynamics

`joint_dynamics` is a standard schema (§14), version 1.0. It builds on `joints`, and on the `graph` whose types it is put on. On an edge type or a node type:

| Field | Value | Default | Meaning |
|---|---|---|---|
| `joint_dynamics.damping` | joint name → ≥ 0, N·m·s/rad or N·s/m | `{}`: 0 for each | resistance in proportion to speed |
| `joint_dynamics.friction` | joint name → ≥ 0, N·m or N | `{}`: 0 for each | dry friction: resistance of the same size at any speed |
| `joint_dynamics.armature` | joint name → ≥ 0, kg·m² or kg | `{}`: 0 for each | inertia of what turns with the joint inside its drive, as felt at the joint |

<!-- snippet: examples/walker.cdrf | space.edge_types.knee_knee.joint_dynamics -->
```json
"joint_dynamics": {
  "damping": {"hinge": 0.137},
  "armature": {"hinge": 0.0001}
}
```
<!-- /snippet -->
<!-- wiki -->

## Relates To
- [[Specification/index|Specification]]: parent
- [[Specification/23 Joints|§26 Joints]]: the joints it is about
- [[Specification/26 Springs|§29 Springs]]: the other passive force
<!-- /wiki -->
