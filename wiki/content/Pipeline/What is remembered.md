---
title: What is remembered
tags: [leaf]
---
## Summary
An open space keeps work from one robot to use in the next. Each schema's Starlark is loaded once, and a part or a join
seen before is not worked out or checked again. This saves time and never changes an answer.

```python
file = cdrf.read("examples/walker.cdrf")
file.robot(first)     # all of it is worked out and checked
file.robot(second)    # only what is new in it
```

## Details
```mermaid
flowchart LR
    R(["A robot is read"]) --> Q{"Each part and join:<br/>seen before?"}
    Q --> U["Yes: use what is kept"]
    Q --> W["No: work it out<br/>and check it"]
    W --> K[("Kept, if the<br/>robot is valid")]
    R --> A["The robot as a whole,<br/>such as graph.is_tree():<br/>always done"]
```

### The same part
A part is the same when its type, what the robot sets on it and the [[Parameters|parameters]] it reads are the same. That
is a **configured type**. Its id, and what it is joined to, do not count.

| Robot | Part | Is |
|---|---|---|
| first | `Knee`, `length` 0.05 | worked out, then kept |
| second | `Knee`, `length` 0.05 | the same: used again |
| second | `Knee`, `length` 0.04 | new: worked out |
| third, with another `knee_radius` | `Knee`, `length` 0.05 | new: a knee reads `knee_radius` |
| third, with another `knee_radius` | `Foot/Flat` | the same: a foot does not read it |

A value left at its default and the same value written out count as two.

### The same join
A **join** is an edge with the nodes at its ends, or a hyperedge with its members. Which port is at which end always counts.
The rest depends on what the answer read:

| A rule or value on the join read | It is used again for |
|---|---|
| only port types | the same types at the same ports, whatever their lengths |
| a length, or anything else a robot sets | the same configured types at the same ports |
| the whole robot | nothing |

For a rule on an edge the ids count too, since the rule is given them.

### Never used again
- **A failure.** Only a valid robot leaves anything.
- **A check that `check=False` skipped.** It never counts as passed.
- **What passed under looser limits** than this robot's, on steps, call depth or modules.
- **Anything that read the whole robot.**

### Settings
```python
speed = cdrf.Speed(remember="checks", max_remembered=1000)
file = cdrf.read(path, settings=cdrf.Settings(speed=speed))
```

| `remember` | Keeps of a part or a join |
|---|---|
| `"nothing"` | nothing |
| `"checks"` | that its checks, rules and constraints passed |
| `"results"` | also what schemas' Python worked out, such as a mass |
| `"everything"` (default) | all its values |

At most `max_remembered` parts are kept, 5,000 by default, and as many answers about joins. `remember_joins=False` keeps
no joins. The other settings are in [[Python API]].

### Writing rules narrowly
Put a rule on the smallest thing it is about, and ask for the robot only when you need it.

| Remembered | Runs in every robot |
|---|---|
| a constraint on `Knee` nodes | a constraint on the robot, such as `graph.is_tree()` |
| `x.element("nodes", id)` | `x.robot().element("nodes", id)` |
| a rule on `graph.node_types` | the same rule on `robot`, with a loop over the nodes |

## Rules
- No setting changes an answer: the same robots pass, with the same problems in the same order and the same values. The one
  exception, a very long chain of values, is in [[Python API]].
- A schema's Python must give the same result for the same input. `Diagnostics(verify_remembered=True)` tests that.
- An open space belongs to one thread. What it remembers goes when it is closed.

## Reference
- [[Specification/11 Schemas#14.4 Python: derived values and changes|§14.4 Derived values and changes]]
- [[Specification/11 Schemas#14.5 Starlark: rules and functions|§14.5 Rules and functions]]

## Relates To
- [[Pipeline/index|Pipeline]]: parent
- [[Resolve]]: how the values that are remembered are worked out
- [[Python API]]: the settings
- [[Parameters]]: what a configured type may depend on
