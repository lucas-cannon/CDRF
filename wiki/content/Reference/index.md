---
title: Reference
tags: [node]
spec_title: CDRF 5.0 — Co-Design Robot Format
---
<!-- wiki -->
## Summary
The normative spec, one page per chapter. `SPEC.md` is generated from these pages (`python3 wiki/build_spec.py`),
so edit them, not it.

Every table lists each field once: its **Value** (type, domain, unit), its **Default** (what leaving it out means; —
when there is none) and its **Meaning**. **req** marks a required field; a nested field marked **req** is required
only when its parent is given. Nested fields are written dotted, e.g. `graph.ends`, with `*` for any name. The rules a table can't hold
follow it as numbered lists. In the pages still on format 4.0, **E** marks a field that takes an [[Expressions|expression]].

## Preamble
<!-- /wiki -->
CDRF describes co-designed robots: a **space** of parts and the ways they may join, and **robots** drawn from a space. It is
simulator-neutral; converters turn a robot into a simulator's own file.

The format is a small core and a set of **schemas** (§14). The core says how a file is laid out, how values are written and
how a space is identified. Everything that can be said of a part or a join comes from a schema. The key words **must**,
**must not** and **may** are normative.

**Format 5.0 is being built.** What is not built yet is still described as it was in format 4.0, and is not read by this
version of `cdrf`:

| Sections | Describe |
|---|---|
| §1–5, §9.2, §10, §11.1–11.6, §12, §14, §16–35 | format 5.0 |
| §6 node types, §7 materials and joints, §8 couplings and tendons, §9.1 collision, §11.7–11.9 (URDF, VSim, and couplings in MJCF), §13 defaults, §15 importers | format 4.0, until a schema or converter replaces them. Of these, §18 already replaces the poses of ports (§6.1), the root, the place of an anchor (§6.5) and an edge type's `mate` (§7); §19–25 replace rigid bodies (§6.3), materials (§7.1, all but `elastic`) and collision (§9.1); and §26–32 replace sensors (§6.2), drives (§6.4), the joints of an anchor (§6.5) and those of an edge type (§7.2) |

Examples: `examples/walker.cdrf` (a planar walker, in 5.0). `examples/gripper.cdrf` is in 4.0, and so is `old/walker.cdrf`, the same walker.
<!-- wiki -->

## Contains
- [[Reference/01 Terms and files|§1–2 Terms and files]]: terms, top-level keys, robots, units, identifiers
- [[Reference/02 Values|§3 Values]]: expressions, scope, features, patterns; fixed, free and settable fields
- [[Reference/03 Space and parameters|§4–5 Space and parameters]]: the space object, types, the files table, parameters
- [[Reference/04 Node types|§6 Node types]]: ports, sites, bodies, drives, anchors
- [[Reference/05 Materials and edge types|§7 Materials and edge types]]: materials, edge types, joints
- [[Reference/06 Hyperedge types|§8 Hyperedge types]]: couplings, tendons, slider-cranks
- [[Reference/07 Collision and constraints|§9 Collision and constraints]]
- [[Reference/08 Graph|§10 Graph]]: the `graph` schema: ports, ends, roles and members
- [[Reference/09 Converters|§11 Converters]]: which schemas it reads, names and bodies, the sidecar, each target
- [[Reference/10 Hash and defaults|§12–13 Hash and defaults]]
- [[Reference/11 Schemas|§14 Schemas]]: definitions, fields, types, changes, rules, and named sets
- [[Reference/12 Importers|§15 Importers]]: MJCF and URDF robots in
- [[Reference/13 What Starlark reads|§16 What Starlark reads]]: the element a rule or function gets
- [[Reference/14 Components|§17 Components]]: named groups of parts
- [[Reference/15 Frames|§18 Frames]]: the `frames` schema: poses, anchors, roots and the layout at rest
- [[Reference/16 Shapes|§19 Shapes]]: the `shapes` schema: a part's geometry, by name
- [[Reference/17 Visual|§20 Visual]]: the `visual` schema: what is drawn
- [[Reference/18 Collision|§21 Collision]]: the `collision` schema: what can touch what
- [[Reference/19 Mass|§22 Mass]]: the `mass` schema: mass as stated
- [[Reference/20 Materials|§23 Materials]]: the `materials` schema: what shapes are made of
- [[Reference/21 Contact|§24 Contact]]: the `contact` schema: friction, bounce and softness
- [[Reference/22 Rigid body|§25 Rigid body]]: the `rigid_body` schema: a body's mass from its shapes
- [[Reference/23 Joints|§26 Joints]]: the `joints` schema: types, axes, series, zero offsets
- [[Reference/24 Joint limits|§27 Joint limits]]: stops, a robot's own range, effort and velocity
- [[Reference/25 Joint dynamics|§28 Joint dynamics]]: damping, friction, armature
- [[Reference/26 Springs|§29 Springs]]: springs at joints
- [[Reference/27 Drives|§30 Drives]]: motors, each pointing at its joint
- [[Reference/28 Sensors|§31 Sensors]]: what a part senses, and where
- [[Reference/29 Limit sweep|§32 Limit sweep]]: how a robot's range was found
- [[Reference/30 Symmetries|§33 Symmetries]]: the `symmetries` schema: the turns that leave a part the same
- [[Reference/31 Rigid merging|§34 Rigid merging]]: which parts a simulator may make one body
- [[Reference/32 Solver|§35 Solver]]: time step, integrator, and the mass of bodies a converter adds
- [[Schemas/index|Schema map]]: a picture of how the schemas fit together, drawn from their definitions

## Relates To
- [[index|CDRF Wiki]]: parent
- [[Concepts/index|Concepts]]: what each thing is, in plain words
<!-- /wiki -->
