---
title: Converters
summary: "A converter is a program that writes one robot as a simulator's file, and reports what the simulator can't hold."
source:
  - src/cdrf/convert/__init__.py
  - src/cdrf/convert/_common.py
order: 3
---
A converter writes one robot as a simulator's file. There is one for now: [[Converters/MJCF|MJCF]], the XML of MuJoCo.

```mermaid
flowchart LR
    R["<b>A robot</b><br/>read and checked"] --> C["<b>Converter</b>"]
    C --> X["<b>walker.xml</b><br/>what the simulator<br/>loads"]
    C --> S["<b>walker.xml.json</b><br/>the sidecar: what was<br/>lost or changed"]
    C --> M["<b>Mesh files</b>,<br/>if it has any"]
```

It goes one way. Nothing reads a simulator's file back: change the CDRF file and convert again. [[One-way conversion]] says why.

## What becomes of each value
No simulator holds all that CDRF can say. The **sidecar** lists what didn't go across as it is, but not what
means nothing to a simulator, such as the `end` a drive is mounted in:

| When | The converter | `action` |
|---|---|---|
| the simulator has the same thing | writes it | no entry |
| the file leaves open a number it needs | picks one | `default` |
| the simulator has something near | writes that | `emulated` |
| the simulator has nothing like it | leaves it out | `dropped` |
| the robot can't be built at all | refuses, and says why | no file |

With `--strict`, or `strict=True`, it also refuses whatever it would emulate or drop.

## What each does
- It asks the [[Schemas/index|schemas]] for its values, so it never meets an [[Core/Expressions|expression]].
- It refuses a file that lacks a schema it needs, or requires one it doesn't know. An `optional` one that it doesn't know
  is dropped.
- It passes over [[Schemas/components|components]], [[Schemas/limit_sweep|limit_sweep]] and
  [[Schemas/symmetries|symmetries]], which say nothing that a simulator could use.
- Each separate piece of a robot becomes a tree of bodies under the world.

## Known gaps
| What | Today |
|---|---|
| Simulators | only MuJoCo |
| A robot with a loop | refused |
| A part held to the world that isn't a [[Schemas/frames\|root]] | refused |
| Hyperedges | dropped |
| A joint that starts away from 0 | starts at 0, and is reported |
| Velocity limits, `time_constant`, `ki`, and the `kd` of a velocity drive | dropped |
| Restitution, textures, sensor noise, cameras, rangefinders | dropped |
| Meshes that collide | as their convex hull, whatever `convex` asks |
| `applied` in the sidecar, for what a helper sets up after loading | always empty |
| MuJoCo 4.1 and later | not tested; the tests run on 3.2 up to 4.1 |

The [[Not yet ported from format 4.0|converters for VSim and URDF]] have not been brought over yet.

<!-- children -->
- [[Converters/MJCF|MJCF]]: The converter for MuJoCo: what each schema becomes in its XML, and what is dropped.
<!-- /children -->

**Code:** `src/cdrf/convert/_common.py`, what converters share

**Exact rules:** [[Specification/09 Converters|Specification: Converters]]
