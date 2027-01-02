---
title: A file
summary: "A `.cdrf` file is JSON that holds a space, robots built from it, or both, and names the schemas its data uses."
source:
  - src/cdrf/files.py
order: 1
---
A `.cdrf` file is JSON with two halves. The **space** is a catalogue: the kinds of part, and how they may join. The
**robots** are built from it. A file may hold either half or both.

```mermaid
flowchart LR
    F(["the example file,<br/>walker.cdrf"]) --> S["<b>space</b><br/>what may be built"]
    F --> R["<b>robots</b><br/>what is built"]
    S --> T["<b>types</b><br/>Torso, Knee, Foot/Flat"]
    S --> P["<b>parameters</b><br/>scale, knee_radius"]
    S --> C["<b>constraints</b><br/>the robot is one piece"]
    R --> N["<b>nodes</b><br/>l0 is a Knee"]
    R --> E["<b>edges</b><br/>e0 joins torso and l0"]
    R --> H["<b>its space</b><br/>by name and hash"]
```

The picture and the file below are the example `examples/walker.cdrf`, cut down; the [[Complete example]] shows it whole:

<!-- snippet: examples/walker.cdrf | keep cdrf, schemas, space, robots.walker.space, robots.walker.parameters, robots.walker.nodes.l0, robots.walker.edges.e0 | hide space.parameters, space.material_types, space.node_types.Torso, space.node_types.Knee, space.node_types.Foot/Flat, space.node_types.Foot/Ball, space.edge_types.torso_knee, space.edge_types.knee_knee, space.edge_types.knee_foot, space.constraints, robots.walker.edges.e0 -->
```json
{
  "cdrf": "5.0",
  "schemas": {"components": {"version": "1.0", "optional": true}},
  "space": {
    "name": "examples/walker",
    "schemas": {"rigid_body_sim": {"version": "1.0"}},
    "parameters": {…},
    "material_types": {…},
    "node_types": {
      "Torso": {…},
      "Knee": {…},
      "Foot/Flat": {…},
      "Foot/Ball": {…}
    },
    "edge_types": {
      "torso_knee": {…},
      "knee_knee": {…},
      "knee_foot": {…}
    },
    "constraints": […]
  },
  "robots": {
    "walker": {
      "space": {
        "name": "examples/walker",
        "hash": "sha256:8227d5e8f476de2ba3964de0b3d50d40b7972ee04858eef749d9333cb27d414b"
      },
      "parameters": {"scale": 1.0, "knee_radius": 0.006},
      "nodes": {"l0": {"type": "Knee", "features": {"length": 0.05}}, …},
      "edges": {"e0": {…}, …},
      …
    }
  },
  …
}
```
<!-- /snippet -->

## At the top
| Key | Holds |
|---|---|
| `cdrf` | the version of the format, `"5.0"` |
| `meta` | `description`, `authors`, `license`, `url` |
| `schemas` | the schemas that only the robots use |
| `space` | the catalogue |
| `robots` | each robot, by name |

A key that nothing defines is refused, here and everywhere below.

## In the space
| Key | Holds |
|---|---|
| `name` | a label, without spaces |
| `description` | what it is, in words |
| `schemas` | the schemas its data uses |
| `parameters` | knobs of the whole space: [[Core/Values\|Values]] |
| `node_types`, `edge_types`, `hyperedge_types` | the kinds of part, of join, and of relation over several: [[Schemas/graph\|graph]] |
| `material_types` | what parts are made of: [[Schemas/materials\|materials]] |
| `constraints` | rules every robot keeps: [[Core/How a schema works\|How a schema works]] |
| `files` | the files it uses, with their hashes |
| a schema's name | what that schema says of the whole space |

Inside a type, each block is one schema's: `graph` has a knee's ports, `frames` says where they are, `shapes` has its
geometry.

## In a robot
| Key | Holds |
|---|---|
| `space` | the `name` and [[Core/Space hash\|hash]] of its space, and a `path` when that is in another file |
| `description` | what it is, in words |
| `parameters` | its values for the space's parameters |
| `nodes`, `edges`, `hyperedges` | its parts, joins and relations, each with the `type` it is one of |
| a schema's name | what that schema says of the whole robot, such as [[Schemas/components\|components]] |

All the robots in a file are from one space.

## Files a space uses
Meshes, and schemas of the space's own, stay in files beside it. The space lists each in `files` by its path and SHA-256, so a
mesh can't change unnoticed.

```mermaid
flowchart LR
    M["A mesh is edited"] --> X["Its hash no longer matches:<br/>the file is refused"]
    X --> U["<b>cdrf files F</b><br/>writes the new hash"]
    U --> H["The space has a new hash:<br/>its robots must name it"]
```

A path is relative to the `.cdrf` file and stays inside its folder, so the folder can be shared as it is.

**Code:** `src/cdrf/files.py`

**Exact rules:** [[Specification/01 Terms and files|Specification: Terms and files]] and
[[Specification/03 Space and parameters|Specification: Space and parameters]]
