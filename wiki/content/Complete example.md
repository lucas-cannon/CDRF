---
title: Complete example
summary: One whole file, a kit of walker parts and a two-legged robot built from it, with a note on every piece.
source:
  - examples/walker.cdrf
tags: [leaf]
cssclasses: [wrap-code]
---
## Summary
One whole CDRF file, `examples/walker.cdrf`: a small kit of walker parts, and one two-legged robot built from it. Start
with the picture, then hover over the file to see what each section does. The table below it has the same notes.

## Details
### The robot
<svg viewBox="-100 -34 200 150" role="img" aria-label="Side view of the walker: a round torso, a leg of two knees and a flat foot on the right, and a leg of one knee and a ball foot on the left" style="display:block;width:100%;max-width:560px;margin:1rem auto;font-family:var(--codeFont);font-size:5px">
<circle cx="0" cy="0" r="30" fill="#9999a6"/>
<g stroke="#cc4d33" stroke-width="12" stroke-linecap="round" stroke-opacity="0.8"><path d="M30 0V50"/><path d="M30 50V90"/><path d="M-30 0V50"/></g>
<g fill="#84a59d"><rect x="28" y="90" width="4" height="20"/><circle cx="-30" cy="56" r="6"/></g>
<g fill="var(--light)" stroke="var(--dark)" stroke-width="0.8"><circle cx="30" cy="0" r="2"/><circle cx="30" cy="50" r="2"/><circle cx="30" cy="90" r="2"/><circle cx="-30" cy="0" r="2"/><circle cx="-30" cy="50" r="2"/></g>
<g fill="var(--dark)"><text x="0" y="2" text-anchor="middle" style="fill:#1a1a1a">torso</text><text x="42" y="2">e0</text><text x="42" y="27">l0: Knee, 5 cm</text><text x="42" y="52">e1</text><text x="42" y="72">l1: Knee, 4 cm</text><text x="42" y="92">e2</text><text x="42" y="105">f0: Foot/Flat</text><g text-anchor="end"><text x="-42" y="2">e3</text><text x="-42" y="27">r0: Knee, 5 cm</text><text x="-42" y="49">e4</text><text x="-42" y="60">f1: Foot/Ball</text></g></g>
</svg>

This is the robot in the file, seen from the side, drawn to scale with every joint at zero. Each coloured shape is a
**node** (a part). Each ringed dot is an **edge** (a join), and here every edge is a hinge with a motor. A `Knee` is one
leg segment. The motor of the hinge at its top sits in it, and the last knee in a leg also holds the motor of the foot's
hinge. The torso can slide forwards and back, move up and down, and pitch, but can't leave the plane of the picture.

### How the file is laid out

```text
cdrf, meta         format version; description and license
schemas            what only the robots use: names for groups of parts
space              the catalogue: what may be built
├─ schemas         what its data means: the set rigid_body_sim
├─ parameters      an overall scale, and the radius of every knee
├─ material_types  plastic
├─ node_types      the parts: Torso, Knee, Foot/Flat, Foot/Ball
├─ edge_types      joins: torso–knee, knee–knee, knee–foot
└─ constraints     rules every robot must keep
robots             robots built from that catalogue, by name
└─ walker
   ├─ space        which catalogue, by name and hash
   ├─ parameters   the scale and knee radius this robot uses
   ├─ nodes        its six parts
   ├─ edges        the five joins between them
   └─ components   which parts make each leg
```

Inside a type, each block is one schema's: `graph` has the ports, `frames` says where they are, `shapes` has the
geometry, and so on.

The space allows many robots: longer legs, other feet, other knee lengths. The robot picks one. Changing only the
robot gives a different one from the same catalogue, which is how a design search works.

### The whole file
Hover over any line to highlight its section and see what it does. Click or tap to keep the note open, so you can
follow its links; click again or press Esc to close it. The colours show what each piece is:

<p class="json-key"><span class="j-section">section</span> <span class="j-field">field</span> <span class="j-name">name the author chose, or a use of it</span> <span class="j-string">text or fixed word</span> <span class="j-number">number, true, false or null</span> <span class="j-expr">expression or pattern</span></p>

<!-- snippet: examples/walker.cdrf -->
```json
{
  "cdrf": "5.0",
  "meta": {
    "description": "The planar walker in the new form: a torso with two leg slots, knees, and flat or ball feet. It names one set of schemas, rigid_body_sim, which holds all a simulator of rigid bodies reads.",
    "license": "Apache-2.0"
  },
  "schemas": {
    "components": {"version": "1.0", "optional": true}
  },
  "space": {
    "name": "examples/walker",
    "schemas": {
      "rigid_body_sim": {"version": "1.0"}
    },
    "parameters": {
      "scale": {"type": "real", "min": 0.5, "max": 2.0, "default": 1.0},
      "knee_radius": {"type": "real", "min": 0.004, "max": 0.01, "default": 0.006, "unit": "m"}
    },
    "material_types": {
      "plastic": {
        "materials": {"density": 1000},
        "contact": {"surface": {"friction": {"static": 1.0, "dynamic": 1.0}, "restitution": 0}}
      }
    },
    "node_types": {
      "Torso": {
        "graph": {"ports": {"slot0": {"type": "slot"}, "slot1": {"type": "slot"}}},
        "frames": {"ports": {
          "slot0": {"xyz": ["${0.03 * scale}", 0, 0], "rpy": [0, "${pi/2}", 0]},
          "slot1": {"xyz": ["${-0.03 * scale}", 0, 0], "rpy": [0, "${pi/2}", 0]}
        }},
        "shapes": {"geometry": {"ball": {"sphere": {"radius": "${0.03 * scale}"}}}},
        "visual": {"shapes": {"ball": {"color": [0.6, 0.6, 0.65, 1]}}},
        "collision": {"shapes": {"ball": {}}},
        "materials": {"shapes": {"ball": {"material": "plastic"}}},
        "rigid_body": {},
        "joints": {
          "joints": {
            "x": {"type": "prismatic", "axis": [1, 0, 0]},
            "z": {"type": "prismatic", "axis": [0, 0, 1]},
            "pitch": {"type": "revolute", "axis": [0, 1, 0]}
          },
          "order": ["x", "z", "pitch"]
        },
        "joint_limits": {"range": {"x": [-100, 100], "z": [-100, 100]}}
      },
      "Knee": {
        "features": {
          "length": {"type": "real", "min": 0.01, "max": 0.08, "default": 0.05, "unit": "m"}
        },
        "graph": {"ports": {"in": {"type": "knee_in"}, "out": {"type": "knee_out"}}},
        "frames": {"ports": {"in": {}, "out": {"xyz": ["${length}", 0, 0]}}},
        "shapes": {"geometry": {"link": {
          "pose": {"xyz": ["${length/2}", 0, 0], "rpy": [0, "${pi/2}", 0]},
          "capsule": {"radius": "${knee_radius}", "length": "${length}"}
        }}},
        "visual": {"shapes": {"link": {"color": [0.8, 0.3, 0.2, 1]}}},
        "collision": {"shapes": {"link": {}}},
        "materials": {"shapes": {"link": {"material": "plastic"}}},
        "rigid_body": {},
        "sensors": {"sensors": {"tip": {"kind": "force", "pose": {"xyz": ["${length}", 0, 0]}}}}
      },
      "Foot/Flat": {
        "graph": {"ports": {"in": {"type": "foot_in"}}},
        "frames": {"ports": {"in": {}}},
        "shapes": {"geometry": {"sole": {"pose": {"xyz": [0.01, 0, 0]}, "box": {"size": [0.02, 0.012, 0.004]}}}},
        "collision": {"shapes": {"sole": {}}},
        "materials": {"shapes": {"sole": {"material": "plastic"}}},
        "contact": {"shapes": {"sole": {"friction": {"static": 1.5, "dynamic": 1.2}}}},
        "rigid_body": {}
      },
      "Foot/Ball": {
        "features": {
          "pattern": {"type": "enum", "values": ["plain", "spotted"], "default": "plain"}
        },
        "graph": {"ports": {"in": {"type": "foot_in"}}},
        "frames": {"ports": {"in": {}}},
        "shapes": {"geometry": {"ball": {"pose": {"xyz": [0.006, 0, 0]}, "sphere": {"radius": 0.006}}}},
        "collision": {"shapes": {"ball": {}}},
        "materials": {"shapes": {"ball": {"material": "plastic"}}},
        "rigid_body": {}
      }
    },
    "edge_types": {
      "torso_knee": {
        "graph": {"ends": {
          "torso": {"port_type": ["slot"]},
          "leg": {"port_type": ["knee_in"]}
        }},
        "joints": {"joints": {"hinge": {"type": "revolute", "axis": [0, 1, 0]}}, "moves": "leg", "initial": {"hinge": 0.5}},
        "joint_limits": {"stops": {"hinge": [-1.5, 1.5]}, "effort": {"hinge": 3.4}, "velocity": {"hinge": 6.81}},
        "joint_dynamics": {"damping": {"hinge": 0.137}, "armature": {"hinge": 0.0001}},
        "drives": {"drives": {"motor": {"joint": "hinge", "end": "leg", "control": "torque", "gear": 0.93, "action_range": [-1, 1]}}}
      },
      "knee_knee": {
        "graph": {"ends": {
          "upper": {"port_type": ["knee_out"]},
          "lower": {"port_type": ["knee_in"]}
        }},
        "joints": {"joints": {"hinge": {"type": "revolute", "axis": [0, 1, 0]}}, "moves": "lower"},
        "joint_limits": {"stops": {"hinge": [-1.5, 1.5]}, "effort": {"hinge": 3.4}, "velocity": {"hinge": 6.81}},
        "joint_dynamics": {"damping": {"hinge": 0.137}, "armature": {"hinge": 0.0001}},
        "drives": {"drives": {"motor": {"joint": "hinge", "end": "lower", "control": "torque", "gear": 0.93, "action_range": [-1, 1]}}}
      },
      "knee_foot": {
        "graph": {"ends": {
          "knee": {"port_type": ["knee_out"]},
          "foot": {"port_type": ["foot_in"]}
        }},
        "joints": {"joints": {"hinge": {"type": "revolute", "axis": [0, 1, 0]}}, "moves": "foot"},
        "joint_limits": {"stops": {"hinge": [-1.5, 1.5]}, "effort": {"hinge": 3.4}, "velocity": {"hinge": 6.81}},
        "joint_dynamics": {"damping": {"hinge": 0.137}, "armature": {"hinge": 0.0001}},
        "drives": {"drives": {"motor": {"joint": "hinge", "end": "knee", "control": "torque", "gear": 0.93, "action_range": [-1, 1]}}}
      }
    },
    "constraints": [
      {"on": {"node": ["Knee"]}, "expr": "length >= 2 * knee_radius", "description": "a knee is longer than it is wide"},
      {"expr": "graph.is_tree()", "description": "the walker is one piece with no loop"},
      {"expr": "len(drives.all()) <= 8", "description": "at most eight motors"}
    ]
  },
  "robots": {
    "walker": {
      "space": {"name": "examples/walker", "hash": "sha256:8227d5e8f476de2ba3964de0b3d50d40b7972ee04858eef749d9333cb27d414b"},
      "parameters": {"scale": 1.0, "knee_radius": 0.006},
      "nodes": {
        "torso": {"type": "Torso", "frames": {"root": true, "anchor": {}}},
        "l0": {"type": "Knee", "features": {"length": 0.05}},
        "l1": {"type": "Knee", "features": {"length": 0.04}},
        "f0": {"type": "Foot/Flat"},
        "r0": {"type": "Knee"},
        "f1": {"type": "Foot/Ball", "features": {"pattern": "spotted"}}
      },
      "edges": {
        "e0": {"type": "torso_knee", "graph": {"ends": {"torso": {"node": "torso", "port": "slot0"}, "leg": {"node": "l0", "port": "in"}}}},
        "e1": {"type": "knee_knee", "graph": {"ends": {"upper": {"node": "l0", "port": "out"}, "lower": {"node": "l1", "port": "in"}}}},
        "e2": {"type": "knee_foot", "graph": {"ends": {"knee": {"node": "l1", "port": "out"}, "foot": {"node": "f0", "port": "in"}}}},
        "e3": {"type": "torso_knee", "graph": {"ends": {"torso": {"node": "torso", "port": "slot1"}, "leg": {"node": "r0", "port": "in"}}}, "joints": {"initial": {"hinge": -0.5}}},
        "e4": {"type": "knee_foot", "graph": {"ends": {"knee": {"node": "r0", "port": "out"}, "foot": {"node": "f1", "port": "in"}}}}
      },
      "components": {"parts": {
        "left_leg": [{"node": "l0"}, {"node": "l1"}, {"node": "f0"}],
        "right_leg": [{"node": "r0"}, {"node": "f1"}]
      }}
    }
  }
}
```
<!-- /snippet -->

### What each piece does

| Path | What it says | More |
|---|---|---|
| `{ }` | A CDRF file is JSON. It holds a `space`, named `robots`, or both, as here. Unknown keys are refused. | [[01 Terms and files\|Terms and files]] |
| `cdrf` | The version of the format this file is written in. | [[01 Terms and files\|Terms and files]] |
| `meta` | Notes about the file. They sit outside the space, so they never change its hash. | [[01 Terms and files\|Terms and files]] |
| `schemas` | The schemas that only the robots use. `components` is optional: a reader without it can read the rest. | [[11 Schemas\|Schemas]] |
| `space` | The catalogue: every kind of part, every join allowed between them, and the rules. It describes every robot you may build, not one robot. | [[Core/A file\|Space]] |
| `space.schemas` | The schemas the space's data uses. `rigid_body_sim` is a set: one name for the 17 schemas that a simulator of rigid bodies reads. | [[11 Schemas\|Schemas]] |
| `space.parameters` | Knobs of the whole space. Any expression can read them, and a robot may set them. | [[Core/Values\|Parameters]] |
| `space.parameters.scale` | One size knob, from 0.5 to 2. Only the torso's size and slots use it. | [[Core/Values\|Parameters]] |
| `space.parameters.knee_radius` | The one radius of all the knees in a robot. | [[Core/Values\|Parameters]] |
| `space.material_types` | What parts are made of. Plastic has a density, from which masses are worked out, and a surface with friction and bounce. | [[Concepts/Space/Materials\|Materials]] |
| `space.node_types` | The kinds of part. The slash in `Foot/Flat` is only part of its name, but lets one pattern match every foot. | [[Concepts/Space/Node types/index\|Node types]] |
| `space.node_types.Torso` | A ball with two slots for legs. | [[Concepts/Space/Node types/index\|Node types]] |
| `space.node_types.Torso.graph` | Its two ports, both of type `slot`, so whatever fits one fits the other. | [[Ports]] |
| `space.node_types.Torso.frames` | Where the two ports are, on opposite sides. They move outwards as `scale` grows, and are turned so the legs point down. | [[Ports]], [[Frames and units]] |
| `space.node_types.Torso.shapes` | Its one shape, a sphere called `ball`. The blocks after it say that it is drawn, that it collides, and that it is plastic. | [[Concepts/Space/Node types/Body/Shapes\|Shapes]] |
| `space.node_types.Torso.rigid_body` | The torso is a rigid body. Nothing states its mass, so it is worked out from the shape and the density. | [[Mass and inertia]] |
| `space.node_types.Torso.joints` | How it moves against the world when a robot anchors it: slide in x, slide in z, and turn about y. No motor drives these. | [[Anchors]], [[Concepts/Space/Edge types/Joints\|Joints]] |
| `space.node_types.Torso.joint_limits` | The two slides are kept within 100 m. | [[Concepts/Space/Edge types/Joints\|Joints]] |
| `space.node_types.Knee` | One leg segment: a capsule with a force sensor. | [[Concepts/Space/Node types/index\|Node types]] |
| `space.node_types.Knee.features.length` | Each knee picks its own length, from 1 to 8 cm. `r0` doesn't, so it gets the default, 5 cm. | [[Core/Values\|Features]] |
| `space.node_types.Knee.graph` | Its ports `in` and `out`. They have types of their own, so that nothing can be joined to the wrong end. | [[Ports]] |
| `space.node_types.Knee.frames` | `in` is at the top and `out` at the far end. `${length}` is an expression, so `out` is further away on a longer knee. | [[Ports]], [[Core/Expressions\|Expressions]] |
| `space.node_types.Knee.shapes` | A capsule that follows the knee's `length` and the space's `knee_radius`. | [[Concepts/Space/Node types/Body/Shapes\|Shapes]], [[Core/Expressions\|Expressions]] |
| `space.node_types.Knee.sensors` | A force sensor at the far end. | [[Concepts/Space/Node types/Sensors\|Sensors]] |
| `space.node_types.Foot/Flat` | A flat box foot. | [[Concepts/Space/Node types/Body/Shapes\|Shapes]] |
| `space.node_types.Foot/Flat.contact` | The sole replaces the plastic's friction with more grip. | [[Concepts/Space/Materials\|Materials]] |
| `space.node_types.Foot/Ball` | A ball foot. Its port has the same type as the flat foot's, so it fits wherever that does. | [[Concepts/Space/Node types/Body/Shapes\|Shapes]], [[Ports]] |
| `space.node_types.Foot/Ball.features` | `pattern` is a feature of the author's own, which nothing reads. A converter lists it in the sidecar. | [[Core/Values\|Features]], [[Sidecar]] |
| `space.edge_types` | The joins allowed. If no edge type allows a connection, a robot can't have it. | [[Concepts/Space/Edge types/index\|Edge types]] |
| `space.edge_types.torso_knee` | A knee may hang off either torso slot, on a hinge. | [[Concepts/Space/Edge types/index\|Edge types]] |
| `space.edge_types.torso_knee.graph` | Its two ends, and the types of port each takes. Neither end is a parent. | [[Ports]] |
| `space.edge_types.torso_knee.joints` | One hinge about y. A positive value moves the leg, and it starts at 0.5 rad. | [[Concepts/Space/Edge types/Joints\|Joints]] |
| `space.edge_types.torso_knee.joint_limits` | The hinge has stops at ±1.5 rad, and limits on torque and speed. | [[Concepts/Space/Edge types/Joints\|Joints]] |
| `space.edge_types.torso_knee.joint_dynamics` | What resists the hinge: damping, and the inertia of the motor's turning parts. | [[Concepts/Space/Edge types/Joints\|Joints]] |
| `space.edge_types.torso_knee.drives` | The motor that turns the hinge. It is mounted in the leg. | [[Concepts/Space/Node types/Drives\|Drives]] |
| `space.edge_types.knee_knee` | A knee may hang off another knee, on a hinge whose motor is in the lower one. | [[Concepts/Space/Edge types/Joints\|Joints]], [[Concepts/Space/Node types/Drives\|Drives]] |
| `space.edge_types.knee_foot` | Any part with a port of type `foot_in` may go on the end of a knee. The motor is in the knee, so a foot needs none. | [[Concepts/Space/Edge types/Joints\|Joints]], [[Concepts/Space/Node types/Drives\|Drives]] |
| `space.constraints` | Rules every robot must keep: a knee is at least as long as it is wide, the robot is one piece with no loop, and it has at most eight motors. | [[Core/How a schema works\|Constraints]] |
| `robots.walker` | One robot built from the space, named `walker`. A file may hold many. | [[Concepts/Graph/index\|Graph]] |
| `robots.walker.space` | Which space this robot uses. The hash is the space's fingerprint: if the catalogue changes, it no longer matches and `cdrf check` says so. | [[Core/Space hash\|Space hash]] |
| `robots.walker.parameters` | The scale and the knee radius this robot uses. | [[Core/Values\|Parameters]] |
| `robots.walker.nodes` | The six parts in the picture. Each names its type and sets any features it needs to; the rest take their defaults. | [[Nodes]] |
| `robots.walker.nodes.torso` | The torso is the root, from which the robot is laid out, and is held at the world's origin, where its three joints let it move. | [[Root]], [[Anchors]] |
| `robots.walker.edges` | The five joins in the picture. Each names its edge type, and the node and port at each end. | [[Edges]] |
| `robots.walker.edges.e3.joints` | This hinge starts at −0.5 rad instead of the edge type's 0.5. | [[Edges]] |
| `robots.walker.components` | Names for groups of parts: which belong to the left leg and which to the right. | [[14 Components\|Components]] |

### Try it

```bash
cdrf check examples/walker.cdrf      # a valid file prints nothing
cdrf inspect examples/walker.cdrf    # the space and the robot, summarised
cdrf convert examples/walker.cdrf --to mjcf -o out/walker.xml
```

The last one writes a MuJoCo model, plus `out/walker.xml.json`, the [[Sidecar]]: what MuJoCo couldn't hold, and any
defaults filled in.

## Relates To
- [[index|CDRF Wiki]]: parent
- [[Core/A file|Space]]: the first half of the file
- [[Concepts/Graph/index|Graph]]: the second half
- [[Writing a space]]: build a smaller file yourself, step by step
- [[Command line]]: the commands above
