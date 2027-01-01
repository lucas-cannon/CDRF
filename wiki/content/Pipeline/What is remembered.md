---
title: What is remembered
tags: [leaf]
---
## Summary
An open space keeps work from one robot to use in the next. It loads each schema's Starlark once, and it remembers the
parts it has seen: when a second walker has a knee 0.05 m long too, that knee's mass is not worked out again and its rules
are not run again. This saves time and never changes an answer.

```python
file = cdrf.read("examples/walker.cdrf")
file.robot(first)     # every part is worked out and checked
file.robot(second)    # only the parts that `first` did not have, the joins, and the robot as a whole
```

## Details
### Modules, loaded once
A rule, a check or an expression that calls a schema's function needs that schema's Starlark file. The file is loaded
at the first need, then kept frozen while the space is open. Each run still has its own variables, and counts its
own steps, so nothing passes from one run to the next.

### Configured types
What is remembered is a **configured type**: a node or edge type with one robot's settings filled in. The same goes for
hyperedge types and materials. It is recognised by three things:

1. the type, such as `Knee`;
2. everything the robot sets on it: [[Features]], and fields the type leaves free or settable;
3. the value of each robot [[Parameters|parameter]] that its results read. In the walker a knee reads `knee_radius` and a
   foot does not, so another `knee_radius` makes other knees and the same feet.

The id of the node or edge, what it is joined to, and whether it is a [[Root]] are no part of it. Two knees of the same length
are one configured type, in one robot or in two. A setting left at its default and the same value written out count as two.

### What is safe to reuse
The core decides this alone, from its own record of what each result read. A schema's author declares nothing, and no
setting can change it.

| A result of a type that read | Is |
|---|---|
| its own settings, the space, a material, the robot's parameters | remembered |
| anything else, such as the robot, a node, or the part at the other end of a join | worked out again in every robot |
| another value | as that value is, and it depends on the same parameters |

- **Only a valid robot leaves anything**, so a failure is never remembered: its problems are found anew each time.
- **A robot read with `check=False` leaves its values only for others read so.** A check that was skipped never counts as passed.
- **Limits count.** What passed under some limits on steps, call depth or modules is used only under the same or wider ones.
- **Python is trusted** to give the same result for the same input
  ([[Reference/11 Schemas#14.4 Python: derived values and changes|§14.4]]). `Diagnostics(verify_remembered=True)` tests that.

Joins are not remembered yet: a rule on an edge runs in every robot, and so does one on the whole robot.

### How much is kept
`Speed(remember=…)` has four levels, each with all of the one before:

| Level | Keeps of a configured type | Still done for it in each robot |
|---|---|---|
| `"nothing"` | nothing | everything |
| `"checks"` | that its checks, rules and constraints passed | its values are worked out |
| `"results"` | also what schemas' Python worked out, such as a mass | its other values, such as expressions |
| `"everything"` (default) | all its values | only what read beyond the type |

At most `max_remembered` configured types are kept, 5,000 by default. When there are more, the one used longest ago goes. Other
settings say which are worth keeping: see [[Python API]].

### Writing rules narrowly
A rule about one type can be remembered. A rule about the whole robot runs for every robot. So the same rule can cost a search
nothing or a lot, by how it is written:

- **Put a rule on the smallest thing it is about.** "Every port has a pose" goes on `graph.node_types`, where it runs once for
  each configured type. Put on `robot` with a loop over the nodes, it runs in full for every robot.
- **Ask for the robot only when you need it.** One `x.robot()` in a rule on a type makes it run again in every robot, also where
  it only reads a parameter: `x.parameter("scale")` does that without.
- **Split a rule that is partly narrow.** If half of it looks at the type and half at its neighbours, make it two rules.
- **The same goes for constraints and derived values.** A constraint `"on": {"node": ["Knee"]}` that reads `length` is
  remembered; one that calls `frames.depth()` is not.

## Rules
- No setting changes an answer: the same robots pass, with the same problems in the same order and the same values. The one
  exception, a very long chain of values, is in [[Python API]].
- An open space belongs to one thread. What it remembers goes when it is closed.

## Reference
- [[Reference/11 Schemas#14.4 Python: derived values and changes|§14.4 Derived values and changes]]
- [[Reference/11 Schemas#14.5 Starlark: rules and functions|§14.5 Rules and functions]]

## Relates To
- [[Pipeline/index|Pipeline]]: parent
- [[Resolve]]: how the values that are remembered are worked out
- [[Python API]]: the settings
- [[Parameters]]: what a configured type may depend on
