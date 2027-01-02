---
title: Cylinders become capsules in VSim
tags: [leaf]
---
## Summary
VSim has no true cylinder: a `<cylinder>` collides and weighs like a capsule. CDRF keeps real cylinders, and the
[[VSim converter]] builds them as capsules of the same radius and length, reported as an emulation.

## Details
- **Why keep cylinders.** CDRF describes the robot, not one simulator. MJCF and URDF build true cylinders.
- **Cost.** In VSim, a cylinder part is a little heavier and rounder at the ends than the space says. The
  [[Sidecar]] says so for every one.
- The tests that compare MJCF and URDF with VSim swap cylinders for capsules first.

**In format 5.0** this stands for when the VSim converter is brought to the new form. It is not on this branch.

## Relates To
- [[Decisions/index|Decisions]]: parent
- [[Concepts/Space/Node types/Body/Shapes|Shapes]]: geometries
- [[VSim converter]]: where it happens
