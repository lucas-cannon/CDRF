---
title: "§23 Materials"
tags: [leaf]
---
<!-- wiki -->
## Summary
The `materials` schema: a section of materials in the space, and which one each shape is made of.
<!-- /wiki -->
## 23. Materials

`materials` is a standard schema (§14), version 1.0. It builds on `graph` and `shapes`. It declares a kind, `material`, with a section of types
in the space, `material_types`, and no instances.

| Field | On | Value | Default | Meaning |
|---|---|---|---|---|
| `materials.density` | a material | ≥ 0, kg/m³ | none: not known | mass per volume |
| `materials.shapes` | a node type | shape name (§19) → `{"material": name}` | `{}` | what each shape is made of |

```json
"material_types": {"plastic": {"materials": {"density": 1000}}},
"node_types": {"Knee": {"materials": {"shapes": {"link": {"material": "plastic"}}}}}
```

1. Other schemas put data on materials under their own names, as `contact` does (§24).
2. An expression on a material reads the space's parameters, and in a robot that robot's values of them. Every material is
   checked in every robot, used there or not.
3. A shape has at most one material. One without says nothing of what it is made of.
4. A schema that declares a kind can't be optional (§14.6).
<!-- wiki -->

## Relates To
- [[Specification/index|Specification]]: parent
- [[Specification/16 Shapes|§19 Shapes]]: the shapes it names
- [[Specification/21 Contact|§24 Contact]] · [[Specification/22 Rigid body|§25 Rigid body]]: what they are used for
- [[Concepts/Space/Materials|Materials]]: in plain words
<!-- /wiki -->
