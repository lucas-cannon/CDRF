---
title: "§20 Visual"
tags: [leaf]
---
<!-- wiki -->
## Summary
The `visual` schema: which of a part's shapes are drawn, and in what colour or texture.
<!-- /wiki -->
## 20. Visual

`visual` is a standard schema (§14), version 1.0. It builds on `graph` and `shapes`. On a node type:

| Field | Value | Default | Meaning |
|---|---|---|---|
| `visual.shapes` | shape name (§19) → look | `{}` | the shapes that are drawn |
| `visual.shapes.*.color` | 4 numbers in 0 … 1 | the program's choice | red, green, blue and opacity |
| `visual.shapes.*.texture` | path in the files table (§4.2) | none | an image on its surface |

<!-- snippet: examples/walker.cdrf | space.node_types.Knee.visual -->
```json
"visual": {"shapes": {"link": {"color": [0.8, 0.3, 0.2, 1]}}}
```
<!-- /snippet -->

1. A node type with `visual` data draws the shapes it lists and no others, so `{}` draws nothing.
2. A node type without it says nothing of how it looks. A program that draws it **may** show the shapes that collide
   (§21), if there are any.
<!-- wiki -->

## Relates To
- [[Specification/index|Specification]]: parent
- [[Specification/16 Shapes|§19 Shapes]]: the shapes it names
- [[Concepts/Space/Node types/Body/Shapes|Shapes]]: in plain words
<!-- /wiki -->
