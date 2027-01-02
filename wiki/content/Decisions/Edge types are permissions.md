---
title: Edge types are permissions
summary: "Parts may join only where the space has an edge type for it. Nothing is inferred from shapes or names."
order: 2
---
**The choice.** A space lists each kind of join that it allows, as an **edge type**. A join in a robot names one, and is valid
only if its two ports are of the types that the edge type takes.

<!-- snippet: examples/walker.cdrf | space.edge_types.knee_foot | keep graph -->
```json
"knee_foot": {
  "graph": {
    "ends": {
      "knee": {"port_type": ["knee_out"]},
      "foot": {"port_type": ["foot_in"]}
    }
  },
  …
}
```
<!-- /snippet -->

```mermaid
flowchart LR
    K["Knee, port <b>out</b>"] -->|"knee_foot: allowed"| F["Foot, port <b>in</b>"]
    T["Torso, port <b>slot0</b>"] -.->|"no edge type: refused"| F2["Foot, port <b>in</b>"]
```

**Why**
- A design search must never build a robot that the space didn't mean to allow. A list can be checked.
- The edge type is also the place for what belongs to the join itself: its joints, their limits, its motors.

**What it costs**
- Each new kind of join has to be written down, even one that looks obvious. Port types keep the list short, since all
  parts with a port of one type share the edge type.
- What port types can't say, such as at most six knees, needs a [[Core/How a schema works|constraint]].

See [[Schemas/graph|graph]].
