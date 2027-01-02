---
title: Reading a robot
summary: "Reading a file checks everything in it and gives robots whose values are all worked out, or says what is wrong and where."
source:
  - src/cdrf/core.py
  - src/cdrf/problems.py
  - src/cdrf/settings.py
order: 5
---
`cdrf.read` checks everything in a file. What it gives holds values only: every default that applies is filled in and
every expression worked out.

```python
file = cdrf.read("examples/walker.cdrf")
l0 = file.robots["walker"].element("nodes", "l0")
l0.feature("length")                      # 0.05
l0.field("frames.ports")["out"]["xyz"]    # [0.05, 0.0, 0.0]
l0.field("rigid_body.inertial")["mass"]   # 0.00656, in kg
```

## What happens, in order
```mermaid
flowchart TB
    A["<b>The file</b><br/>JSON, its keys, the hashes of its files"] --> B["<b>The schemas</b><br/>found, each with what it builds on"]
    B --> C["<b>The space</b><br/>every value of every type at its defaults,<br/>then rules, and that constraints can be worked out"]
    C --> D["<b>Each robot</b><br/>does it name this space, every value again,<br/>then rules and constraints"]
    D --> E(["The file is open:<br/>file.space, file.robots"])
```

A step that finds a problem stops those after it. What depends on a robot, such as the part at the other end of a join, waits
for the last step.

## Where a value comes from
1. What the robot sets, else what the type says, else the schema's default where that schema is used: see [[Core/Values|Values]].
2. Its [[Core/Expressions|expressions]] are worked out.
3. Other schemas may change it, as `joints` does to the ends of a join.

A field that a schema works out, such as `rigid_body.inertial`, comes from its Python instead.

## When something is wrong
`cdrf.read` raises `ValidationError`, and `cdrf.check` returns the same problems as a list. Each says where it is:

```python
# the walker, with l0 made 0.2 m long
cdrf.check("too_long.cdrf")
# ["/robots/walker/nodes/l0/features/length:
#   0.2 is outside 0.01..0.08"]
```

| Raised | Means |
|---|---|
| `ValidationError` | the file is wrong; `.problems` lists what was found |
| `NotFinished` | a limit was hit or the work was cancelled: nobody knows if the robot is valid |
| `Missing` | you asked for a value that isn't stated |
| `Unavailable` | you asked for a value that needs a schema this file was read without |

## Many robots in one space
A search opens its space once, then gives it one candidate after another, as a robot is written in a file:

```python
robot = file.robot(data, "candidate")   # checked
# the same, without rules and constraints
robot = file.robot(data, "candidate", check=False)
```

`check=False` still refuses a value that is missing, malformed or out of range. But a robot that breaks a rule may then have
wrong values, and nothing says so. [[Core/What is remembered|What is remembered]] is why the second robot is faster than the
first.

## Limits
A robot that takes too long is stopped. The others in the file are still checked, and then `cdrf.read` raises
`NotFinished` with the names of those that weren't.

```python
limits = cdrf.CheckLimits(seconds_per_robot=30)
file = cdrf.read(path, settings=cdrf.Settings(check_limits=limits))
```

| Limit | Default |
|---|---|
| `seconds_per_robot` | 5 |
| `seconds_to_load`, for the space | 30 |
| `steps_per_run`, of one piece of Starlark | 10,000 |
| `cancelled`, a function that is asked whether to stop | none |

The rest, and the settings for speed and for finding faults, are in the [[Python API]].

**Code:** `src/cdrf/core.py`, `src/cdrf/problems.py`, `src/cdrf/settings.py`

**Exact rules:** [[Specification/11 Schemas|Specification: Schemas]] and [[Specification/02 Values|Specification: Values]]
