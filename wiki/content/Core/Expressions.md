---
title: Expressions
summary: "An expression is a value written as a formula, `${…}`, that reads features, parameters and other fields."
source:
  - src/cdrf/expr.py
  - src/cdrf/starlark_runtime.py
  - src/cdrf/stdlib.star
  - src/cdrf/view.star
order: 3
---
An expression is a value written as a formula, between `${` and `}`. Change one knee's `length`, and its port and its shape
follow:

<!-- snippet: examples/walker.cdrf | space.node_types.Knee | keep frames, shapes -->
```json
"Knee": {
  "frames": {"ports": {"in": {}, "out": {"xyz": ["${length}", 0, 0]}}},
  "shapes": {
    "geometry": {
      "link": {
        "pose": {"xyz": ["${length/2}", 0, 0], "rpy": [0, "${pi/2}", 0]},
        "capsule": {"radius": "${knee_radius}", "length": "${length}"}
      }
    }
  },
  …
}
```
<!-- /snippet -->

```mermaid
flowchart LR
    L["The robot sets<br/>length = 0.05"] --> P["${length}<br/>port <b>out</b> is at 0.05"]
    L --> C["${length/2}<br/>the capsule's middle is at 0.025"]
    L --> G["${length}<br/>the capsule is 0.05 long"]
    K["The robot sets<br/>knee_radius = 0.006"] --> R["${knee_radius}<br/>the capsule's radius is 0.006"]
```

## Where one can be
On the types in the space, in place of a single number, bool or text. A robot holds plain values only.

| Written | Gives |
|---|---|
| `"${length/2}"` | the value itself, here a number |
| `"meshes/finger_${size}.stl"` | text, with the value in it |

## What a name reads
| Written | Reads |
|---|---|
| `length` | the type's own feature, else a parameter |
| `joint_limits.effort` | another field of the same part or join |
| `graph.is_tree()` | a function that a schema offers |
| `lower.length` | on an edge type: a feature of the part at the end called `lower` |

An end is known only in a robot, so an expression that reads across a join waits until there is one. A name that
doesn't exist is **refused**, with its place:

```json
"out": {"xyz": ["${lenght}", 0, 0]}
```

```text
/space/node_types/Knee/frames/ports/out/xyz/0:
  in expression '${lenght}': error: Variable `lenght` not found
```

## The language
Expressions are Starlark, a small language that looks like Python. It reaches no files, network, clock or random numbers, so
the same file always gives the same values.

| For | There is |
|---|---|
| choices | `a if length > 0.05 else b`, `and`, `or`, `not` |
| numbers | `pi`, `sqrt`, `sin`, `atan2`, `pow(a, b)`, `clamp(x, low, high)` and others |
| lists | `sum`, `len`, `min`, `max`, `average`, `distinct`, and `[… for x in …]` |

Why it is Starlark and not Python: [[Expressions are Starlark, not Python]].

## What a schema's Starlark reads
The functions and rules of a schema are Starlark too. Each gets `x`: a part, a join, a type, the robot or the space. All of
them are asked in the same way.

| Asked | Gives |
|---|---|
| `x.id`, `x.section` | its name, and where it is, such as `"nodes"` |
| `x.type()`, `x.robot()`, `x.space()` | its type, and what it is in |
| `x.feature("length")`, `x.parameter("scale")` | one value |
| `x.field("graph.ports")` | a schema's field |
| `x.elements("edges")`, `x.element("nodes", "l0")` | all of a section (of the robot or space), or one of it |

[[Core/How a schema works|How a schema works]] has an example.

**Code:** `src/cdrf/expr.py`, `src/cdrf/starlark_runtime.py`, `src/cdrf/stdlib.star`, `src/cdrf/view.star`

**Exact rules:** [[Specification/02 Values|Specification: Values]] and
[[Specification/13 What Starlark reads|Specification: What Starlark reads]]
