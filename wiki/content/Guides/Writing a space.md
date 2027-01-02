---
title: Writing a space
tags: [leaf]
summary: "A walk through writing a small space by hand, ending with a robot you can convert."
---
## Summary
A walk through writing a small space by hand, ending with a robot you can convert. We'll build a two-part arm: a
fixed base and a link that swings on it.

## Details
**1. Name it, and name its schemas.** `rigid_body_sim` is a set that holds all a simulator of rigid bodies reads. See
[[Concepts/Space/index|Space]].

```json
{"cdrf": "5.0",
 "space": {"name": "me/arm",
           "schemas": {"rigid_body_sim": {"version": "1.0"}},
           "material_types": {}, "node_types": {}, "edge_types": {}}}
```

Every block below goes inside `space`, in place of the empty one of that name.

**2. Add a material** so shapes have mass and grip. See [[Concepts/Space/Materials|Materials]].

```json
"material_types": {
  "pla": {"materials": {"density": 1250}, "contact": {"surface": {"friction": {"static": 0.6, "dynamic": 0.5}}}}}
```

**3. Add the parts.** Each schema says one thing of a part, under its own name: which [[Ports|ports]] it has, where
they are, its [[Concepts/Space/Node types/Body/Shapes|shapes]], which of them collide, and what they are made of. `"rigid_body": {}` asks for a mass
worked out from the shapes. The link's length is a [[Features|feature]], so each link can have its own.

```json
"node_types": {
  "Base": {
    "graph": {"ports": {"top": {"type": "mount"}}},
    "frames": {"ports": {"top": {"xyz": [0, 0, 0.02]}}},
    "shapes": {"geometry": {"block": {"box": {"size": [0.06, 0.06, 0.04]}}}},
    "collision": {"shapes": {"block": {}}},
    "materials": {"shapes": {"block": {"material": "pla"}}},
    "rigid_body": {}},
  "Link": {
    "features": {"length": {"type": "real", "min": 0.05, "max": 0.2, "default": 0.1, "unit": "m"}},
    "graph": {"ports": {"in": {"type": "link_in"}}},
    "frames": {"ports": {"in": {}}},
    "shapes": {"geometry": {"rod": {"pose": {"xyz": [0, 0, "${length/2}"]}, "capsule": {"radius": 0.01, "length": "${length}"}}}},
    "collision": {"shapes": {"rod": {}}},
    "materials": {"shapes": {"rod": {"material": "pla"}}},
    "rigid_body": {}}}
```

**4. Allow the join.** One [[Concepts/Space/Edge types/index|edge type]], between a port of type `mount` and one of
type `link_in`, with a hinge, its limits and a motor. See [[Concepts/Space/Edge types/Joints|Joints]] and [[Concepts/Space/Node types/Drives|Drives]].

```json
"edge_types": {
  "base_link": {
    "graph": {"ends": {"base": {"port_type": ["mount"]}, "link": {"port_type": ["link_in"]}}},
    "joints": {"joints": {"hinge": {"type": "revolute", "axis": [0, 1, 0]}}, "moves": "link"},
    "joint_limits": {"stops": {"hinge": [-1.5, 1.5]}, "effort": {"hinge": 2}},
    "drives": {"drives": {"motor": {"joint": "hinge", "end": "link", "control": "torque"}}}}}
```

**5. Check the space.** Save it as `arm.cdrf` and run `cdrf check arm.cdrf`. Fix what it reports; a valid file prints
nothing.

**6. Add a robot.** Take the space's hash from `cdrf hash arm.cdrf`. `robots` sits beside `space`, not inside it, and
holds each robot by name. One node of each separate piece is its [[Root|root]], and an [[Anchors|anchor]] holds the
base to the world:

```json
"robots": {
  "arm": {
    "space": {"name": "me/arm", "hash": "sha256:…"},
    "nodes": {"base": {"type": "Base", "frames": {"root": true, "anchor": {}}},
              "arm": {"type": "Link", "features": {"length": 0.15}}},
    "edges": {"e0": {"type": "base_link", "graph": {"ends": {"base": {"node": "base", "port": "top"},
                                                             "link": {"node": "arm", "port": "in"}}}}}}}
```

**7. Convert.** `cdrf convert arm.cdrf --to mjcf` writes `arm.xml`. Read its sidecar, `arm.xml.json`, for what was
defaulted, emulated or dropped. Here it says that MuJoCo has one sliding friction, so `static` is dropped, and that
its own numbers stand in for the contact values not stated.

### From here
- A rule that a range can't say is a [[Constraints|constraint]].
- A space that holds nothing but where parts are and how they move can name the smaller set `kinematics`, and needs no
  materials, shapes or masses.
- Data of your own goes in a schema of your own, listed in the space's `files`: see
  [[Specification/11 Schemas|§14 Schemas]].
- `examples/walker.cdrf` is a larger space of the same sort.

## Rules
- Everything with a place on a part is in its node frame; check port positions against where the shapes are.
- Write the hash last: any change to the space changes it.

## Relates To
- [[Guides/index|Guides]]: parent
- [[Concepts/Space/index|Space]]: every part used here
- [[Command line]]: check, hash, convert
