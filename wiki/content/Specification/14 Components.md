---
title: "§17 Components"
tags: [leaf]
---
<!-- wiki -->
## Summary
The `components` schema: names for groups of parts on a robot, such as its left leg.
<!-- /wiki -->
## 17. Components

`components` is a standard schema (§14), version 1.0. It builds on `graph` only. On a robot:

| Field | Value | Default | Meaning |
|---|---|---|---|
| `components.parts` | name → list of parts | `{}` | the parts of each component |
| `components.parts.*.*.node` **req** | node id | — | one part |

<!-- snippet: examples/walker.cdrf | robots.walker.components -->
```json
"components": {
  "parts": {
    "left_leg": [{"node": "l0"}, {"node": "l1"}, {"node": "f0"}],
    "right_leg": [{"node": "r0"}, {"node": "f1"}]
  }
}
```
<!-- /snippet -->

1. A part is listed once in a component. It may be in several components, or in none.
2. The parts of a component need not be joined to each other, and a component may be empty.
3. Its data is on robots only, so it is not in the space hash. A file normally names it beside the space, as optional:
   nothing else in a robot depends on it.
<!-- wiki -->

## Relates To
- [[Specification/index|Specification]]: parent
- [[Specification/08 Graph|§10 Graph]]: the nodes it points at
<!-- /wiki -->
