---
title: CDRF Wiki
summary: "CDRF, the Co-Design Robot Format, is a JSON format for robots that are being designed: a catalogue of parts, and robots built from it."
---
**CDRF**, the Co-Design Robot Format, is a JSON format for robots that are being *designed*. One file holds a **space**, a
catalogue of parts and how they may join, and any number of **robots** built from it. The Python package `cdrf` checks the
file and converts a robot for a simulator: MuJoCo, for now.

```mermaid
flowchart LR
    F["<b>A .cdrf file</b><br/>a space and its robots"] --> R["<b>Read and check</b><br/>cdrf.read"]
    S["<b>Schemas</b><br/>what the data means"] --> R
    R --> M["<b>A robot</b><br/>every value<br/>worked out"]
    M --> C["<b>Convert</b><br/>to an MJCF file,<br/>for MuJoCo"]
```

Most examples on this wiki come from one small file, `examples/walker.cdrf`: a kit of walker parts and a two-legged robot
built from it, shown whole in the [[Complete example]]. Part of it: a knee may be 1 to 8 cm long and may join another
knee, and the robot has two of them joined.

<!-- snippet: examples/walker.cdrf | keep space.node_types.Knee.features.length.min, space.node_types.Knee.features.length.max, space.node_types.Knee.graph, space.edge_types.knee_knee, robots.walker.nodes.l0, robots.walker.nodes.l1, robots.walker.edges.e1.type | hide space.node_types.Knee.graph, space.edge_types.knee_knee -->
```json
{
  "space": {
    "node_types": {
      "Knee": {
        "features": {"length": {"min": 0.01, "max": 0.08, …}},
        "graph": {…},
        …
      },
      …
    },
    "edge_types": {"knee_knee": {…}, …},
    …
  },
  "robots": {
    "walker": {
      "nodes": {
        "l0": {"type": "Knee", "features": {"length": 0.05}},
        "l1": {"type": "Knee", "features": {"length": 0.04}},
        …
      },
      "edges": {"e1": {"type": "knee_knee", …}, …},
      …
    }
  },
  …
}
```
<!-- /snippet -->

| To | Go to |
|---|---|
| try it, in four steps | [[Guides/Quick start\|Quick start]] |
| see a whole file, with a picture of its robot | [[Complete example]] |
| learn how a file is read and checked | [[Core/index\|Core]] |
| look up what can be said of a part or a join | [[Schemas/index\|Schemas]], with a map of how they fit together |
| get a robot into a simulator | [[Converters/index\|Converters]] |
| write a space, or use the commands and the Python API | [[Guides/index\|Guides]] |
| know why the format is as it is | [[Decisions/index\|Decisions]] |
| look up a word | [[Glossary]] |
| find the page for a file of the code | [[Code map]] |
| see what is still missing | [[Not yet ported from format 4.0]] |
| check an exact rule | [[Specification/index\|Specification]] |
