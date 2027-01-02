---
title: Space
tags: [node]
---
> **Lives in:** the space. It *is* the space.

## Summary
A space is a catalogue of robot parts plus the rules for putting them together. It doesn't describe any one robot;
it describes every robot you're allowed to build. A design search works inside a space, and each robot it tries is
drawn from it.

The walker's space has four kinds of part (a torso, knees, two kinds of foot), one material, three ways of joining
parts, and three rules:

```json
"space": {"name": "examples/walker",
          "schemas": {"rigid_body_sim": {"version": "1.0"}},
          "parameters": {"scale": {…}, "knee_radius": {…}},
          "material_types": {"plastic": {…}},
          "node_types": {"Torso": {…}, "Knee": {…}, "Foot/Flat": {…}, "Foot/Ball": {…}},
          "edge_types": {"torso_knee": {…}, "knee_knee": {…}, "knee_foot": {…}},
          "constraints": [{"on": {"node": ["Knee"]}, "expr": "length >= 2 * knee_radius"}, …]}
```

## Details
- **Name.** Every space has a label. Names do not prescribe how an application uses the space.
- **Identity.** A space is known by its name *and* its [[Space hash]], so two different spaces can't be mistaken for
  each other even if they share a name. A robot always names its space by both.
- **Schemas.** `schemas` names the schemas the space's data uses, each at a version. The walker names one set,
  `rigid_body_sim`, which stands for the 17 that a simulator of rigid bodies reads. The schemas decide which sections
  a space has: `graph` brings `node_types`, `edge_types` and `hyperedge_types`, and `materials` brings
  `material_types`.
- **Types.** Each entry of a section is a type: its [[Features]], and under each schema's name what that schema says
  of it.
- **The whole space.** A schema may say something of the space itself, such as which pairs of parts never collide.
- **Files.** The meshes a space uses, and the schemas of its own, are listed with their hashes: see [[Assets]].
- **Sharing.** A space can be shared alone (a catalogue), with its robots in one file, or the robots can be in a file
  of their own that points to the space by name, hash and path.

Format 4.0 let one space use another's types, or build on another space. Format 5.0 has neither yet: see [[Imports]].

## Rules
- A space is checked on its own, before any robot, with every feature at its default. What depends on a robot is
  checked in each robot.
- Every pattern must match something, and everything a type points at (a material, a shape, a joint, a file) must exist.
- Unknown keys are refused everywhere, and so is data under the name of a schema that is not listed.

## In simulators
Simulators have no notion of a space: a converter writes one robot. The [[Sidecar]] names the space it came from.

## Reference
- [[Reference/03 Space and parameters|§4–5 Space and parameters]]
- [[Reference/11 Schemas#14.6 Which schemas a file is read with|§14.6 Which schemas a file is read with]] ·
  [[Reference/11 Schemas#14.8 Named sets|§14.8 Named sets]]

## Contains
- [[Concepts/Space/Node types/index|Node types]]: the kinds of part
- [[Concepts/Space/Edge types/index|Edge types]]: the permitted joins
- [[Concepts/Space/Hyperedge types/index|Hyperedge types]]: relations over several parts or joins
- [[Parameters]]: knobs of the whole space
- [[Concepts/Space/Materials|Materials]]: density, friction, contact
- [[Concepts/Space/Collision|Collision]]: what can touch what
- [[Constraints]]: rules every robot keeps
- [[Assets]]: the files a space uses, hashed
- [[Settings]]: format 4.0's simulator settings
- [[Imports]]: format 4.0's use of another space's types

## Relates To
- [[Concepts/index|Concepts]]: parent
- [[Concepts/Graph/index|Graph]]: the parts and joins of a robot drawn from a space
- [[Space hash]]: how a space is identified
