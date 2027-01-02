---
title: Feature values
tags: [leaf]
---
> **Lives in:** both. The space gives defaults, and a robot gives values of its own.

## Summary
Every feature on every part ends up with one value. The robot sets the ones it cares about, and everything else
falls back to the space's defaults. The walker sets `l0`'s length; `r0` sets none, so it gets the knee's default,
0.05 m.

## Details
A [[Features|feature]]'s value is the one the instance sets in its own `features`, else the declaration's `default`.
[[Parameters]] work the same way, through the robot's `parameters`.

The fields of schemas come in three sorts:

| Sort | On the type | On the instance |
|---|---|---|
| **fixed** | a value or an expression | nothing: it has the type's |
| **free** | `{"$free": {"min": …, "max": …, "default": …}}` | a value, or nothing for the default |
| **settable** | a value, an expression or nothing | a value in place of the type's, or nothing |

The author of the space leaves a field free. Which fields are settable is for the schema to say. In the standard ones
they are `frames.anchor`, `joints.initial`, `joint_limits.range` and `rigid_merging.merge`. The walker's right leg
sets one: `"joints": {"initial": {"hinge": -0.5}}`.

A robot can have fields that no type has, such as `frames.root` on a node.

## Rules
- Setting a field that is fixed is refused.
- Every value must be in its domain, and a robot's values are literals.
- A settable map, such as `initial`, is replaced whole, not entry by entry.

## In simulators
Converters read the value that holds for each part. The [[Sidecar]] lists the features.

## Reference
- [[Specification/02 Values#3.3 Features|§3.3 Features]] ·
  [[Specification/02 Values#3.5 Fixed, free and settable|§3.5 Fixed, free and settable]]

## Relates To
- [[Concepts/Graph/index|Graph]]: parent
- [[Features]]: what is declared
