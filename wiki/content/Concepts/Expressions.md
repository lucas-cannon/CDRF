---
title: Expressions
tags: [leaf]
---
> **Lives in:** the [[Concepts/Space/index|space]], on its types. A robot only sets values; it never writes expressions.

## Summary
An expression is a value (a number, string or bool) worked out from features and parameters. A knee's far port sits
wherever its length says, so the walker writes the position as a formula instead of a number:

```json
"frames": {"ports": {"in": {}, "out": {"xyz": ["${length}", 0, 0]}}},
"shapes": {"geometry": {"link": {"pose": {"xyz": ["${length/2}", 0, 0], "rpy": [0, "${pi/2}", 0]},
                                 "capsule": {"radius": "${knee_radius}", "length": "${length}"}}}}
```

Change one knee's `length` and its port, shape and mass all follow.

## Details
- **Where.** Any single number, string or bool that a schema puts on one of the space's types. Not a whole list or
  map, and not a field its schema marks `plain`, such as a port's type.
- **Two forms.** A string that is exactly `"${…}"` gives the value itself (a number stays a number). `${…}` inside a
  longer string gives text, e.g. `"meshes/finger_${size}.stl"`. Numbers are written as JavaScript writes them (`3`,
  not `3.0`).
- **The language.** Starlark with floating-point math: `True`/`False`, `and`/`or`/`not`, `a if condition else b`, and
  `pow(a, b)`. It has lists, dictionaries and comprehensions, and a small library (`sin`, `sqrt`, `clamp`, `average`
  and others).
- **Names.** `length` reads the type's own [[Features|feature]], else a [[Parameters|parameter]].
  `joint_limits.effort` reads another field of the same element. On an edge type, `lower.length` reads a feature of
  the node at the end called `lower`; on a hyperedge type, a role's name does the same.
- **Functions.** A schema may offer functions: `graph.is_tree()`, `frames.depth()`, `joints.all()`, `drives.all()`. A
  space that needs its own brings a small schema with a Starlark file.
- **When.** A value is worked out when it is asked for. What reads the whole robot, or the node at an end, waits until
  there is a robot.

[[Constraints]] are expressions too, written without `${…}`.

## Rules
- An unknown name, a division by zero, a result that is not finite or the wrong type is refused, with the place in the
  file.
- A value that depends on itself is refused.
- Nothing outside the file can be reached: no files, network, clock or randomness. See [[Expressions are not code]].
- A feature can't have the name of a parameter, of a schema the space names, or `pi`.

## In simulators
Simulators never see expressions: a converter reads every value worked out.

## Reference
- [[Specification/02 Values#3.1 Expressions|§3.1 Expressions]]: the language
- [[Specification/02 Values#3.2 Scope|§3.2 Scope]]: what a name reads where
- [[Specification/13 What Starlark reads|§16 What Starlark reads]]: what a schema's functions see

## Relates To
- [[Concepts/index|Concepts]]: parent
- [[Features]]: what expressions read
- [[Constraints]]: expressions that must be true
- [[Resolve]]: when every expression is worked out
- [[Expressions are not code]]: why the language is Starlark
