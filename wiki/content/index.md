---
title: CDRF Wiki
tags: [node]
---
> **Format 5.0 is being built.** This wiki describes it. What no schema or converter of it holds yet, such as tendons or the VSim converter, is still described as it was in
> format 4.0, and each such page says so at its top.

## Summary
**CDRF**, the Co-Design Robot Format, is a JSON format for describing robots that are being *designed*, not just
simulated. Instead of one fixed robot, a CDRF file can describe a whole catalogue of parts and the rules for putting
them together, and then any number of robots built from it. Converters turn a robot into a simulator's own file:
MuJoCo's (MJCF) for now.

**To see one right away, open the [[Complete example]]**: a whole file, a picture of the robot it describes, and what
each piece does.

## Details
A CDRF file has two halves, and may hold either or both:

- **The space** is the catalogue: every kind of part, and every way they're allowed to join. Think of a box of
  construction pieces and the instructions saying which pieces click together.
- **The robots** are built from it: these particular pieces, clicked together like this.

A design search works inside one space and produces robots. Each robot names the space it came from by name and a
fingerprint (the [[Space hash]]), so it can't be mixed up with a different version of the catalogue.

What can be said of a part or a join comes from **schemas**, short definitions that each hold one sort of data:
`frames` says where things are, `shapes` what they look like, `joints` how they move. A file names the ones it uses. A
simulator, a search and a drawing program can then share a file, each reading the schemas it knows.

Most examples in this wiki come from `examples/walker.cdrf` ([[Complete example|shown in full]]): a torso with two leg
slots, knees, and flat or ball feet. Anything else says so.

### What's in a space
- **[[Concepts/Space/Node types/index|Node types]]**: the kinds of part. A knee is a node type: a plastic capsule
  with a port at each end (cut down here).

  ```json
  "Knee": {"graph": {"ports": {"in": {"type": "knee_in"}, "out": {"type": "knee_out"}}},
           "frames": {"ports": {"in": {}, "out": {"xyz": ["${length}", 0, 0]}}}, …}
  ```
- **[[Concepts/Space/Edge types/index|Edge types]]**: the permitted joins. "A knee may hang off another knee, on a
  hinge."

  ```json
  "knee_knee": {"graph": {"ends": {"upper": {"port_type": ["knee_out"]}, "lower": {"port_type": ["knee_in"]}}},
                "joints": {"joints": {"hinge": {"type": "revolute", "axis": [0, 1, 0]}}, "moves": "lower"}, …}
  ```
- **[[Features]]**: the knobs on each part. A knee's `length` can be anything from 1 to 8 cm; each knee in a robot
  picks its own.

  ```json
  "length": {"type": "real", "min": 0.01, "max": 0.08, "default": 0.05, "unit": "m"}
  ```
- **[[Parameters]]**: knobs for the whole space, like an overall `scale`.
- **[[Concepts/Space/Materials|Materials]]**: what parts are made of: density, friction, bounce.

  ```json
  "plastic": {"materials": {"density": 1000}, "contact": {"surface": {"friction": {"static": 1.0, "dynamic": 1.0}, "restitution": 0}}}
  ```
- **[[Concepts/Space/Collision|Collision]]** and **[[Constraints]]**: who may bump into whom, and rules every robot must keep ("a knee is
  longer than it is wide").

### What's in a robot
- **[[Nodes]]**: the parts. One of each separate piece is its [[Root]].

  ```json
  "l0": {"type": "Knee", "features": {"length": 0.05}}
  ```
- **[[Edges]]**: the joins, each naming the edge type that allows it.

  ```json
  "e1": {"type": "knee_knee", "graph": {"ends": {"upper": {"node": "l0", "port": "out"}, "lower": {"node": "l1", "port": "in"}}}}
  ```
- **[[Hyperedges]]**: relations over several parts or joins.
- Values for parameters, and data of its own, such as names for groups of its parts.

### What happens to a file
It is read against its schemas and checked, its values are [[Resolve|worked out]], its robots are [[Layout|laid out]]
from their roots, and a [[Pipeline/Converters/index|converter]] writes one of them, with a [[Sidecar]] listing
anything the simulator couldn't hold. See [[Pipeline/index|Pipeline]].

### Where to go next
- New to CDRF: the [[Complete example]], then [[Concepts/index|Concepts]], starting with [[Concepts/Space/index|Space]].
- Writing a file: [[Writing a space]], then [[Specification/index|Specification]] for every field.
- Using it: [[Python API]], [[Command line]].
- Why it is the way it is: [[Decisions/index|Decisions]].
- A word you don't know: [[Concepts/Glossary|Glossary]].

In the graph view, colour shows the Section, larger dots are Nodes (pages that group others), and the ringed dot is
the page you are on.

## Contains
- [[Complete example]]: a whole file, with a picture and what each piece does
- [[Concepts/index|Concepts]]: what each part of a CDRF file is, in plain words then technically
- [[Specification/index|Specification]]: the normative spec; SPEC.md is generated from these pages
- [[Pipeline/index|Pipeline]]: what happens to a file: reading, layout, hashing, converters
- [[Guides/index|Guides]]: the CLI, the Python API, writing a space
- [[Decisions/index|Decisions]]: choices made in the format and why
- [[Schemas/index|Schemas]]: a page for each schema, and a map of how they fit together
- [[Glossary|Glossary of pages]]: each page in one line
- [[Code map]]: which page explains which file of the package
