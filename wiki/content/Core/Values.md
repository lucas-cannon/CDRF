---
title: Values
summary: "What a space lets a robot set, within which range, and what holds when the robot sets nothing."
source:
  - src/cdrf/core.py
order: 2
---
A space says which values a robot may set, and within which range. The robot sets those it cares about, and the rest fall back
to what the space says.

```mermaid
flowchart LR
    Q{"Does the robot<br/>set it?"} --> Y["Yes: the robot's value,<br/>if it is in range"]
    Q --> N["No: what the space gives,<br/>a default or the type's value"]
    N --> D["Not given there either:<br/>the schema's default,<br/>where that schema is used"]
```

## Features: knobs of a type
A knee's length is a **feature**. The type declares it:

<!-- snippet: examples/walker.cdrf | space.node_types.Knee | keep features -->
```json
"Knee": {
  "features": {
    "length": {
      "type": "real",
      "min": 0.01,
      "max": 0.08,
      "default": 0.05,
      "unit": "m"
    }
  },
  …
}
```
<!-- /snippet -->

and each knee may set its own. `r0` sets none, so it is 0.05 m long:

<!-- snippet: examples/walker.cdrf | robots.walker.nodes | keep l0, l1, r0 -->
```json
"nodes": {
  "l0": {"type": "Knee", "features": {"length": 0.05}},
  "l1": {"type": "Knee", "features": {"length": 0.04}},
  "r0": {"type": "Knee"},
  …
}
```
<!-- /snippet -->

| `type` | Its range |
|---|---|
| `real`, `integer` | `min` and `max`, or a list of `values` |
| `enum` | a list of `values` |
| `bool`, `string` | any |

Each has a `default`. A feature means nothing by itself: it matters where an [[Core/Expressions|expression]] reads it.

## Parameters: knobs of the whole space
A **parameter** is declared in the same way, and has one value for the whole robot. All the walker's knees share one radius:

<!-- snippet: examples/walker.cdrf | space.parameters -->
```json
"parameters": {
  "scale": {"type": "real", "min": 0.5, "max": 2.0, "default": 1.0},
  "knee_radius": {
    "type": "real",
    "min": 0.004,
    "max": 0.01,
    "default": 0.006,
    "unit": "m"
  }
}
```
<!-- /snippet -->

and the robot sets both:

<!-- snippet: examples/walker.cdrf | robots.walker.parameters -->
```json
"parameters": {"scale": 1.0, "knee_radius": 0.006}
```
<!-- /snippet -->

## Fields: what schemas define
A **field** has a meaning that its schema gives it, such as `joints.initial`, where a joint starts. Whether a robot may set
one depends on its sort:

| Sort | The type has | One part or join may have |
|---|---|---|
| fixed | a value or an expression | nothing of its own |
| free | `{"$free": {"min": …, "max": …, "default": …}}` | a value in that range |
| settable | a value, an expression or nothing | a value in its place |

The author of the space leaves a field of one value free. The schema says which fields are settable: `joints.initial` is one.
The type starts the hinge at 0.5 rad,

<!-- snippet: examples/walker.cdrf | space.edge_types.torso_knee.joints | keep initial -->
```json
"joints": {"initial": {"hinge": 0.5}, …}
```
<!-- /snippet -->

and the right leg's join starts at −0.5:

<!-- snippet: examples/walker.cdrf | robots.walker.edges.e3.joints -->
```json
"joints": {"initial": {"hinge": -0.5}}
```
<!-- /snippet -->

Where a knee's ports are is fixed, so this is **refused**:

```json
"l0": {"type": "Knee", "frames": {"ports": {"out": {}}}}
```

```text
/robots/walker/nodes/l0/frames/ports:
  is fixed by the type 'Knee'
```

## Patterns: naming several types
Where a field or a constraint picks types, it holds a list of patterns:

| Pattern | Picks |
|---|---|
| `"Knee"` | the type of that name |
| `"re:Foot/.*"` | every type whose whole name matches: `Foot/Flat` and `Foot/Ball` |

A pattern that matches nothing is refused, so a typo doesn't pass.

**Code:** `src/cdrf/core.py`

**Exact rules:** [[Specification/02 Values|Specification: Values]]
