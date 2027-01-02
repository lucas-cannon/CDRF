---
title: "§32 Limit sweep"
tags: [leaf]
---
<!-- wiki -->
## Summary
The `limit_sweep` schema: how the limits of a join in a robot were found, by moving its joint until parts touch.
<!-- /wiki -->
## 32. Limit sweep

`limit_sweep` is a standard schema (§14), version 1.0. It builds on `joint_limits`, and on the `graph` whose edges it is put on. On an edge:

| Field | Value | Default | Meaning |
|---|---|---|---|
| `limit_sweep.swept_step` | ≥ 0, rad or m | not stated | how far the joint was moved between two checks for touching parts |
| `limit_sweep.swept_accuracy` | ≥ 0, rad or m | not stated | how closely the value where parts touch was then found |

<!-- snippet: examples/schemas/limit_sweep.json | robots.walker.edges.e1 -->
```json
"e1": {
  "joint_limits": {"range": {"hinge": [-0.4, 1.1]}},
  "limit_sweep": {"swept_step": 0.01, "swept_accuracy": 0.0005}
}
```
<!-- /snippet -->

1. The limits themselves are the edge's `joint_limits.range` (§27). An edge without `limit_sweep` data was not swept.
2. For a join with several joints, both numbers hold for every one of them.
3. Its data is on robots only, so it is not in the space hash. A file normally names it beside the space, as optional: no other
   value depends on it.
<!-- wiki -->

## Relates To
- [[Specification/index|Specification]]: parent
- [[Specification/24 Joint limits|§27 Joint limits]]: the range a sweep finds
<!-- /wiki -->
