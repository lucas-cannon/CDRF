---
title: Converters
tags: [node]
---
## Summary
A converter is the program that writes one robot as one simulator's file. It reads the robot through its schemas, writes what its
simulator can hold, and reports in a [[Sidecar]] what it had to default, emulate or drop. In format 5.0 there is one, for
MJCF (MuJoCo). Those for VSim and URDF are still of format 4.0.

```python
from cdrf.convert import mjcf
made = mjcf.convert(cdrf.read("examples/walker.cdrf"))
mjcf.save(made, "out/walker.xml")   # out/walker.xml + out/walker.xml.json (the sidecar)
```

## Details
In format 5.0:

- **Schemas.** A converter names the schemas it requires and refuses a file that lacks one. An optional schema it does not know is reported; a
  required one is refused.
- **Roots.** Each separate piece of a robot is a tree of its own under the world, so a robot may have several [[Root|roots]].
- **Merging, stages, names, strict** work as below. [[Reference/31 Rigid merging|§34]] says which parts may merge, and
  [[Reference/32 Solver|§35]] what a stage weighs.

In format 4.0, which the VSim and URDF converters still have:

- **Input.** A document with a graph, or an already [[Resolve|resolved]] graph. Converters never see expressions.
- **Tree.** All three lay the graph out as a tree from its base ([[Layout]]) and write links whose frames are parallel
  to the base node's.
- **Merging.** A node joined by a rigid edge merges into its parent's link, unless it has a body and a sensor. VSim
  reads contact per link, and all three share VSim's links.
- **Refused by all three today:** cycles, disconnected graphs, an anchored node other than the base, an edge with
  joints entered from its child, and spherical or universal joints.
- **Stages.** Joints in series get a stage link between them, sized by `<sim>:stage_mass` and
  `<sim>:stage_inertia` (`<sim>` is `vsim`, `mujoco` or `urdf`), else a reported default.
- **Names.** Every output name comes from the graph's ids by fixed rules: see [[Output names]].
- **Strict.** With `strict=True` (or `--strict` on the command line) anything that would be emulated or dropped is
  refused instead.
- **Couplings** are written by all three. A non-zero `offset` is reported as a default, with a start pose that
  matches when there is one: see [[Couplings]].
- **Tendons and slider-cranks** are written by MJCF, and reported by VSim and URDF: see [[Tendons]] and
  [[Slider cranks]].
- **Reported by all three:** compliance, a non-zero `initial`, adhesion and site-transmission drives,
  and collisions the output can't make (see [[Collision]]). Contact numbers left unstated on a shape are reported as
  defaults.
- **Simulator features.** `vsim:…`, `mujoco:…` and `urdf:…` features are for one converter only. The ones read today
  are `<sim>:stage_mass`, `<sim>:stage_inertia` and `mujoco.touch_radius`; any other is ignored.

### Known gaps
- The [[MJCF converter]] refuses a robot with a loop, and starts every joint at 0. It writes no couplings, tendons or slider-cranks, which have
  no schema yet.
- The [[VSim converter]], the [[URDF converter]] and the [[Importers]] are off this branch until the restructured form has
  settled. Their pages describe the code before it was taken off.

## Rules
In order of preference, a converter writes a thing natively; or to the sidecar, if a runtime helper applies it; or
emulates it and reports that; or drops it and reports that.

## Reference
- [[Reference/09 Converters|§11 Converters]]

## Contains
- [[VSim converter]]: `.vsim`
- [[MJCF converter]]: MuJoCo XML
- [[URDF converter]]: URDF with ROS, Gazebo and MuJoCo extras
- [[Output names]]: how ids become names
- [[Sidecar]]: what the target couldn't hold

## Relates To
- [[Pipeline/index|Pipeline]]: parent
- [[One-way conversion]]: why runs never read back
