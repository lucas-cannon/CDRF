---
title: Parameters
tags: [leaf]
---
> **Lives in:** both. The [[Concepts/Space/index|space]] declares a parameter; a robot sets it in its own `parameters`.

## Summary
Parameters are [[Features]] of the whole space rather than of one part: a knob any part can read. The
walker's `scale` grows or shrinks its torso, and `knee_radius` is the one radius all its knees have:

```json
"parameters": {"scale": {"type": "real", "min": 0.5, "max": 2.0, "default": 1.0},
               "knee_radius": {"type": "real", "min": 0.004, "max": 0.01, "default": 0.006, "unit": "m"}}
```

and the robot picks `"parameters": {"scale": 1.0, "knee_radius": 0.006}`.

## Details
- **One value per robot.** A robot that doesn't set a parameter has its `default`.
- **Declared like a feature:** the same types, the same `min`, `max` and `values`. For example
  `{"type": "integer", "values": [2, 4, 8], "default": 4}` permits only those three numbers.
- **Read by name.** Any [[Expressions|expression]] in the space reads a parameter by its bare name (`scale`), on any
  sort of type, and so does a constraint.
- **Instead of a shared feature.** What must be the same for every part of a kind is a parameter. Format 4.0 had
  `shared` features for it.

Format 4.0 also had parameters that named a group of types, one type or one robot. Those are gone: see [[Patterns]]
for groups.

## Rules
- A parameter can't have the name of a schema the space names, or `pi`, and no feature can have a parameter's name.
- Every value must be in its domain.

## In simulators
Simulators have no parameters: every value is worked out before a converter reads it.

## Reference
- [[Specification/03 Space and parameters#5. Parameters|§5 Parameters]]

## Relates To
- [[Concepts/Space/index|Space]]: parent
- [[Features]]: parameters are features of the space
- [[Expressions]]: what reads them
