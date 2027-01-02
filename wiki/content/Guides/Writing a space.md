---
title: Writing a space
summary: "A small space written by hand, step by step, ending with a robot in a simulator."
order: 2
---
We build an arm of two parts: a base that stands still, and a link that swings on it. The whole file is
`examples/arm.cdrf`.

```mermaid
flowchart LR
    B["<b>base</b>, a Base<br/>held to the world<br/>port <b>top</b>"] --- E(["<b>base_link</b><br/>a hinge<br/>and a motor"]) --- L["<b>link</b>, a Link<br/>0.15 m long<br/>port <b>in</b>"]
```

## 1. Name it, and say which schemas it uses
`rigid_body_sim` is a [[Schemas/index#set-rigid_body_sim-1-0|named set]]: all that a simulator of rigid bodies reads.

<!-- snippet: examples/arm.cdrf | space | keep name, schemas -->
```json
"space": {
  "name": "me/arm",
  "schemas": {"rigid_body_sim": {"version": "1.0"}},
  …
}
```
<!-- /snippet -->

## 2. A material
It gives shapes their [[Schemas/materials|density]] and their [[Schemas/contact|grip]].

<!-- snippet: examples/arm.cdrf | space.material_types -->
```json
"material_types": {
  "pla": {
    "materials": {"density": 1250},
    "contact": {
      "surface": {"friction": {"static": 0.6, "dynamic": 0.5}}
    }
  }
}
```
<!-- /snippet -->

## 3. The parts
Each schema says one thing about a part. The base is a block with a port on top:

<!-- snippet: examples/arm.cdrf | space.node_types.Base -->
```json
"Base": {
  "graph": {"ports": {"top": {"type": "mount"}}},
  "frames": {"ports": {"top": {"xyz": [0, 0, 0.02]}}},
  "shapes": {
    "geometry": {"block": {"box": {"size": [0.06, 0.06, 0.04]}}}
  },
  "collision": {"shapes": {"block": {}}},
  "materials": {"shapes": {"block": {"material": "pla"}}},
  "rigid_body": {}
}
```
<!-- /snippet -->

`"rigid_body": {}` asks for a mass worked out from the shapes. The link is the same, with a length that each link may set.
Its rod follows that length:

<!-- snippet: examples/arm.cdrf | space.node_types.Link | keep features, graph, shapes -->
```json
"Link": {
  "features": {
    "length": {
      "type": "real",
      "min": 0.05,
      "max": 0.2,
      "default": 0.1,
      "unit": "m"
    }
  },
  "graph": {"ports": {"in": {"type": "link_in"}}},
  "shapes": {
    "geometry": {
      "rod": {
        "pose": {"xyz": [0, 0, "${length/2}"]},
        "capsule": {"radius": 0.01, "length": "${length}"}
      }
    }
  },
  …
}
```
<!-- /snippet -->

## 4. The join
An [[Schemas/graph|edge type]] says which ports may join. This one adds a hinge, its limits and a motor:

<!-- snippet: examples/arm.cdrf | space.edge_types.base_link -->
```json
"base_link": {
  "graph": {
    "ends": {
      "base": {"port_type": ["mount"]},
      "link": {"port_type": ["link_in"]}
    }
  },
  "joints": {
    "joints": {"hinge": {"type": "revolute", "axis": [0, 1, 0]}},
    "moves": "link"
  },
  "joint_limits": {
    "stops": {"hinge": [-1.5, 1.5]},
    "effort": {"hinge": 2}
  },
  "drives": {
    "drives": {
      "motor": {"joint": "hinge", "end": "link", "control": "torque"}
    }
  }
}
```
<!-- /snippet -->

Check what you have. A valid file prints no problems:

```bash
cdrf check examples/arm.cdrf
```

## 5. A robot
`robots` stands beside `space`. Each robot names its space and the [[Core/Space hash|hash]] that `cdrf hash` prints. The
base is the root, where the robot starts, and its anchor holds it to the world:

<!-- snippet: examples/arm.cdrf | robots.arm -->
```json
"arm": {
  "space": {
    "name": "me/arm",
    "hash": "sha256:13175ddd49fa7a958da06fe592ea785997ce27e7d4b136a0e45c0ed0401def8e"
  },
  "nodes": {
    "base": {"type": "Base", "frames": {"root": true, "anchor": {}}},
    "link": {"type": "Link", "features": {"length": 0.15}}
  },
  "edges": {
    "e0": {
      "type": "base_link",
      "graph": {
        "ends": {
          "base": {"node": "base", "port": "top"},
          "link": {"node": "link", "port": "in"}
        }
      }
    }
  }
}
```
<!-- /snippet -->

Most changes to the space give another hash, so write it last.

## 6. Convert
```bash
cdrf convert examples/arm.cdrf --to mjcf -o out/arm.xml
```

## Rules of your own
A range says what one value may be. A [[Core/How a schema works|constraint]] can count, add up or look across a join:

| Rule, for the walker | `expr` | `on` |
|---|---|---|
| at most six knees | `len(graph.nodes(["Knee"])) <= 6` | |
| knees of 30 cm in all | `sum([n.feature("length") for n in graph.nodes(["Knee"])]) <= 0.3` | |
| a knee is no longer than the one above | `lower.length <= upper.length` | `{"edge": ["knee_knee"]}` |

The first two are checked once for the robot. In the last, `lower` and `upper` are the names of the join's ends.

For data that no schema has, see [[Guides/Writing a schema|Writing a schema]].
