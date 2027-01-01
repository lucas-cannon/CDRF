---
title: What is remembered
tags: [leaf]
---
## Summary
An open space keeps work from one robot to use in the next. It loads each schema's Starlark once, and it remembers the
parts it has seen: when a second walker has a knee 0.05 m long too, that knee's mass is not worked out again and its rules
are not run again. It remembers joins too: that an edge fits the two ports it joins. This saves time and never changes an answer.

```python
file = cdrf.read("examples/walker.cdrf")
file.robot(first)     # every part is worked out and checked
file.robot(second)    # only the parts and joins that `first` did not have, and the robot as a whole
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
| a feature or field of the part at the other end of a join | remembered of the join (below) |
| anything else, such as the whole robot | worked out again in every robot |
| another value | as that value is, and it depends on the same parameters |

- **Only a valid robot leaves anything**, so a failure is never remembered: its problems are found anew each time.
- **A robot read with `check=False` leaves its values only for others read so.** A check that was skipped never counts as passed.
- **Limits count.** What passed under some limits on steps, call depth or modules is used only under the same or wider ones.
- **Python is trusted** to give the same result for the same input
  ([[Reference/11 Schemas#14.4 Python: derived values and changes|§14.4]]). `Diagnostics(verify_remembered=True)` tests that.

### Joins
A **join** is an edge with the nodes at its ends, or a hyperedge with its members. Two sorts of answer are remembered of it: that a rule on
the edge found nothing wrong, and what the edge's type read across it, such as an effort of `${upper.length * 50}`.

A join is recognised by what the answer actually read. These always count: the types joined, and which port is at which
end. So two types that fit at one pair of ports are not taken to fit at another. The rest depends on the answer:

| The answer read | It is used again for |
|---|---|
| only what the types fix, such as the type of a port | the same types at the same ports, **whatever the robot sets on them**: a knee with a new length keeps its join |
| something a robot can set on a type, or that depends on it, such as a length or a port's place | the same configured types at the same ports |
| a robot parameter | the same value of it |
| a field of the edge's or the node's own | the same value of it |
| anything else of the robot | nothing: it is found again in every robot |

- **A rule on an edge also counts the ids** of the edge and of the nodes it joins. Such a rule is given those ids, and the core cannot see whether it
  tells one from another. So the same join under other ids is checked once more. What a type reads across a join does not see ids, so there they do not count.
- **The safeguards are those above**: a failure is never remembered, a check that was skipped never counts as passed, and limits count.
- **A join leans on its types.** An answer that read what the robot sets on a type is kept only when that type is, so the settings that leave
  out a type leave out such answers as well. One that read only port types is kept all the same.

`Speed(remember_joins=False)` turns this off.

### How much is kept
`Speed(remember=…)` has four levels, each with all of the one before:

| Level | Keeps of a configured type, or of a join | Still done for it in each robot |
|---|---|---|
| `"nothing"` | nothing | everything |
| `"checks"` | that its checks, rules and constraints passed | its values are worked out |
| `"results"` | also what schemas' Python worked out, such as a mass | its other values, such as expressions |
| `"everything"` (default) | all its values | only what read the whole robot |

At most `max_remembered` configured types are kept, 5,000 by default, and as many answers about joins. When there are more, the one used longest ago goes. Other
settings say which are worth keeping: see [[Python API]].

### Writing rules narrowly
A rule about one type or one join can be remembered. A rule about the whole robot runs for every robot. So the same rule can cost a search
nothing or a lot, by how it is written:

- **Put a rule on the smallest thing it is about.** "Every port has a pose" goes on `graph.node_types`, where it runs once for
  each configured type. Put on `robot` with a loop over the nodes, it runs in full for every robot.
- **Ask for the robot only when you need it.** One `x.robot()` in a rule on a type makes it run again in every robot, also where
  it only reads a parameter: `x.parameter("scale")` does that without.
- **On an edge, follow the pointer from the edge.** `x.element("nodes", end["node"])` gives the same node as
  `x.robot().element("nodes", end["node"])`, and only the first can be remembered: the second asks for the robot.
- **Split a rule that is partly narrow.** If half of it looks at the type and half at its neighbours, make it two rules. On an edge, keep what needs
  only the port types apart from what needs a length.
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
