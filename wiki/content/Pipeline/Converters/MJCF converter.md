---
title: MJCF converter
tags: [leaf]
---
## Summary
Writes a robot as MuJoCo XML: the robot alone, ready to include in your own scene with a floor and lights. It keeps
the masses, centres of mass, inertias, joints and motors, and its [[Sidecar]] says what MuJoCo could not hold.

```python
from cdrf.convert import mjcf
mjcf.save(mjcf.convert(cdrf.read("examples/walker.cdrf")), "out/walker.xml")   # + meshes beside it + walker.xml.json
```

## Details
- **Schemas.** It requires `graph`, `frames`, `rigid_body` and `joints`. Naming the set `rigid_body_sim` covers them
  and all else it reads.
- **Bodies.** Each [[Root|root]] is a body under the world, free (`<freejoint/>`) or held at its anchor. Parts that
  can't move against each other are one body, unless [[Specification/31 Rigid merging|rigid merging]] or a sensor keeps
  them apart. Joints in series get stage bodies between them.
- **Keeping the source's bodies.** `convert(..., keep_bodies=True)` writes every part with a body as its own MuJoCo
  body, with all its joints in it and no stages.
- **Finding parts again.** The result maps names back: `made.joints["e0/0"]` is `("edges", "e0", "hinge")`. So do
  `body_of`, `drives`, `geoms` and `sensors`.
- **Mass** is always written out (`inertiafromgeom="false"`), so MuJoCo never works out its own.
- **Contact.** Friction, `margin` and softness are written when stated. MuJoCo's softness is not in N/m, so it is
  reported as emulated. Torsional and rolling friction act only because `condim` is set with them.
- **Collision groups** become `contype`/`conaffinity` bits, at most 29. Pairs kept apart become `<exclude>`, except
  where MuJoCo already skips them.
- **Drives.** `torque` drives are `<motor>`s with `gear`; `position` and `velocity` drives are `<position>` and
  `<velocity>` with their gains.
- **Solver.** `<option>` holds what [[Specification/32 Solver|solver]] states and nothing else. Gravity is the scene's.
- **Sensors.** `touch`, `force`, `torque`, `imu`, `magnetometer`, `velocimeter` and `frame` are written. MuJoCo's
  `force` and `torque` are what the rest of the robot does to the part, so a part held up reads its weight upwards.
- **Meshes** are copied beside the file. A text STL is rewritten as binary under a new name, the only STL MuJoCo reads.
- **MuJoCo's version.** Tested below 4.1: see [[Pipeline/Converters/index|Converters]], Known gaps.
- **Dropped and reported:** velocity limits, a start other than 0, `time_constant`, `ki`, restitution, textures, other
  sensors, sensor noise and hyperedges.
- **Refused:** a loop, an anchor on a part that is not a root, a part called `world`, and meshes MuJoCo can't read.

The walker comes out as the same file, to the last byte, as format 4.0's converter wrote
(`tests/fixtures/reference/walker.xml`).

## Reference
- [[Specification/09 Converters#11.6 MJCF|§11.6 MJCF]]

## Relates To
- [[Pipeline/Converters/index|Converters]]: parent
- [[Output names]] · [[Sidecar]]: what it writes beside the XML
- [[Specification/31 Rigid merging|§34 Rigid merging]] · [[Specification/32 Solver|§35 Solver]]: the two schemas made for it
- [[Concepts/Space/Node types/Drives|Drives]]: the forces a drive gives in MuJoCo, and when strong damping is unstable
