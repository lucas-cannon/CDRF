---
title: Not yet ported from format 4.0
summary: What format 4.0 could say or do that format 5.0 has no schema, converter or importer for, and where the old code and text are.
order: 9
---
Format 5.0 has none of this, and a 4.0 file is refused. The last wiki text is in commit `0274aaa`, under `wiki/content/` at the path given, unless a row names another commit (`git show "0274aaa:wiki/content/<path>"`).

| Thing | What it was | Old code | Last wiki text |
|---|---|---|---|
| Couplings | one joint follows another at a fixed ratio, like gears | `old/cdrf4/resolve.py`, `old/cdrf4/convert/mjcf.py` | `Concepts/Space/Hyperedge types/Couplings.md` |
| Tendons | a cord over several parts, or a weighted sum of joints, that pulls and can be driven | `old/cdrf4/resolve.py`, `old/cdrf4/convert/mjcf.py` | `Concepts/Space/Hyperedge types/Tendons.md` |
| Slider-cranks | a drive pushes a pin along a rail, and a rod passes the push on | `old/cdrf4/resolve.py`, `old/cdrf4/convert/mjcf.py` | `Concepts/Space/Hyperedge types/Slider cranks.md` |
| Compliance | a spring and damper on the directions a join holds | `old/cdrf4/resolve.py` | `Concepts/Space/Edge types/Compliance.md` |
| Conditional joins (`where`) | an edge type that applies only for some settings of its parts; a constraint on the edge type now does this | `old/cdrf4/validate.py` | `Concepts/Space/Edge types/Where.md` |
| Sites | a named spot on a part, for sensors, tendon routes and thrust; a sensor now has a pose of its own | `old/cdrf4/resolve.py` | `Concepts/Space/Node types/Sites.md` |
| Deformable bodies | soft volumes, shells and cables, with an elastic material | `old/cdrf4/resolve.py` | `Concepts/Space/Node types/Body/Deformable bodies.md` |
| Other drives | pneumatic, muscle and adhesion drives, and thrust at a site | `old/cdrf4/resolve.py` | `Reference/04 Node types.md` |
| Inertia that follows a scale | a stated mass and inertia scaled along with the part's meshes | `old/cdrf4/resolve.py` | `Reference/04 Node types.md` |
| Imports between spaces | one space uses the types of another, pinned by hash | `old/cdrf4/space.py` | `Concepts/Space/Imports.md` |
| Derived spaces (`extends`, `overrides`) | a space written as the changes it makes to another | `old/cdrf4/derive.py` | `Reference/03 Space and parameters.md` in commit `674cbe9` |
| Groups and tags | names for several types at once, for patterns to use; a list of patterns now does this | `old/cdrf4/space.py` | `Concepts/Patterns.md`, under "In format 4.0" |
| Simulator settings | numbers for MuJoCo or VSim alone, and a default material; `solver`, `rigid_merging` and `contact` now hold the shared ones | `old/cdrf4/resolve.py`, `old/cdrf4/convert/mjcf.py` | `Concepts/Space/Settings.md` |
| URDF converter | a robot as URDF, with extras for ROS and Gazebo | not in `old/`: `src/cdrf/convert/urdf.py` in commit `674cbe9` | `Pipeline/Converters/URDF converter.md` |
| VSim converter | a robot as a `.vsim` file | not in `old/`: `src/cdrf/convert/vsim.py` in commit `674cbe9` | `Pipeline/Converters/VSim converter.md` |
| Cylinders as capsules in VSim | VSim has no true cylinder, so its converter built a capsule and reported it | not in `old/`: `src/cdrf/convert/vsim.py` in commit `674cbe9` | `Decisions/Cylinders become capsules in VSim.md` |
| MJCF and URDF importers | an existing robot file read once into a starting `.cdrf` | not in `old/`: `src/cdrf/importers/` in commit `674cbe9` | `Pipeline/Importers.md` |
