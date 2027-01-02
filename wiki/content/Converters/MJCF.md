---
title: MJCF
summary: "The converter for MuJoCo: what each schema becomes in its XML, and what is dropped."
source:
  - src/cdrf/convert/mjcf.py
order: 1
---
The MJCF converter writes a robot as a MuJoCo model. The file holds the robot alone: put it in a scene of your own, with a
floor and lights.

```bash
cdrf convert examples/walker.cdrf --to mjcf -o out/walker.xml
```

## Bodies
Parts that can't move against each other become one body, unless a sensor or
[[Schemas/rigid_merging|rigid_merging]] keeps them apart. Joints in series get a light **stage** body between each two. The
walker's torso has three joints to the world:

```mermaid
flowchart LR
    A["torso.anchor/0.stage<br/>slides in x<br/>1e-5 kg"] --> B["torso.anchor/1.stage<br/>slides in z<br/>1e-5 kg"] --> T["<b>torso</b><br/>turns about y<br/>0.113 kg"]
```

`mjcf.convert(robot, keep_bodies=True)` keeps every part that has a mass, or can collide, as a body of its own,
and adds no stages.

## What each schema becomes
| Schema | Written | Dropped, unless it says otherwise |
|---|---|---|
| [[Schemas/graph\|graph]] | parts and joins as nested `<body>` | hyperedges; a loop is refused |
| [[Schemas/frames\|frames]] | `pos` and `quat`; a loose root gets a `<freejoint/>` | an anchor on a part that isn't a root is refused |
| [[Schemas/rigid_body\|rigid_body]], [[Schemas/mass\|mass]], [[Schemas/materials\|materials]] | `<inertial>`, always written out | a stated mass on a part without `rigid_body` |
| [[Schemas/shapes\|shapes]] | the type and size of a `<geom>` | |
| [[Schemas/visual\|visual]] | geoms that only show, with `rgba` | textures |
| [[Schemas/collision\|collision]] | geoms that collide, `contype` and `conaffinity`, `<exclude>` | pairs that MuJoCo never collides; a mesh's hull stands in for other `convex` |
| [[Schemas/contact\|contact]] | `friction`, `condim`, `margin`, and `solref` (emulated) | static friction beside another dynamic one, restitution, `stiffness` or `damping` without the other |
| [[Schemas/joints\|joints]] | `<joint>`, `hinge` or `slide` | a start other than 0 |
| [[Schemas/joint_limits\|joint_limits]] | `range`, `actuatorfrcrange` | velocity limits |
| [[Schemas/joint_dynamics\|joint_dynamics]] | `damping`, `frictionloss`, `armature` | |
| [[Schemas/springs\|springs]] | `stiffness`, `springref` | |
| [[Schemas/drives\|drives]] | `<motor>`, `<position>`, `<velocity>` | a drive without `control`, or a position or velocity drive without `kp`; `time_constant`, `ki`; for position and velocity also `gear`, and for velocity `kd` |
| [[Schemas/sensors\|sensors]] | a `<site>` and its sensor | cameras, rangefinders, noise |
| [[Schemas/rigid_merging\|rigid_merging]] | which rigid joins keep two bodies | |
| [[Schemas/solver\|solver]] | `<option>`, and the stages' mass | |

Two things to know when you run it:

- **Drives.** With action `u`, a position drive pushes with `kp·(u − position) − kd·speed`, and a velocity drive with
  `kp·(u − speed)`. Strong `kd` on a light part can make MuJoCo's default integrator unstable:
  `solver.integrator: "implicit"` helps.
- **Force sensors** read what the rest of the robot does to the part, so a part held up reads its weight upwards.

## Names
Names come from the robot's ids, so a part is easy to find:

| In the robot | In the XML |
|---|---|
| part `l0` | body `l0` |
| first joint of join `e0`, and its drive | `e0/0` |
| first joint of `torso` to the world | `torso.anchor/0` |
| sensor `tip` of `l0` | `l0.tip`; two for an imu (`.acc`, `.gyro`) or a frame (`.pos`, `.quat`) |
| first shape of `l0` that collides, or shows | `l0.collision0`, `l0.visual0` |

The result maps them back. A part merged into another has no body of its own, and `body_of` says where it went:

```python
import cdrf
from cdrf.convert import mjcf

file = cdrf.read("examples/walker.cdrf")
made = mjcf.convert(file.robots["walker"])
made.joints["e0/0"]   # ("edges", "e0", "hinge")
made.body_of["l0"]    # "l0"
mjcf.save(made, "out/walker.xml")
```

## The sidecar
`walker.xml.json` says which robot of which space this is, the value of each [[Core/Values|feature]], and what was not
written as it is. Part of the walker's:

```json
{
  "cdrf": "5.0",
  "target": "mjcf",
  "robot": "walker",
  "features": {"nodes": {"l0": {"length": 0.05}, …}},
  "report": [
    {
      "element": "edges/e0/joints/hinge",
      "what": "initial 0.5; the file starts at 0",
      "action": "dropped"
    },
    {
      "element": "nodes/torso",
      "what": "stage mass 1e-05 kg, inertia 1e-10 kg m²",
      "action": "default"
    },
    …
  ],
  …
}
```

## Meshes
MuJoCo reads **STL**, **OBJ** and **MSH**; other formats are refused. They are copied beside the XML, except that a text
STL is rewritten as a binary one, under a new name. Also refused:

- an STL of more than 200,000 faces;
- an STL or OBJ with fewer than 4 points, or a flat one that collides.

**Code:** `src/cdrf/convert/mjcf.py`

**Exact rules:** [[Specification/09 Converters|Specification: Converters]]
