---
title: Features
tags: [leaf]
---
> **Lives in:** both. A type in the [[Concepts/Space/index|space]] declares a feature; a robot's nodes, edges and hyperedges set its value.

## Summary
A feature is a knob on a part. The space says what the knob is called, what type it is and which values it accepts; a
robot then turns it. A knee's length is a feature: every knee has one, but each knee in a robot can be a different
length.

In the walker, a knee has one:

```json
"Knee": {"features": {"length": {"type": "real", "min": 0.01, "max": 0.08, "default": 0.05, "unit": "m"}}, …}
```

and the robot sets it on each knee it likes:

```json
"l0": {"type": "Knee", "features": {"length": 0.05}},
"l1": {"type": "Knee", "features": {"length": 0.04}}
```

## Details
- **Where they live.** Types of every sort may have `features`: node types, edge types and hyperedge types, and
  materials, though nothing sets those, since a robot has no instances of them. The space's own [[Parameters]] are
  declared the same way, for the whole space.
- **Types.** `real`, `integer`, `bool`, `enum` and `string`.
- **Domain.** `min` and `max`, or a list of `values`. Every feature has a `default`, used when a robot sets none.
- **Who reads it.** [[Expressions]] read features by name: the knee's port sits at `${length}`. CDRF gives a feature
  no meaning of its own. One that nothing reads, like the ball foot's `pattern`, is yours: a part number, a colour
  name.
- **Features and fields.** A schema's **field** already has a meaning, such as `mass.total`. A type may leave a single
  field free for its robots, which saves a feature that would only be copied into it:
  `"mass": {"total": {"$free": {"min": 0.01, "max": 0.2, "default": 0.05}}}`. See [[Feature values]].

Format 4.0 also had fixed features, features shared by every node of a type, and features meant for one simulator. In
the new form a fixed number is written where it is used, and a shared one is a parameter: the walker's `knee_radius`.

## Rules
- `default` is required and must be in the domain. `values` can't be given with `min` or `max`, and lists each value
  once. Numbers are compared exactly.
- Feature values are literals, never expressions.
- A feature can't have the name of a parameter, of a schema the space names, or `pi`.

## In simulators
Simulators have no features. The [[Sidecar]] of a converted robot lists the value of every one, under `features`.

## Reference
- [[Specification/02 Values#3.3 Features|§3.3 Features]]: the field table
- [[Specification/02 Values#3.5 Fixed, free and settable|§3.5 Fixed, free and settable]]: fields that a robot sets

## Relates To
- [[Concepts/index|Concepts]]: parent
- [[Feature values]]: how each value is found
- [[Parameters]]: features of the whole space
- [[Expressions]]: how features are read
