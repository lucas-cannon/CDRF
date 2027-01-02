---
title: Specification
order: 99
tags: [node]
spec_title: CDRF 5.0 — Co-Design Robot Format
---
<!-- wiki -->
> This is the normative text kept from the earlier wiki; its future is undecided.

## Summary
The normative spec, one page per chapter. `SPEC.md` is generated from these pages (`python3 wiki/build_spec.py`),
so edit them, not it.

Every table lists each field once: its **Value** (type, domain, unit), its **Default** (what leaving it out means; —
when there is none) and its **Meaning**. **req** marks a required field; a nested field marked **req** is required
only when its parent is given. Nested fields are written dotted, e.g. `graph.ends`, with `*` for any name. The rules a table can't hold
follow it as numbered lists.

## Preamble
<!-- /wiki -->
CDRF describes co-designed robots: a **space** of parts and the ways they may join, and **robots** drawn from a space. It is
simulator-neutral; converters turn a robot into a simulator's own file.

The format is a small core and a set of **schemas** (§14). The core says how a file is laid out, how values are written and
how a space is identified. Everything that can be said of a part or a join comes from a schema. The key words **must**,
**must not** and **may** are normative.

Section numbers are kept when a section goes, so there is no section 6, 7, 8 or 15.

Example: `examples/walker.cdrf`, a planar walker.
<!-- wiki -->

## Contains
- [[Specification/01 Terms and files|§1–2 Terms and files]]: terms, top-level keys, robots, units, identifiers
- [[Specification/02 Values|§3 Values]]: expressions, scope, features, patterns; fixed, free and settable fields
- [[Specification/03 Space and parameters|§4–5 Space and parameters]]: the space object, types, the files table, parameters
- [[Specification/07 Collision and constraints|§9 Collision and constraints]]
- [[Specification/08 Graph|§10 Graph]]: the `graph` schema: ports, ends, roles and members
- [[Specification/09 Converters|§11 Converters]]: which schemas it reads, names and bodies, the sidecar, MJCF
- [[Specification/10 Hash and defaults|§12–13 Hash and defaults]]
- [[Specification/11 Schemas|§14 Schemas]]: definitions, fields, types, changes, rules, and named sets
- [[Specification/13 What Starlark reads|§16 What Starlark reads]]: the element a rule or function gets
- [[Specification/14 Components|§17 Components]]: named groups of parts
- [[Specification/15 Frames|§18 Frames]]: the `frames` schema: poses, anchors, roots and the layout at rest
- [[Specification/16 Shapes|§19 Shapes]]: the `shapes` schema: a part's geometry, by name
- [[Specification/17 Visual|§20 Visual]]: the `visual` schema: what is drawn
- [[Specification/18 Collision|§21 Collision]]: the `collision` schema: what can touch what
- [[Specification/19 Mass|§22 Mass]]: the `mass` schema: mass as stated
- [[Specification/20 Materials|§23 Materials]]: the `materials` schema: what shapes are made of
- [[Specification/21 Contact|§24 Contact]]: the `contact` schema: friction, bounce and softness
- [[Specification/22 Rigid body|§25 Rigid body]]: the `rigid_body` schema: a body's mass from its shapes
- [[Specification/23 Joints|§26 Joints]]: the `joints` schema: types, axes, series, zero offsets
- [[Specification/24 Joint limits|§27 Joint limits]]: stops, a robot's own range, effort and velocity
- [[Specification/25 Joint dynamics|§28 Joint dynamics]]: damping, friction, armature
- [[Specification/26 Springs|§29 Springs]]: springs at joints
- [[Specification/27 Drives|§30 Drives]]: motors, each pointing at its joint
- [[Specification/28 Sensors|§31 Sensors]]: what a part senses, and where
- [[Specification/29 Limit sweep|§32 Limit sweep]]: how a robot's range was found
- [[Specification/30 Symmetries|§33 Symmetries]]: the `symmetries` schema: the turns that leave a part the same
- [[Specification/31 Rigid merging|§34 Rigid merging]]: which parts a simulator may make one body
- [[Specification/32 Solver|§35 Solver]]: time step, integrator, and the mass of bodies a converter adds
- [[Schemas/index|Schema map]]: a picture of how the schemas fit together, drawn from their definitions

## Relates To
- [[index|CDRF Wiki]]: parent
- [[Core/index|Core]]: how a file is read and checked, in plain words
<!-- /wiki -->
