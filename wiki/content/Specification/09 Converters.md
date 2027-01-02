---
title: "§11 Converters"
tags: [leaf]
---
<!-- wiki -->
## Summary
What every converter must do: which schemas it reads, names and bodies in the output, mass, what to do with what the target can't
hold, and the rules for MJCF. Those for VSim and URDF are still of format 4.0. Plain-words version: [[Pipeline/Converters/index|Converters]].
<!-- /wiki -->
## 11. Converters

A converter writes one robot as one simulator's file (`mjcf`, and later `vsim` and `urdf` again), with a **sidecar** that says what the
file could not hold. It reads the robot through its schemas: it sees every value as it is after defaults, expressions and changes.

### 11.1 Which schemas it reads

A converter names the schemas it **requires** and those it reads besides.

| The file | The converter |
|---|---|
| does not name a schema it requires, or that schema was not read | refuses, naming the schema |
| names an optional schema it does not know | reports the schema as dropped |
| names an optional schema it knows, and it was not read | reports the schema as dropped |
| requires a schema it does not know | refuses, unless that schema changes values (§14.4): those changes are in what the converter reads, and it reports the rest as a default |
| names `components` (§17), `limit_sweep` (§32) or `symmetries` (§33) | says nothing: they hold nothing a simulator could use |

Requiring a schema is how an author says that a reader without it would be wrong. So an author marks as optional what a simulator can do without.

### 11.2 Names and bodies
<!-- wiki -->
What this is → [[Output names]] and [[Layout]]
<!-- /wiki -->

| In the robot | Name in the output |
|---|---|
| node `n` | body `n` |
| joint number `k` of edge `e`, in order (§26), from 0 | `e/k` |
| joint number `k` of node `n` to the world | `n.anchor/k` |
| the drive of a joint | the joint's name |
| sensor `s` of node `n`, and the place it is at | `n.s` |
| number `i` of the shapes of node `n` that collide, or that are drawn | `n.collision<i>`, `n.visual<i>` |
| the body between joint `j` and the next in series (a **stage**) | `j.stage` |

The converter's result maps each name back to the part it came from, such as `e0/0` to joint `hinge` of edge `e0`. The order of actions and
observations is not part of CDRF.

1. Every root (§18.3) is a body of its own under the world, and its piece is the tree of bodies below it. A root with an anchor is held at the anchor's pose, by its
   joints to the world when it has any. One without an anchor is free to move. Free roots all start at the world's origin; when there are several that
   is reported as a default.
2. The bodies follow the layout of §18.3. An edge may be entered from either end: the same joints move the same parts the same way.
3. An edge left over closes a loop. A converter closes it if it can, else refuses, naming the edge.
4. **Merging.** Two parts that nothing lets move against each other are one body, named after the one nearer the root, unless:
   - `rigid_merging` (§34) says that the further one may not merge;
   - the further one has sensors, and has mass or shapes that collide: a contact is felt by a body;
   - the further one has a `force` or `torque` sensor, which reads what passes between two bodies.
5. A zero offset (§26) is in the geometry. A joint's reading, limits, spring rest and target need no change for it.

### 11.3 Mass

1. The mass of a body is that of its parts together (`rigid_body.inertial`, §25.2).
2. A stage, and a body whose parts have no mass, gets `solver.stage` (§35), else 1e-5 kg and 1e-10 kg·m², reported as a default.
3. A part with no `rigid_body` data adds no mass. That is reported when it has shapes (as a default) or a stated mass (as dropped).

### 11.4 What the target cannot hold
<!-- wiki -->
What this is → [[Sidecar]]
<!-- /wiki -->

In order of preference, a converter:

1. writes it natively;
2. writes it to the sidecar, if the converter has a runtime helper that applies it through the simulator's API (none has one today);
3. emulates it, and reports that;
4. drops it, and reports that.

In strict mode (`strict=True`, `--strict`) it refuses instead of 3 or 4. Also reported:

- a start that is not 0 (§26), as dropped: the file starts every joint at 0;
- a collision that §21 asks for and the output can't make, because the two parts share a body or their bodies never collide, as dropped. Parts
  that can't move against each other count only across an edge with `collide: true`;
- on each shape that collides, every contact number left unstated (§24), as a default. One of `static` and `dynamic` stands in for the other.

### 11.5 The sidecar

`<output>.json`:

| Field | Meaning |
|---|---|
| `cdrf` | the format version |
| `target` | the converter's target |
| `robot` | the robot's name in the file |
| `space` | its `name` and `hash`, or `partial_hash` when a schema is not known here (§12) |
| `applied` | what the runtime helper sets up; empty today |
| `features` | the value of every feature (§3.3): section → id → feature → value; elements with none are left out |
| `report` | a list of `{element, what, action}`, with `action` `emulated`, `dropped` or `default`. An `element` is a path in the robot, such as `edges/e0/joints/hinge` |

### 11.6 MJCF
<!-- wiki -->
What this is → [[MJCF converter]]
<!-- /wiki -->

Requires `graph`, `frames`, `rigid_body` and `joints`, and so what `rigid_body` builds on. Reads besides: `contact`, `joint_limits`, `joint_dynamics`, `springs`,
`drives`, `sensors`, `rigid_merging` and `solver`.

1. The file holds the robot alone: no floor, light or gravity. Body frames are parallel to their root's.
2. It refuses a loop, an anchor on a node that is not a root, a node called `world`, and more than 490 bodies in a row.
3. Joints in series get stages. The two bodies they join are kept from colliding, unless the edge says `collide: true`.
4. Every body's mass is written out. MuJoCo takes no inertia of 0, which gets 1e-10 kg·m² (a reported default), and none that is about one axis
   more than about the other two together, which is lowered to fit: §22 allows that only by a rounding.
5. Shapes keep their kind. MuJoCo collides the hull of a mesh, which is reported when `convex` is not `hull`. Meshes are STL, OBJ or MSH files, written at
   their own paths beside the output; a text STL is written as a binary one under a new name. A mesh of fewer than 4 points, a flat one that
   collides, and an STL file of more than 200 000 faces are refused.
6. When any friction is stated, all three of MuJoCo's coefficients are written, its default for each unstated one. `dynamic` is its sliding friction, or
   `static` when there is no `dynamic`; a `static` that differs is dropped. A stated `torsional` or `rolling` above 0 sets `condim` to 4 or 6, without which MuJoCo
   leaves it out.
7. `stiffness` and `damping` of a contact are written as `solref`, which needs both: one alone is dropped. MuJoCo scales them by the mass the
   contact moves, so they are not in N/m and N·s/m there: reported as emulated. `margin` is written; restitution is dropped.
8. With collision groups, every shape that collides gets `contype` and `conaffinity`. Bit 0 is `world` (MuJoCo's default for a scene's shapes collides as
   `world`), `default` has bit 1 and lists every bit, and each group has a bit of its own and lists those of its groups. More than 29 groups are refused.
9. Pairs that must not collide (§21.3) are written as `<exclude>` for their two bodies, except where MuJoCo already skips them.
10. A limit is `range`, `effort` is `actuatorfrcrange`, a spring is `stiffness` and `springref`, and `joint_dynamics` are `damping`, `frictionloss` and
    `armature`. A velocity limit is dropped.
11. A `torque` drive is a `<motor>` with its `gear`, a `position` drive a `<position>` with `kp` and `kv` (its `kd`), and a `velocity` drive a `<velocity>` whose `kv` is
    `kp`. `action_range` is `ctrlrange`. Dropped: a drive that doesn't say its control, a `position` or `velocity` drive without `kp`; a gear other than 1 on
    those two; `ki`; `kd` on a `velocity` drive; `time_constant`.
12. MuJoCo ignores a range whose ends are equal. Its lower end is moved down by 1e-9 (times its size, if over 1).
13. Sensors `touch`, `force`, `torque`, `imu` (`n.s.acc` and `n.s.gyro`), `magnetometer`, `velocimeter` and `frame` (`n.s.pos` and `n.s.quat`) are written. Others, and noise, are
    dropped. A force or torque is what the rest of the robot does to the part, so a part held up reads its weight upwards. A touch sensor feels its whole body: reported as emulated when other parts that collide are in it.
14. `solver` (§35) is `<option>`, with only what is stated: `semi_implicit` is `Euler`, `implicit` is `implicit`, `rk4` is `RK4`.
15. Textures, and hyperedges, are dropped.
16. With `keep_bodies`, every part with mass or shapes that collide is its own body, and a body has all its joints in itself, with no stages. This keeps an
    imported robot's bodies as they were.

### 11.7 URDF
<!-- wiki -->
What this is → [[Not yet ported from format 4.0|URDF converter]]
<!-- /wiki -->

> **Format 4.0.** This section describes a converter that is not in this version of `cdrf`. It says "base" for a root, and its rules for names, trees and
> the sidecar are those of format 4.0.

1. The URDF converter writes the same links, with stage links between joints in series (`urdf.stage_mass`,
   `urdf.stage_inertia`).
2. A floating base is the root link (the loader's fixed/floating flag decides); an anchored one hangs on a `world`
   link.
3. URDF has no capsule: it is a cylinder and two spheres (emulated).
4. `effort` and `velocity` go on the joint's `<limit>`; on a limited joint, unstated ones are 3.4e38, reported as a
   default. A prismatic joint with no limit gets ±3.4e38.
5. Beyond plain URDF it writes ROS `<transmission>`s (a motor's gear as `mechanicalReduction`), `<gazebo>` tags
   (joint `springStiffness` and `springReference`, `selfCollide`, a contact sensor per `touch` site, and per link
   `mu1`/`mu2` (`static`, else `dynamic`) and `kp`/`kd` (whichever are stated), from its first shape that states
   friction or contact; if its shapes differ, that is reported as emulated) and a `<mujoco><compiler>` that keeps
   visuals, fixed links and mesh paths.
6. Joint stiffness is reported as emulated, since only Gazebo reads it. Armature, action ranges, `time_constant`,
   other controls, sensors other than `touch`, sensor noise, restitution, `margin`, `mujoco` and `vsim` settings,
   textures, ellipsoids, collision groups,
   exclusions between non-adjacent links, torsional and rolling friction, a `dynamic` that differs from `static`, a
   collision mesh's `convex` (the loader decides) and deformables are dropped and reported.
7. Loaders are taken to skip collisions between a joint's two links, as MuJoCo and VSim do.
8. A coupling is a `<mimic>` (`joint`, `multiplier`, `offset`) on its follower. The follower's drive is dropped and
   reported, since ros2_control takes no commands on a mimic joint; its `effort` and `velocity` stay on `<limit>`.

It references meshes by their path relative to the document's base. Saving copies them beside the file.

### 11.8 Couplings, tendons and slider-cranks in MJCF

> **Format 4.0.** No schema has these yet. This is how the converter of format 4.0 wrote them.

Every converter writes couplings. The file still starts every joint at 0, where a coupling with a non-zero `offset`
doesn't hold, so each of those is reported as a default: how far off it starts, and start positions for every joint
in its chain that match. They are the ones closest to the chain's first leader at 0 that keep every joint within its
limits; if there are none, the report says so. The task sets them.

1. A coupling is an `<equality>` `<joint>`: `joint1` the follower, `joint2` the leader,
   `polycoef="offset ratio 0 0 0"`. The follower's drive is written as on any joint. The coupling's stiffness is
   `settings.mujoco.coupling`; unset fields are `solref="0.004 1" solimp="0.999 0.999 0.001"`, stiffer than
   MuJoCo's default, reported as a default.
2. A tendon is a `<fixed>` or `<spatial>`: `damping`, `limit` as `range`, and, when `stiffness` isn't 0,
   `stiffness` with `springlength` `"0 rest_length"` (spatial, so it only pulls) or `"rest_length"` (fixed). MuJoCo
   applies the damping even while a cord is slack. A fixed tendon adds up the `coef`s of a joint listed more than
   once.
3. The sites a route names are written, whether or not they have a sensor. A wrap is a `<geom>` that doesn't collide
   and adds no mass. MuJoCo ignores a wrap cylinder's length, which is dropped and reported.
4. A tendon's drive is written as in §11.6 (11), acting on the tendon, except that its force limits are the actuator's
   `forcerange`: from `-effort` (-3.4e38 when unset) to 0 for a spatial tendon, so it only pulls, and ±`effort`, when
   set, for a fixed one. MuJoCo applies `forcerange` before `gear`, so a `torque` drive's limits are divided by its
   `gear`. A site-transmission drive is dropped and reported.
5. A slider-crank is only an actuator, with `cranksite`, `slidersite` and `cranklength`. Its two sites are always
   written. Its drive is written as in 4, with force limits of ±`effort` when set. Where the rod can't reach,
   MuJoCo puts the pin level with the crank.

### 11.9 VSim
<!-- wiki -->
What this is → [[Not yet ported from format 4.0|VSim converter]]
<!-- /wiki -->

> **Format 4.0.** This section describes a converter that is not in this version of `cdrf`. It says "base" for a root, and its rules for names, trees and
> the sidecar are those of format 4.0.

1. The VSim converter writes a tree of links whose frames are parallel to the base node's.
2. A node joins its tree parent's link across a rigid edge when rigid merging is allowed (§11.2), unless it has
   a body and a sensor site (a contact reading is per link); a separate child hangs on a fixed joint.
3. A link's mass is a density when all its collision shapes share one and no body in it has an `inertial`, else its
   resolved inertial.
4. Stages and bodiless links take `vsim.stage_mass` (kg) and `vsim.stage_inertia` (kg·m², isotropic) from the edge
   they hang on (for the base and its anchor's stages, the base node), else a reported default.
5. It writes `touch` sensors and `torque` drives. A joint's `effort` and `velocity` go on its `<limit>`, so only when
   it has a limit; unstated ones are 3.4e38, reported as a default. On a joint with no limit, stated ones are
   dropped and reported. VSim never collides a joint's two links.
6. Other sensors and controls, sensor noise, `time_constant`, `spring_ref`, friction, restitution, contact,
   `vsim` settings (all set through VSim's API), `mujoco` settings, colours, textures, ellipsoids, collision groups,
   exclusions between non-adjacent links and deformables are dropped and reported. A mesh collides as its convex hull (reported when `convex` asks for more),
   and is referenced by absolute path, not copied.
7. VSim has no true cylinder: it builds one as a capsule of the same radius and length (caps included in its mass
   and contacts), reported as an emulation.
8. A coupling is a `<mimic>` (`joint`, `multiplier`, `offset`) on its follower, whose drive is written as on any joint.
9. A link's `<miscellaneous contactOffset>` is the largest `margin` of its shapes, reported as emulated when they
   differ.
<!-- wiki -->

## Relates To
- [[Specification/index|Specification]]: parent
- [[Specification/11 Schemas|§14 Schemas]]: required, optional and unknown schemas
- [[Specification/31 Rigid merging|§34 Rigid merging]] · [[Specification/32 Solver|§35 Solver]]: two schemas made for it
- [[Pipeline/Converters/index|Converters]] · [[Output names]] · [[Layout]] · [[Sidecar]]: in plain words
- [[Not yet ported from format 4.0|VSim converter]] · [[MJCF converter]] · [[Not yet ported from format 4.0|URDF converter]]
<!-- /wiki -->
