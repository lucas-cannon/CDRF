---
title: Converters
tags: [node]
---
## Summary
A converter is a program that writes one robot as one simulator's file, reading it through its schemas. It writes what
its simulator can hold, and reports in a [[Sidecar]] what it had to default, emulate or drop. There is one on this
branch, for MJCF (MuJoCo). Those for VSim and URDF are still of format 4.0.

```python
from cdrf.convert import mjcf
made = mjcf.convert(cdrf.read("examples/walker.cdrf"))
mjcf.save(made, "out/walker.xml")   # out/walker.xml + out/walker.xml.json (the sidecar)
```

## Details
- **Schemas.** A converter names the schemas it requires, and refuses a file that lacks one. An optional schema it
  does not know is reported; a required one is refused. Three are passed over in silence, since they hold nothing a
  simulator could use: `components`, `limit_sweep` and `symmetries`.
- **Values.** It reads each value as it is in the end: see [[Resolve]]. It never meets an expression.
- **Trees.** Each separate piece of a robot is a tree of bodies of its own under the world, starting at its [[Root]].
  An edge may be entered from either end.
- **Merging.** Parts that can't move against each other become one body, unless a sensor needs the further one apart or
  [[Reference/31 Rigid merging|`rigid_merging`]] says no.
- **Stages.** Joints in series get a small **stage** body between them, with the mass that
  [[Reference/32 Solver|`solver.stage`]] states, else a reported default.
- **Names.** Every output name comes from the robot's ids by fixed rules: see [[Output names]].
- **Strict.** With `strict=True` (or `--strict` on the command line) anything that would be emulated or dropped is
  refused instead.

### Known gaps
Where what is on this branch falls short of the spec, or of what a schema can say:

- **Only MJCF.** The [[VSim converter]], the [[URDF converter]] and the [[Importers]] are off this branch. When they
  come back is not settled. Their pages, and [[Reference/09 Converters|§11.7 to §11.9]] and
  [[Reference/12 Importers|§15]], describe the code before it was taken off.
- **Loops.** The [[MJCF converter]] refuses a robot with a loop. MuJoCo could close one with an equality constraint,
  which isn't built.
- **Anchors.** It holds only roots to the world, and refuses an anchor on any other node.
- **Start.** It starts every joint at 0, and reports a start that is not 0.
- **Hyperedges.** It drops them all. Couplings, tendons and soft parts have no schema yet, so `examples/gripper.cdrf`
  is still in format 4.0 and can't be read.
- **Dropped for now,** and reported: velocity limits, `time_constant`, `ki`, restitution, textures, sensor noise,
  cameras and rangefinders.
- **Meshes** collide as their convex hull, whatever `convex` asks.
- **The sidecar's `applied`** is always empty: no converter has a runtime helper.
- **MuJoCo below 4.1.** The tests run on MuJoCo 3.2 up to, not including, 4.1. From 4.1 on, the damping of a slack
  cord no longer acts, which format 4.0's tendons rely on. Nothing here has been checked on 4.1.

### The converters of format 4.0
What the VSim and URDF converters shared, and differ in from the above:

- **Input.** A document with one graph, or a graph resolved to numbers beforehand.
- **Tree.** One tree, from a base: the root, else the first anchored node, else the first node. Link frames are
  parallel to the base node's.
- **Merging.** A node joined by a rigid edge merges into its parent's link, unless it has a body and a sensor.
- **Refused:** loops, separate pieces, an anchored node other than the base, an edge with
  joints entered from its child, and spherical or universal joints.
- **Stages** are sized by `<sim>.stage_mass` and `<sim>.stage_inertia` (`<sim>` is `vsim` or `urdf`), else a reported
  default.
- **Couplings** are written by both; [[Tendons]] and [[Slider cranks]] are reported.
- **Reported:** compliance, a non-zero `initial`, adhesion and site-transmission drives, collisions the output can't
  make, and contact numbers left unstated.

## Rules
In order of preference, a converter writes a thing natively; or to the sidecar, if a runtime helper applies it; or
emulates it and reports that; or drops it and reports that.

## Reference
- [[Reference/09 Converters|§11 Converters]]

## Contains
- [[MJCF converter]]: MuJoCo XML
- [[Output names]]: how ids become names
- [[Sidecar]]: what the target couldn't hold
- [[VSim converter]]: format 4.0's `.vsim`
- [[URDF converter]]: format 4.0's URDF, with ROS, Gazebo and MuJoCo extras

## Relates To
- [[Pipeline/index|Pipeline]]: parent
- [[One-way conversion]]: why runs never read back
