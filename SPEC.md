# CDRF 5.0 — Co-Design Robot Format

<!-- Generated from wiki/content/Reference by wiki/build_spec.py: edit those pages, not this file. -->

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

---

## 1. Terms

| Term | Meaning |
|---|---|
| **Space** | the catalogue robots are drawn from: types, parameters, constraints, and the files they use |
| **Robot** | one robot from a space, held by name in a file's `robots` |
| **Schema** | a definition of one sort of data: which fields it puts on which elements, and the rules they keep (§14) |
| **Field** | one named value a schema defines |
| **Set** | the schemas one reading of a file uses (§14.6) |
| **Builds on** | a schema builds on another when it uses that one's values, elements or functions |
| **Element** | what data attaches to: a type, an instance, a robot, or the space |
| **Section** | a map of elements of one kind, such as `node_types` or `nodes`; schemas declare them |
| **Type** / **instance** | a kind of element, in the space / one element of a type, in a robot |
| **Node type** / **node** | a kind of part / one part (§10) |
| **Edge type** / **edge** | a permitted join between two ports / one join (§10) |
| **Hyperedge type** / **hyperedge** | a kind of relation over several nodes or edges / one relation (§10) |
| **Port** | a named place on a node type where an edge attaches (§10) |
| **End** | one of the two sides of an edge; the two have names and no order (§10) |
| **Role** / **member** | a named place in a hyperedge type / the node or edge that fills it in a hyperedge (§10) |
| **Feature** | a named knob on a type, which each instance may set (§3.3) |
| **Parameter** | a named knob of the whole space, which each robot may set (§5) |
| **Anchor** | where a node is held to the world (§18) |
| **Join frame** | an edge's own frame, in which the ports at its two ends sit (§18) |
| **Root** | the node a separate piece of a robot is laid out from; the file marks it (§18) |
| **At rest** | with every joint at zero (§18) |
| **Component** | a named group of parts on a robot (§17) |
| **Joint** | one way two joined parts, or a part and the world, can move against each other (§26) |
| **Zero offset** | how far a joint has moved from the pose its ends are written in when it reads 0 (§26) |
| **Drive** | what drives a joint, such as a motor (§30) |
| **Converter** | a program that writes a robot as a simulator file |

---

## 2. Files

A `.cdrf` file is UTF-8 JSON (RFC 8259) whose top level has:

| Field | Value | Default | Meaning |
|---|---|---|---|
| `cdrf` **req** | `"5.0"` | — | format version |
| `meta` | `description`, `authors`, `license`, `url` | — | about the file; not part of the space hash |
| `schemas` | name → schema entry (§14.6) | `{}` | the schemas only the robots use |
| `space` | a space (§4) | — | the types robots are made of |
| `robots` | name → robot (§2.1) | `{}` | robots, each by a name unique in the file |

1. At least one of `space` and `robots` **must** be present, and `robots` alone **must not** be empty.
2. Every robot in a file is from the same space. In a file without a `space`, every robot **must** give the same
   `space.path`.
3. An unknown key is refused everywhere, and so is a name given twice in one object.
4. A whole number is at most 2^53 − 1 in size, and any other number is finite. Text holds no NUL.
5. **Units** are SI: m, kg, s, rad, N, N·m, Pa. Angles are radians.
6. A reader **must** report every problem it can find, each with its place in the file as a JSON Pointer (RFC 6901). It
   **may** stop where the rest can't be judged: a space that is wrong stops it before the robots.

### 2.1 Robots

| Field | Value | Default | Meaning |
|---|---|---|---|
| `space.name` **req** | string | — | the space's name |
| `space.hash` **req** | `sha256:…` (§12) | — | the space's hash |
| `space.path` | relative path | — | where the space is, when it is not in this file |
| `description` | text | — | documentation |
| `parameters` | name → value | each `default` | the robot's parameters (§5) |
| *section* | id → instance | `{}` | the instances of a kind, such as `nodes` (§10) |
| *schema* | the schema's fields | — | a schema's data about the whole robot |

An **instance** has:

| Field | Value | Default | Meaning |
|---|---|---|---|
| `type` **req** | a type's name | — | what it is one of |
| `features` | name → value | each `default` | its features (§3.3) |
| `description` | text | — | documentation |
| *schema* | the schema's fields | — | a schema's data about this instance, and the fields its type leaves to it (§3.5) |

1. The space's name and hash **must** match the space. A reader that can't work the hash out says so (§12, rule 8).
2. A robot's data holds plain values, never expressions (§3.1).
3. Nothing in a robot changes the space hash.

### 2.2 Frames

The core has no geometry. Positions, rotations and frames are the `frames` schema's (§18).

### 2.3 Identifiers

| What | Form |
|---|---|
| robots, instances, and what a schema names in a map (ports, ends, roles, components) | `[A-Za-z0-9_-]+` |
| types | `[A-Za-z0-9_/-]+` |
| features, parameters, schemas | `[A-Za-z_][A-Za-z0-9_]*` |

Each is unique in its own map. An end's name **must** also have a feature's form, since expressions read through it (§3.2).

---

## 3. Values

### 3.1 Expressions

A field on one of the space's **types** holds a literal or an expression. A string containing `${…}` is an expression:

- exactly one `${…}` and nothing else yields the expression's value;
- `${…}` inside a longer string is replaced by the value's text, yielding a string (e.g. a mesh path). A number
  is written as ECMAScript writes it (`3`, not `3.0`); a bool as `true` or `false`.

1. Data on the space itself, on a robot and on an instance is literal, and so is every default.
2. An expression takes the place of one number, string or bool, never of a whole list, map or class.
3. A pattern, a pointer, a map's key and a field its schema marks `plain` (§14.2), such as a port's type, are never expressions.

Expressions, constraints (§9.2) and schemas' rules (§14.5) are Starlark, run by `starlark-pyo3` 2026.1.3: standard Starlark
with floating-point numbers and the `struct` extension, plus the library below.

Use `True`/`False`, `and`/`or`/`not`, and `a if condition else b`. Exponentiation is `pow(a, b)`; `**`, `&&`, `||`, `!` and
`?:` are not supported. Integers remain integers and `/` performs floating-point division. A numeric field refuses a
bool. A `real` value always reads as a floating-point number and an `integer` as an integer, whether written `3` or `3.0`, and `-0.0` reads as `0.0`. Division by zero, math domain errors, results that are not finite, and type errors are failures.

The library is `pi`, the standard Starlark built-ins (`len`, `all`, `any`, `min`, `max`, `sorted` and others), and `sin`, `cos`,
`tan`, `asin`, `acos`, `atan`, `atan2`, `sqrt`, `floor`, `ceil`, `exp`, `log`, `pow`, `clamp`, `sum`, `distinct` and `average`.
`clamp(x, lo, hi)` requires `lo <= hi`. `sum([])` is zero; `all([])` is true and `any([])` false. `min` and `max` require
nonempty inputs. `average` accepts `default=…` for an empty one.

Starlark reaches nothing outside the file: no imports from the host, files, network, clocks or randomness.

A reader **may** limit the time and work that a robot, or the loading of a space, takes, and how deep calls nest, how large a
Starlark file is and how many there are, to stop runaways:

1. A robot or a space that goes over a limit, or that the caller cancels, is **not finished**. That is neither valid nor
   invalid: a reader **must** report it apart from both, and **must not** report the robot as having no problems.
2. One robot that is not finished says nothing about the others in the file.
3. The limits are the reader's. They are not part of the format, nor of the space hash (§12), and not a security boundary.

### 3.2 Scope

What a name reads in an expression on a type, or in a constraint:

| Written | Reads | In |
|---|---|---|
| `name` | the type's own feature, else a parameter (§5) | both |
| `schema.field` | another field of the same element, or of the robot for a constraint without `on` | both |
| `schema.function(…)` | one of the schema's functions (§14.5), asked about the same element | both |
| `end.name` | a feature of the node at that end | edge types |
| `end.schema.field` | a field of the node at that end | edge types |
| `role.name`, `role.schema.field` | the same, of the member with that role | hyperedge types |

1. On an instance every name reads the instance's own values: `length` is this knee's length.
2. `schema` is one the space names (§4). A schema named only beside the space is out of reach.
3. A class or map reads as a dictionary: `spots.tip['x']`.
4. A feature **must not** have the name of a parameter, of a schema the space names, or `pi`; nor may a parameter have one of
   the last two. An end or role **must not** have any of these names, or that of a feature of its own type.
5. Every value an expression names is worked out, even one only an untaken branch uses. An unknown name is refused.
6. What an end or a role reads is known only in a robot. Such an expression is checked in each robot (§14.7).
7. A value that depends on itself is refused.

### 3.3 Features

A feature is declared in a type's `features`; a parameter, in the space's `parameters` in the same form. An instance sets
features in its own `features`.

| Field | Value | Default | Meaning |
|---|---|---|---|
| `type` **req** | `real`, `integer`, `bool`, `enum`, `string` | — | the feature's type |
| `default` **req** | in the domain | — | the value when the instance sets none |
| `min`, `max` | numbers; `real` and `integer` only | unbounded | inclusive bounds |
| `values` | `real`/`integer`: allowed numbers; `enum`: allowed strings | — | the domain as a list; required for `enum`, optional for numbers, forbidden otherwise |
| `unit`, `description` | text | — | documentation; only `unit` counts in the space hash |

1. Every value **must** lie in the domain.
2. Feature values are literals, never expressions.
3. `values` **must not** be given with `min` or `max`, and lists each value once. `1` and `1.0` are the same number; no
   rounding tolerance applies.
4. CDRF gives a feature no meaning of its own. It matters when an expression, a rule or a program reads it.

```json
"length": {"type": "real", "values": [0.02, 0.05, 0.08], "default": 0.05, "unit": "m"},
"count": {"type": "integer", "min": 1, "max": 8, "default": 4}
```

### 3.4 Patterns

A field that selects types or items holds a list of patterns, and selects whatever any of them matches:

| Form | Matches |
|---|---|
| `"Name"` | the type (or port, or other item) of that name |
| `"re:<regex>"` | every one whose whole name matches `<regex>` |

1. `<regex>` uses only syntax shared by Python `re` and ECMAScript: literals, `.`, classes `[…]`, `\d \w \s`,
   anchors, `* + ? {m,n}`, alternation and non-capturing groups.
2. A pattern that matches nothing is refused.
3. A field that selects items of several types, such as ports, **must** match at least one on each of them.

### 3.5 Fixed, free and settable

A field on a type is one of three:

| Sort | On the type | On an instance |
|---|---|---|
| **fixed** | a value or an expression | nothing: the instance has the type's value |
| **free** | `{"$free": {…}}` | the value, or nothing for the default |
| **settable** | a value, an expression, or nothing | the value, or nothing for the type's; only a field its schema declares settable (§14.2) |

```json
"node_types": {"Knee": {"mass": {"total": {"$free": {"min": 0.01, "max": 0.2, "default": 0.05}}}}},
"nodes": {"l0": {"type": "Knee", "mass": {"total": 0.04}}}
```

1. `$free` holds `default` **req**, `min`, `max`, `values`, `unit` and `description`, with the rules of §3.3. The field's own bounds
   hold as well.
2. Only a single number, bool, string or enum can be left free, not an entry inside a list, map or class. To vary one of those,
   write it as an expression of a feature.
3. A feature and a free field differ in who gives them meaning: a schema defines the field; the author defines the feature.

---

## 4. Space

```json
"space": {"name": "…", "schemas": {…}, "files": {…}, "parameters": {…}, "constraints": […],
          "node_types": {…}, "edge_types": {…}, "hyperedge_types": {…}}
```

| Field | Value | Default | Meaning |
|---|---|---|---|
| `name` **req** | string without spaces | — | label for this space (below) |
| `description` | text | — | documentation |
| `schemas` | name → schema entry (§14.6) | `{}` | the schemas the space's data uses |
| `files` | path → hash (§4.2) | `{}` | the files the space uses |
| `parameters` | name → parameter (§5) | `{}` | knobs of the whole space |
| `constraints` | list (§9.2) | `[]` | rules every robot keeps |
| *section* | name → type (§4.1) | `{}` | the types of a kind, such as `node_types` (§10) |
| *schema* | the schema's fields | — | a schema's data about the whole space |

A space is identified by its name together with its hash (§12).

### 4.1 Types

A type, in any section, has:

| Field | Value | Default | Meaning |
|---|---|---|---|
| `features` | name → feature (§3.3) | `{}` | the knobs each instance may set |
| `description` | text | — | documentation |
| *schema* | the schema's fields | — | a schema's data about this type |

Everything else that can be said of a type comes from a schema, under that schema's name:

```json
"Knee": {"features": {"length": {"type": "real", "min": 0.01, "max": 0.08, "default": 0.05, "unit": "m"}},
         "graph": {"ports": {"in": {"type": "knee_in"}, "out": {"type": "knee_out"}}}}
```

### 4.2 Files table

```json
"files": {"meshes/knee.obj": "sha256:3b7e…", "schemas/wiring.json": "sha256:90ac…"}
```

1. Every file the space uses **must** be listed, with the lower-case hex SHA-256 of its bytes: meshes, and the JSON
   and Starlark of the space's own schemas. `cdrf files` writes the hashes.
2. A path is relative to the `.cdrf` that lists it, uses `/`, and never holds a `..` segment. A space and its files are
   shared as one folder.
3. A missing file or a wrong hash is refused.

### 4.3 What format 4.0 had and this leaves out

| In 4.0 | Now |
|---|---|
| `modules`, `measurements` (Starlark files a space brings) | the space's own schema, whose functions constraints call (§14.5) |
| `assets` | `files` (§4.2) |
| `imports` (types of another space) | none yet |
| `extends`, `overrides` (a space derived from another) | none yet |
| namespaces (`"group": [{…}]`) | none yet; a type's name may hold `/` |
| `@groups` and `#tags` in patterns | a list of patterns, or `re:` over names |
| `shared` features (one value per type in a robot) | a parameter |
| fixed features (`value`) | a literal where it is used |
| `config` | none |

Each marked "none yet" can be added without breaking a file.

---

## 5. Parameters

A parameter is a knob of the whole space, declared as a feature is (§3.3). A robot sets it in its own `parameters`.

```json
"parameters": {"scale": {"type": "real", "min": 0.5, "max": 2, "default": 1}}
```

---

## 6. Node types

> **Format 4.0.** This page describes the format before it was split into schemas. Rigid bodies (§6.3) are now
> `shapes`, `visual`, `collision`, `mass` and `rigid_body` (§19–22, §25). For the rest see the table in the introduction.

```json
"node_types": {"Effector/Knee": {"features": {…}, "ports": {…}, "sites": {…}, "body": {…}, "drives": {…}}}
```

| Field | Value | Default | Meaning |
|---|---|---|---|
| `features` | name → feature (§3.3) | `{}` | the type's own features |
| `tags` | list of tag names (§3.5) | `[]` | author-defined type classifications, inherited by every node |
| `root` | bool | `false` | its nodes may be a graph's **root** |
| `ports` **E** | id → frame (§6.1) | `{}` | where edges attach |
| `sites` **E** | id → site (§6.2) | `{}` | sensors, tendon routes, wraps, thrust |
| `body` **E** | rigid or deformable body (§6.3) | none: massless | what it is made of |
| `drives` **E** | name → drive (§6.4) | `{}` | its actuators |
| `description` | text | — | documentation |

1. Each node has its own frame (the **node frame**); every frame below is given in it.
2. `root: true` marks a type whose nodes may be a graph's **root** (§10): the part a robot is built out from,
   which tree converters make the base. A root type **may** still appear as an ordinary node elsewhere.

### 6.1 Ports **E**

`ports` maps a port id to a frame. Each port carries at most one edge in a graph.

### 6.2 Sites **E**

`sites` maps a site id to a frame (inline `xyz`/`rpy`/`quat`) plus, optionally:

| Field | Value | Default | Meaning |
|---|---|---|---|
| `sensor.kind` **req** | below | — | what the sensor reads |
| `sensor.noise` | ≥ 0 | `0` | standard deviation of additive Gaussian noise |
| `sensor.fov` | rad | — | field of view; `camera` only, where it is required |
| `sensor.resolution` | `[w, h]` | — | pixels; `camera` only, where it is required |
| `sensor.max_range` | ≥ 0, m | — | furthest reading; `rangefinder` only |
| `wrap` | `{"sphere": {radius}}` or `{"cylinder": {radius, length}}` | — | a surface a spatial tendon wraps around (§8); cylinder axis along the site's z |

| `kind` | Reads |
|---|---|
| `force`, `torque` | the load the site's node transmits through its edge toward the converter's base (§11.2), in the site frame |
| `imu` | accelerometer + gyro |
| `touch` | normal force on the node's shapes near the site |
| `camera` | an image looking along the site's +x |
| `rangefinder` | distance along +x |
| `magnetometer` | the magnetic field |
| `velocimeter` | the site's linear velocity |
| `frame` | the site's pose |

Joint position and velocity, and actuator force, are always observable and need no sensor.

### 6.3 Body

A node is massless with no `body`. Otherwise its body is **rigid** or **deformable**.

**Rigid:**

| Field **E** | Value | Default | Meaning |
|---|---|---|---|
| `collision` | list of collision shapes | `[]` | shapes the simulator collides |
| `visual` | list of visual shapes | the collision shapes | shapes the simulator draws |
| `inertial.mass` **req** | ≥ 0, kg | — | explicit mass |
| `inertial.com` | 3 numbers, node frame | `[0, 0, 0]` | centre of mass |
| `inertial.inertia` | `ixx iyy izz` (**req**), `ixy ixz iyz` (default `0`) | zero: a point mass | about the COM, in node axes |
| `scale` | `[sx, sy, sz]` | `[1, 1, 1]` | applied to every mesh in the body, about the node origin, in node axes |
| `scaling` | `none`, `uniform-density`, `fixed-mass` | `none` | how an explicit `inertial` follows `scale` (§6.3.1) |

A non-uniform `scale` on a mesh whose frame is rotated against the node axes would shear it, and is refused.

**Collision shape:**

| Field | Value | Default | Meaning |
|---|---|---|---|
| `frame` | frame | identity | the shape's frame in the node frame |
| one geometry **req** | below | — | its size and kind |
| `material` | material name (§7.1) | `settings.material` (§7.3), else none | what it is made of |
| `friction`, `restitution`, `contact` | as in a material | the material's | override for this shape. The whole field is replaced: a `friction` with only `dynamic` drops the material's other coefficients |
| `density` | ≥ 0, kg/m³ | the material's | override for this shape |
| `margin`, `mujoco`, `vsim` | as in a material | the material's | override for this shape; `mujoco` and `vsim` field by field |
| `group` | collision group (§9.1) | `default` | which shapes it collides with |

**Visual shape:** a `frame`, exactly one geometry, `color` (rgba in [0, 1]) and/or `texture` (an asset path).

**Geometries** (in the shape's frame):

| Geometry | Fields | Meaning |
|---|---|---|
| `box` | `size` | full extents x y z, centred |
| `sphere` | `radius` | centred |
| `cylinder` | `radius`, `length` | axis along z, centred |
| `capsule` | `radius`, `length` | axis along z, centred; `length` excludes the caps |
| `ellipsoid` | `radii` | semi-axes x y z |
| `mesh` | `path`, `convex` | an asset; units m. `convex`: `hull` (default, its convex hull), `decompose` (a convex decomposition), `exact` (as given, for simulators that support it; otherwise the converter reports it) |

**Mass.**

1. With `inertial`, the body has exactly that mass and inertia.
2. Without it, each collision shape contributes `density × volume` (its own `density`, else its material's) with
   the inertia of a uniform solid, and the body's mass is the sum; a shape with neither contributes nothing.
3. A body with collision shapes but no mass anywhere is refused.

**Deformable:**

```json
"body": {"deformable": {"kind": "volume", "mesh": "meshes/pad.msh", "material": "silicone"}, "visual": […]}
```

| `kind` | Needs |
|---|---|
| `volume` | `mesh`: a tetrahedral mesh (Gmsh `.msh` or `.vtk`) |
| `shell` | `mesh`: a triangle surface mesh, `thickness` |
| `cable` | `length`, `radius`, `segments`; along the node's +x from its origin |

1. Its `material` **must** have `elastic` (§7).
2. Mass is density × volume.
3. Each port attaches to the mesh vertices within 1 mm of the port origin (at least the nearest one).

#### 6.3.1 Inertia scaling

With `inertial` and `scale` both present, `inertial` describes the body at scale 1 and the rule applies. Let
`D = diag(sx, sy, sz)`, `m` the mass, `c` the COM, `I` the inertia about `c` in node axes, and `S = ½·tr(I)·𝟙 − I` its
second moment:

| `scaling` | mass | COM | second moment |
|---|---|---|---|
| `none` | `m` | `c` | `S` (write expressions instead) |
| `uniform-density` | `det(D)·m` | `D·c` | `det(D)·D·S·D` |
| `fixed-mass` | `m` | `D·c` | `D·S·D` |

and the scaled inertia is `I′ = tr(S′)·𝟙 − S′`. For uniform `s`: `uniform-density` gives mass ×s³ and inertia ×s⁵;
`fixed-mass` inertia ×s².

### 6.4 Drives **E**

`drives` maps a drive name to an actuator; `main` is the one a joint uses unless it names another (§7.2).

| Field | Value | Default | Meaning |
|---|---|---|---|
| `control` **req** | `torque`, `position`, `velocity`, `pneumatic`, `muscle`, `adhesion` | — | control mode |
| `gear` | number | `1` | action → actuation: an action `u` gives `gear·u` N·m (revolute) or N (prismatic, tendon, site) |
| `effort` | ≥ 0 | unlimited | max \|force or torque\| |
| `velocity` | ≥ 0 | unlimited | max \|joint speed\| |
| `action_range` | `[lo, hi]` | unlimited | the action is clipped to it |
| `time_constant` | s | `0` | first-order lag τ from action to actuation |
| `gains` | `kp`, `kd`, `ki`, each ≥ 0 and optional | — | for `position` (target = action) and `velocity` (target = action) |
| `pneumatic` | `area` (**req**) m², `bias` [b0, b1, b2] | — | a cylinder whose pressure follows the action with lag τ; force = area·pressure |
| `muscle` | `range`, `force`, `scale`, `lmin`, `lmax`, `vmax`, `fpmax`, `fvmax` | — | MuJoCo's muscle model |
| `adhesion` | `force` (**req**), N | — | pulls the node's own collision shapes toward whatever they touch, scaled by the action |
| `transmission` | `"joint"` or `{"site", "direction"}`; `direction` defaults to the site's +z | `"joint"` | `joint`: acts on the joints and tendons that name this drive. `site`: a force (or thrust) at a site, along `direction` in the site frame |
| `axis`, `limit`, `dynamics` | as on a joint (§7.2); `axis` in the node frame | — | defaults for every joint this drive turns; missing `dynamics` fields are `0` |
| `zero_offset` **E** | number, radians | `0` | default physical zero-pose rotation for revolute/continuous joints this drive turns (§7.2); a joint may override it |

1. `gains` is allowed only with `position` and `velocity`.
2. The `pneumatic`, `muscle` and `adhesion` blocks are allowed only with their control mode, where they are required.
3. An `adhesion` or site-transmission drive acts on its own node and is named by no joint.

### 6.5 Anchors

A node type **may** declare a feature named `anchor` of type `anchor`. Its `values` map option names to `null` (the
node floats) or an anchor:

```json
{"frame": {"xyz": [0, 0, 0.1]},
 "joints": [{"type": "prismatic", "axis": [1, 0, 0], "driver": "self.slide", "limit": [-0.5, 0.5]}]}
```

| Field | Value | Default | Meaning |
|---|---|---|---|
| `frame` | frame | identity | the node's anchor frame |
| `joints` **req** | list of joints (§7.2), `driver` `self`, `self.<drive>` or `none`; may be empty | — | from the **world frame** to `frame`, in order |

1. An empty `joints` list welds the node to the world. A node type without an `anchor` feature always floats.
2. An axis written on an anchor joint is in the world frame; one inherited from a drive is mapped from the node
   frame in the reference pose before offsets. Anchor hinges use the same `zero_offset` rules as edge hinges;
   their offsets compose in joint order about the same pivots as reported motion. The final anchor joint pivots
   at `frame.xyz`; preceding anchor joints pivot at the world origin. For a single hinge, the offset changes
   the node's orientation at the anchor position, without rotating that position about the world origin.
3. Any number of nodes **may** be anchored.
4. Where the world frame sits (the spawn pose) is not part of CDRF.

---

## 7. Materials and edge types

> **Format 4.0.** This page describes the format before it was split into schemas. `materials` (§23) and `contact` (§24)
> replace §7.1, all but `elastic` and the settings for one simulator. For the rest see the table in the introduction.

### 7.1 Materials **E**

```json
"materials": {"pla": {"density": 1250, "friction": {"static": 0.6, "dynamic": 0.5, "torsional": 0.005,
                      "rolling": 0.0001}, "restitution": 0.1, "contact": {"stiffness": 1e5, "damping": 50},
                      "margin": 0.001, "mujoco": {"condim": 3, "solimp": [0.9, 0.95, 0.001]},
                      "vsim": {"roughness": 0.2}}}
```

| Field | Value | Default | Meaning |
|---|---|---|---|
| `density` | ≥ 0, kg/m³ | none: shapes using it add no mass (§6.3) | mass per volume of shapes using it |
| `friction.static` | ≥ 0 | converter's † | static coefficient |
| `friction.dynamic` | ≥ 0 | converter's | sliding coefficient |
| `friction.torsional` | ≥ 0, m | converter's | resistance to spinning |
| `friction.rolling` | ≥ 0, m | converter's | resistance to rolling |
| `restitution` | 0 … 1 | converter's | bounce |
| `contact.stiffness` | ≥ 0, N/m | converter's | soft-contact spring |
| `contact.damping` | ≥ 0, N·s/m | converter's | soft-contact damper |
| `margin` | ≥ 0, m | converter's | distance at which contact starts |
| `mujoco.condim` | `1`, `3`, `4`, `6` | MuJoCo's | MuJoCo only: contact dimensions (`1` no friction, `3` sliding, `4` + torsional, `6` + rolling) |
| `mujoco.solimp` | 3 to 5 numbers | MuJoCo's | MuJoCo only: contact impedance |
| `mujoco.solref` | 2 numbers | MuJoCo's | MuJoCo only: contact reference, either form |
| `mujoco.priority` | integer | MuJoCo's | MuJoCo only: which shape's numbers a contact takes |
| `vsim.roughness` | ≥ 0 | VSim's | VSim only: material roughness |
| `elastic.youngs_modulus` * | ≥ 0, Pa | — | stiffness of a deformable body |
| `elastic.poisson_ratio` * | (−1, 0.5) | — | lateral strain ratio |
| `elastic.damping` | ≥ 0 | — | internal damping |

\* required when `elastic` is given; `elastic` is required by deformable bodies (§6.3).

† a **converter** is the program that writes a graph as one simulator's robot file (§11). "Converter's" means that
simulator's own default, or the value its converter picks, which the converter **must** report (§11.4).

1. When two shapes touch, the converter's simulator combines their materials by its own rule.
2. A contact field (`friction`, `restitution`, `contact`, `margin`, `mujoco`, `vsim`) missing from a material, or
   on a shape with no material and no `settings.material` (§7.3), takes the converter's default.
3. Expressions in a material read only parameters (§3.2); `mujoco` fields are literals.
4. A shape's `mujoco` and `vsim` fields replace its material's field by field.
5. In MuJoCo, `mujoco.solref` replaces `contact.stiffness` and `contact.damping`, which are reported dropped.
6. A field under `mujoco` or `vsim` that this spec doesn't list is invalid. A user's own settings go in `user`
   features (§3.3).

### 7.3 Settings

```json
"settings": {"material": "pla",
             "mujoco": {"integrator": "implicitfast", "joint": {"solreflimit": [0.02, 1]},
                        "coupling": {"solref": [0.004, 1], "solimp": [0.999, 0.999, 0.001]}}}
```

| Field | Value | Default | Meaning |
|---|---|---|---|
| `material` | material name (§7.1) | none | the material of collision shapes that name none |
| `merge_rigid_default` | boolean | `true` | allow nodes to merge into their layout parent's output body across rigid edges; a node's `merge_rigid` overrides this (§10, §11.2) |
| `mujoco.integrator` | `Euler`, `RK4`, `implicit`, `implicitfast` | MuJoCo's | MuJoCo only: the integrator |
| `mujoco.joint` | as a joint's `mujoco` (§7.2) | none | MuJoCo only: every joint's limit settings, under its own |
| `mujoco.coupling.solref` | 2 numbers | `[0.004, 1]` | MuJoCo only: how stiffly a coupling holds its ratio |
| `mujoco.coupling.solimp` | 3 to 5 numbers | `[0.999, 0.999, 0.001]` | MuJoCo only: a coupling's impedance |

1. Only the space being converted counts: an imported space's `settings` are ignored.
2. Nothing overrides `mujoco.integrator`; a joint's own `mujoco` fields replace `mujoco.joint`'s field by field.
3. Settings are part of the space and its hash (§12). Scene settings (timestep, solver, gravity, fluid, the floor's
   contacts) are not: they belong to whatever loads the robot.

### 7.2 Edge types

```json
"edge_types": {"knee_any": {"parent": "Effector/Knee", "child": "re:.*", "parent_port": "out", "child_port": "in",
               "where": "child.mount == 'up'", "mate": {…}, "joints": […], "compliance": {…}, "collide": false,
               "features": {…}}}
```

| Field | Value | Default | Meaning |
|---|---|---|---|
| `parent` **req** | pattern (§3.4) | — | node types allowed as parent |
| `child` **req** | pattern | — | node types allowed as child |
| `parent_port` **req** | port id or `re:` pattern | — | parent ports allowed |
| `child_port` **req** | port id or `re:` pattern | — | child ports allowed |
| `where` | boolean expression | — | the type applies only where it is true; absent, it always applies |
| `mate` **E** | frame | identity | the child port's frame in the parent port's frame, with every joint's geometric motion at 0 (reported hinge coordinate `q = -zero_offset`) |
| `joints` | list of joints (below) | `[]`: rigid | in series, parent side first |
| `compliance.stiffness` **req** **E** | 6-vector, x y z rx ry rz | — | a spring at the mate, in the parent port frame, on the axes no joint frees |
| `compliance.damping` **E** | 6-vector | zeros | its damper, same axes |
| `collide` | bool | `false` | whether the parent and child nodes collide with each other |
| `features` | name → feature (§3.3) | `{}` | the edge type's own features |
| `tags` | list of tag names (§3.5) | `[]` | author-defined type classifications, inherited by every edge |
| `description` | text | — | documentation |

1. **An edge type is the permission**: a graph edge is valid only against its type (§10.1).
2. Two edge types **may** match the same pair of ports; a graph edge names which one it uses.
3. Expressions read own features, `parent.<f>`, `child.<f>` and parameters (§3.2).

**Pose.** With joints `J₁ … Jₙ` at positions `q`, the child's node frame in the parent's node frame is

```
T = P_parent · J₁(q₁ + o₁) · … · Jₙ(qₙ + oₙ) · M · P_child⁻¹
```

where `P_parent` and `P_child` are the ports and `M` the mate. For a revolute or continuous joint, `o` is its resolved
`zero_offset`; for all other joint types, `o = 0`. Joints sit at the parent port, in series, parent side first;
joint *k*'s declared axis is expressed in the frame after the preceding joints' motions. Offsets compose with
the existing mate, including its translation; they do not replace it.

#### Joints **E**

| Field | Value | Default | Meaning |
|---|---|---|---|
| `type` **req** | `revolute`, `continuous`, `prismatic`, `spherical`, `universal` | — | kind of motion |
| `driver` **req** | `parent`, `child`, `parent.<drive>`, `child.<drive>`, `none` | — | whose drive turns it; a bare `parent`/`child` means its `main` drive |
| `axis` | unit 3-vector, parent port frame | the drive's | revolute, continuous and prismatic |
| `axes` | two unit 3-vectors, parent port frame | — | universal only, where it is required |
| `limit` | `[lo, hi]` rad or m; spherical: the cone half-angle | the drive's | a continuous joint has none and ignores its drive's |
| `zero_offset` **E** | number, radians; revolute and continuous only | the drive's, else `0` | positive-axis rotation of the physical pose at reported coordinate `q = 0` |
| `dynamics.damping` | ≥ 0 | the drive's, else `0` | viscous damping |
| `dynamics.stiffness` | ≥ 0 | the drive's, else `0` | spring toward `spring_ref` |
| `dynamics.spring_ref` | number | the drive's, else `0` | the stiffness's rest position |
| `dynamics.friction` | ≥ 0 | the drive's, else `0` | dry friction |
| `dynamics.armature` | ≥ 0 | the drive's, else `0` | rotor inertia |
| `initial` | a number; spherical: an axis-angle 3-vector; universal: two numbers | — | start position; a graph edge **may** override it (§10) |
| `mujoco.solreflimit` | 2 numbers | `settings.mujoco.joint`'s, else MuJoCo's | MuJoCo only: limit reference |
| `mujoco.solimplimit` | 3 to 5 numbers | `settings.mujoco.joint`'s, else MuJoCo's | MuJoCo only: limit impedance |

1. A driven joint takes `axis`, `limit`, `zero_offset` and `dynamics` from its driver's drive, field by field, wherever it states
   none.
2. A drive's `axis` is in its own node's frame and is mapped into the joint's reference frame before offsets: for a `child`
   driver by the rotation of `M · P_child⁻¹`, for a `parent` driver by the inverse rotation of `P_parent`.
3. A revolute, continuous or prismatic joint **must** have an `axis`, and a revolute joint a `limit`: its own or its
   drive's. A `none` joint has no drive, so it states its own; it is unactuated. A drive has no `axes`, so a
   universal joint always states its own. A spherical joint needs none.
4. A prismatic joint with no `limit` (its own or its drive's) slides without limit.
5. The drive's actuation turns the joint.
6. `zero_offset` changes the morphology's physical zero pose. Limits, `initial`, `spring_ref`, position targets
   and coupling coordinates remain in reported joint coordinates, relative to that zero. It is not a sensor
   calibration that preserves the old physical stops. An explicit joint value, including `0`, overrides its
   drive's default. A passive hinge may set it directly. Declaring or inheriting it on another joint type is invalid.
7. A node feature named `zero_offset` has no automatic meaning. A drive may read an ordinary feature as
   `"zero_offset": "${zero_offset}"`; an edge joint may read `"${child.zero_offset}"` or
   `"${parent.zero_offset}"`. Those features use the ordinary fixed/free, range/list and shared rules (§3.3).

| Kind | Written as |
|---|---|
| rigid | no joints |
| child-driven | one joint, `driver: "child"` |
| parent-driven | one joint, `driver: "parent"` |
| double | two joints (e.g. one parent-driven, one child-driven) |
| passive | `driver: "none"` with its own axis and limit |

---

## 8. Hyperedge types

> **Format 4.0.** This page describes the format before it was split into schemas. The schema that replaces it is
> not written yet: see the table in the introduction.

A hyperedge spans several nodes or edges, each bound to a **role**:

```json
"members": {"a": {"edge": "proximal_middle"}, "tip": {"node": "Distal"}}
```

| Field | Value | Default | Meaning |
|---|---|---|---|
| `kind` **req** | `coupling`, `fixed_tendon`, `spatial_tendon`, `slider_crank` | — | below |
| `members` **req** | role → `{"node": pattern}` or `{"edge": pattern}` | — | `node` patterns select node types; `edge` patterns select edge type names |
| `features` | name → feature (§3.3) | `{}` | the hyperedge type's own features |
| `tags` | list of tag names (§3.5) | `[]` | author-defined type classifications, inherited by every hyperedge |
| `description` | text | — | documentation |

1. Fields are **E** and read `<role>.<f>` (§3.2).
2. Sites are named `role.site`; joints `{"member": role, "index": k}`, `index` default `0`.

| `kind` | Fields (**bold** required) | Means |
|---|---|---|
| `coupling` | **`joints`** (two), **`ratio`**, `offset` (default `0`) | `q_b = ratio·q_a + offset`, `a` the first joint (the leader) and `b` the second (the follower), held as closely as the simulator allows. A gear train or mimic joint |
| `fixed_tendon` | **`joints`**, each with **`coef`**; `rest_length`, `stiffness`, `damping`, `limit`; `drive` | a length `L = Σ coefₖ·qₖ` with a spring about `rest_length`, limits on `L`, and optionally an actuator on `L` |
| `spatial_tendon` | **`route`** (two or more steps); `rest_length`, `stiffness`, `damping`, `limit`; `drive` | a cord through `{"site": …}` points in order, wrapping around `{"wrap": …}` sites (§6.2); `L` its length |
| `slider_crank` | **`crank`**, **`slider`** (sites), **`rod_length`**, **`drive`** | a rod of fixed length from the crank site to a pin on the slider site's z axis; the drive acts on the pin's travel `x` |

1. A hyperedge's `drive` is a drive (§6.4) acting on `L` (tendons) or `x` (slider-cranks).
2. A coupling has no drive: the joints it couples keep their own.
3. A coupling's `ratio` is not 0, and its two joints differ. In a graph, a joint follows at most one other, and
   couplings form no loop, even where they agree. Chains are fine: a follower may lead other joints.
4. Positive force on a tendon lengthens it. A spatial tendon is a cord, so its spring and drive only pull: the spring
   acts only while `L` is over `rest_length`, and the drive's force is never positive. Pulling with a `torque` drive
   takes a negative `gear·u`. A fixed tendon's spring and drive act both ways.
5. A spatial tendon whose `stiffness` isn't 0 needs a `rest_length`. A fixed tendon's `rest_length` is 0 when unset.
6. In a `route`, each wrap has a site just before it and one just after.
7. A slider-crank's pin is a point, not a body. Of the two points on the slider site's z axis that are `rod_length`
   from the crank site, it is the one with the lower z. `x` is its z in the slider site's frame, and positive force
   pushes it along +z. The rod only passes on the drive's force: it doesn't constrain the bodies. Where the rod can't
   reach the axis, the pin's position is up to the simulator.
8. A slider-crank's `rod_length` is more than 0.

---

## 9. Collision and constraints

### 9.1 Collision

> **Format 4.0.** This section describes the format before it was split into schemas. Rigid shapes now have `collision` (§21).

```json
"collision": {"groups": {"palm": {"collides_with": ["world"]}, "finger": {"collides_with": ["world", "finger"]}},
              "exclude": [["Palm", "@phalanx"]]}
```

| Field | Value | Default | Meaning |
|---|---|---|---|
| `groups` | name → `{"collides_with": [group, …]}` | `{}` | collision groups; the list holds this space's groups, `default` or `world` |
| `exclude` | list of `[pattern, pattern]` | `[]` | pairs of node-type patterns whose nodes never collide |

1. Every collision shape is in one group: the one it names, else `default`, which collides with everything.
2. Two shapes collide when either's group lists the other's (collision is symmetric); `world` means everything
   outside this graph.
3. The two nodes of an edge never collide unless its type says `collide: true`.
4. A converter **may** report a rule its simulator cannot express exactly.

### 9.2 Constraints

```json
"constraints": [
  {"expr": "graph.is_tree()", "description": "the walker is one piece with no loop"},
  {"on": {"node": ["Knee"]}, "expr": "length >= 2 * knee_radius"}
]
```

| Field | Value | Default | Meaning |
|---|---|---|---|
| `expr` **req** | an expression, written without `${…}` | — | must be `True` |
| `on` | one kind → patterns (§3.4) over its types | the robot | checked for each instance of those types; else once for each robot |
| `description` | text | — | what the reader says when it fails |

1. The result **must** be a bool; a number or string does not count as true or false.
2. The expression reads what §3.2 says: on an instance, what an expression on its type reads; for the robot,
   parameters, fields and functions.
3. A robot that breaks a constraint is invalid. The space's types are checked at their defaults for whether the expression can
   be worked out, not for whether it holds.
4. What an expression can't say, a rule of the space's own schema can (§14.5).

---

## 10. Graph

`graph` is a standard schema (§14), version 1.0. It says which parts there are and what is joined to what. It gives
nothing a place, a mass or a way to move: other schemas do that, and a file that needs no graph leaves it out.

It declares three kinds of element:

| Kind | Types, in the space | Instances, in a robot |
|---|---|---|
| `node` | `node_types` | `nodes` |
| `edge` | `edge_types` | `edges` |
| `hyperedge` | `hyperedge_types` | `hyperedges` |

### 10.1 Ports

On a node type:

| Field | Value | Default | Meaning |
|---|---|---|---|
| `graph.ports` | name → port | `{}` | the places an edge can attach |
| `graph.ports.*.type` **req** | string | — | what sort of port it is, in the author's words: ends name the types they take |

```json
"Knee": {"graph": {"ports": {"in": {"type": "knee_in"}, "out": {"type": "knee_out"}}}}
```

1. A port has a name and nothing about where it is: that is in `frames.ports` (§18).
2. A port's `type` alone decides which ends take it. Ports that the same ends take share a type, whatever node types they
   are on; two ports that some edge type must tell apart, such as a knee's `in` and `out`, have types of their own.
3. A type is a plain name: it is declared by being used, and is compared letter for letter, never as a pattern.
4. A type is plain text, never an expression. Which ports fit which is then the same in every robot, and a program can work it
   out once from the space.

### 10.2 Ends

An edge type names its two **ends** and what each takes:

| Field | Value | Default | Meaning |
|---|---|---|---|
| `graph.ends` **req** | name → end | — | exactly two |
| `graph.ends.*.port_type` **req** | list of port types | — | the types of port it takes, on any node type: at least one, none twice |

An edge says what is at each:

| Field | Value | Default | Meaning |
|---|---|---|---|
| `graph.ends` **req** | the type's end names → attachment | — | both ends |
| `graph.ends.*.node` **req** | node id | — | the node at this end |
| `graph.ends.*.port` **req** | port name | — | the port of it that is used |

```json
"torso_knee": {"graph": {"ends": {"torso": {"port_type": ["slot"]},
                                  "leg":   {"port_type": ["knee_in"]}}}},
"e0": {"type": "torso_knee", "graph": {"ends": {"torso": {"node": "torso", "port": "slot0"},
                                                "leg":   {"node": "l0",    "port": "in"}}}}
```

1. The two ends have names and no order. Neither is a parent.
2. The port at each end **must** be of a type that end takes. An end can't name a node type or a port: what must be told
   apart needs a port type of its own.
3. Every port type an end takes **must** be the type of some port in the space, so that a misspelt one is found.
4. No port of a node carries two edges in a robot.
5. Loops, separate pieces and a robot with no nodes are valid. A space that wants otherwise says so in a constraint, such
   as `graph.is_tree()`.

### 10.3 Roles and members

A hyperedge type names its **roles**; a hyperedge gives each its **member**:

| Field | Value | Default | Meaning |
|---|---|---|---|
| type: `graph.roles` **req** | name → role | — | the places in the relation |
| type: `graph.roles.*.node` | patterns over node types | — | the node types that can play it |
| type: `graph.roles.*.edge` | patterns over edge types | — | the edge types that can play it |
| instance: `graph.members` **req** | the type's role names → member | — | who plays each |
| instance: `graph.members.*.node` | node id | — | the node |
| instance: `graph.members.*.edge` | edge id | — | the edge |

```json
"curl": {"graph": {"roles": {"leader": {"edge": ["knuckle"]}, "follower": {"edge": ["knuckle"]}}}},
"c0": {"type": "curl", "graph": {"members": {"leader": {"edge": "e0"}, "follower": {"edge": "e1"}}}}
```

1. A role says either `node` or `edge`, and its member gives the same one.
2. Every role has one member, of a type the role allows.
3. A hyperedge says only that these belong together. What the relation does is another schema's to say.

### 10.4 Functions

Expressions and constraints call these as `graph.<name>(…)`. A schema that builds on `graph` loads them (§16).

| Function | Gives |
|---|---|
| `nodes(types=None)`, `edges(types=None)`, `hyperedges(types=None)` | the robot's elements, or those whose type matches a list of patterns, each as §16 describes |
| `neighbors(id)` | the nodes joined to a node, each once |
| `is_connected()` | whether edges join every node into one piece; `False` for a robot with no nodes |
| `is_tree()` | whether it is connected and has no loop |

All of them need a robot. Hyperedges join nothing.

---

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

---

## 12. Space hash

`sha256:` and the lower-case hex SHA-256 of the space's **canonical form**, serialised by RFC 8785 (JSON
Canonicalization Scheme). There is one hash, of the space. The canonical form is the `space` object with:

- every named set replaced by the schemas it holds (§14.8);
- every schema's entry reduced to its name and major version;
- every field that equals its schema's default left out, at any depth;
- every `description` in the core's own data left out: of the space, a type, a feature, a parameter, a free field or a constraint;
- every empty `files`, `parameters`, `constraints`, `features` and section left out.

1. Two spaces with the same canonical form are the same space, so writing a default out changes nothing.
2. A schema's default therefore **must not** change within a major version.
3. A schema's own rules are not in the hash. A standard schema is fixed by its name and version; a schema the space
   brings is in `files`, so its content counts.
4. A file enters through its hash in `files`.
5. Numbers are compared as RFC 8785 writes them: `1` and `1.0` are the same. The order of a map's entries does not count; that
   of a list's does. So neither may change what a file means: §3.1 and §16 fix how numbers and maps read.
6. Nothing in a robot, in `meta`, or in the schemas named beside the space is in it.
7. Defaults can only be left out by who knows them. A reader with no definition of a schema the space names, which it may
   lack when the schema is optional, can't work the space hash out. It **may** give a **partial hash** instead: that of the
   canonical form without the unknown schemas' data, with their names left out of `schemas` and given, each with its major version,
   under `left_out`.
8. A partial hash is written `partial:sha256:…` and is given with the list of schemas it leaves out. It **must not** be given or
   accepted as a space hash. A reader that has only a partial hash **must** report the hash a robot names (§2.1) as not checked.
9. A schema that a reader knows but leaves out of the set it reads with (§14.6) still counts, and the hash is whole.

---

## 13. Defaults

> **Format 4.0.** This table is of the format before it was split into schemas. A schema's own defaults are
> now in its definition (§14.2).

| Field | Default |
|---|---|
| `mate`, any frame (port, site, shape, anchor) | identity |
| `joints` | `[]` (rigid) |
| `collide` | `false` |
| node type `root` | `false` (removed, not written out) |
| type `tags` | `[]` (removed, not written out); nonempty lists are sorted in canonical form |
| `zero_offset` on a drive or passive hinge | `0` (removed, not written out); a driven joint inherits when absent, so an explicit joint `0` remains significant |
| `scaling` | `none` |
| mesh `convex` | `hull` |
| drive `gear` | `1` |
| drive `time_constant` | `0` |
| drive `transmission` | `joint` |
| `dynamics` fields | `0` |
| sensor `noise` | `0` |
| coupling `offset` | `0` |
| hyperedge joint `index` | `0` |
| collision shape `group` | `default` |
| drive named by `parent` / `child` / `self` | `main` |

---

## 14. Schemas

A **schema** defines one sort of data: which fields it puts on which elements, their types, and the rules they keep. The
format has a small core (values, expressions, features, parameters, files, the hash, and this mechanism) and schemas
for everything else. The core gives no schema special treatment, `graph` included.

A schema has up to three pieces:

| Piece | Holds | May say a file is wrong |
|---|---|---|
| a JSON file **req** | fields, their types and defaults, and everything a tool needs to know without running code | yes, by its types and bounds |
| a Starlark file | rules, and functions that expressions call | yes |
| installed Python | derived values, and changes to other schemas' values | no: it only computes |

Schemas that come with `cdrf`: `graph` (§10), `components` (§17), `frames` (§18), `shapes` (§19), `visual` (§20), `collision` (§21),
`mass` (§22), `materials` (§23), `contact` (§24), `rigid_body` (§25), `joints` (§26), `joint_limits` (§27), `joint_dynamics` (§28),
`springs` (§29), `drives` (§30), `sensors` (§31), `limit_sweep` (§32), `symmetries` (§33), `rigid_merging` (§34) and `solver` (§35). A file can
name several at once by a named set (§14.8).

### 14.1 The definition

```json
{
  "schema": "wiring",
  "version": "1.0",
  "description": "Cables through the joins of a robot.",
  "builds_on": {"graph": "1.0"},
  "starlark": "wiring.star",
  "on": {
    "graph.node_types": {"sockets": {"type": "integer", "min": 0, "default": 2}},
    "graph.edge_types": {"cables": {"type": "integer", "min": 0, "default": 1}}
  },
  "rules": [{"on": "graph.nodes", "check": "enough_sockets"}],
  "functions": ["cables"]
}
```

| Field | Value | Default | Meaning |
|---|---|---|---|
| `schema` **req** | identifier (§2.3) | — | its name, and the key its data sits under |
| `version` **req** | `"major.minor"` | — | below |
| `description` | text | — | documentation |
| `builds_on` | schema → lowest version | `{}` | the schemas it uses |
| `kinds` | kind → `{types, instances, description}` | `{}` | the kinds of element it declares: the section of types and, optionally, that of instances |
| `value_types` | name → value type (§14.3) | `{}` | types of its own, for its fields and for schemas that build on it |
| `on` | target → field name → field (§14.2) | `{}` | the fields it puts on elements |
| `starlark` | file name | none | its Starlark file, beside this one |
| `rules` | list of `{on, check, always}` | `[]` | a target, the function that checks it, and whether it runs on elements without the schema's data (§14.5) |
| `functions` | list of names | `[]` | the functions expressions may call (§14.5) |
| `changes` | value type → Python function | `{}` | the values of other schemas it changes (§14.4) |

1. A **target** is a section (`graph.node_types`), `robot` or `space`.
2. Another schema's section or value type is written `schema.name`, and that schema **must** be in `builds_on`.
3. A schema **must not** have a name the core uses. A section **must not** have a schema's name, and no two schemas in a
   file may declare the same section or kind.
4. **Versions.** A new minor version only adds. Anything that would change the meaning of a file that was valid, a
   default included, is a new major version.

### 14.2 Fields

A field is a type (§14.3) written as a string, or an object:

| Field | Value | Default | Meaning |
|---|---|---|---|
| `type` **req** | a type (§14.3) | — | what it holds |
| `default` | a value of the type | — | the value when it is left out |
| `optional` | bool | `false` | may be left out, and then has no value |
| `min`, `max` | numbers | unbounded | bounds of every number in it |
| `unique` | bool | `false` | no entry twice in any list in it |
| `plain` | bool | `false` | no number, string or bool in it may be an expression |
| `unit`, `description` | text | — | documentation |
| `settable` | bool | `false` | on a type: an instance may set it (§3.5) |
| `names` | a word | — | the field is a map whose keys name items of this sort, such as `port`, that pointers can point at; one field a sort on each kind. The names are known before the values, which may wait for a robot (§14.7) |
| `reads` | bool | `false` | on an instance: a map from an item of the type to a class with a pointer in it; expressions on the type read other elements by its keys (§3.2) |
| `derive` | Python function | — | worked out, never written in a file (§14.4) |

1. A field without `default` or `optional` is required wherever the schema's data is written.
2. An element has a schema's data when the schema's name is in it, `{}` being enough to take every default. Without it the
   element has none, and its defaults don't apply. The schema that declares a kind always applies to its elements.
3. A field has one type. A choice between forms, or a short form beside a long one, is not possible.

### 14.3 Types

| Written | Holds |
|---|---|
| `real`, `integer`, `bool`, `string` | one value |
| `enum<a\|b>` | one of these strings |
| `file` | the path of a file in the space's files table (§4.2) |
| `list<T>`, `T[3]` | a list of any length, or of exactly 3 |
| `map<T>` | name → `T`; names as in §2.3 |
| `map<K,T>` | the same, with keys of type `K`, such as `item<end>` |
| `ref<nodes>` | a pointer: the id of one element of a section |
| `select<node_types>` | patterns (§3.4) over the types of a section |
| `item<port>`, `item<port@node>` | the name of one item, of this element or of the one that the entry `node` beside it points at |
| `select<port@node>` | patterns over the items of all the types that the entry `node` beside it selects |
| `Port`, `graph.Port` | a value type |

A **value type** is an entry in `value_types`:

- `{"class": {"x": "real", "y": {"type": "real", "default": 0}}}`: an object with these entries, each declared as a field
  is, with `type`, `default`, `optional`, `min`, `max`, `unique`, `plain`, `unit` and `description`;
- `{"is": "real", "min": 0}`: another type under a name of its own, optionally with bounds.

Either form **may** also have `check`: a function in the schema's Starlark file that gets a value of the type and returns a
list of messages, empty when all is well.

1. A value type **must not** hold itself by a required entry or a default, since its values would never end.
2. Give a value type a name when other schemas should be able to use it or change it.
3. A pointer **must** be an entry with a key that says what it points at, such as `{"node": "l0"}`, not a bare id.
   Entries can then be added beside it later.
4. A `check` runs on every value of the type, wherever a schema uses it, as the value is read, and again after a change (§14.4).
   It gets the value alone, in the form of §16: a class as a dictionary, with `None` for an optional entry left out. A check that needs more is a rule (§14.5).

### 14.4 Python: derived values and changes

A schema's Python is installed as a package. Its entry point in the group `cdrf.schemas`, under the schema's name, is a
module with the functions the definition names. That of a schema that comes with `cdrf` comes with it. A file never says which
code to run.

| Named by | Called as | Gives |
|---|---|---|
| `derive` | `f(x)` | the field's value, or `None` for none |
| `changes` | `f(value, x, at)` | the value to use instead, or `None` to leave it; `at` is its place in the file |

`x` has the members of §16, with `x.type`, `x.robot` and `x.space` as attributes, and the same limit: a schema reads
only what it builds on. It also has `x.file(path)`: the contents of a file in the space's files table. A value that needs them is
unavailable when the JSON was read without its folder.

1. **Changes are named by value type.** `"changes": {"frames.Pose": "scale"}` runs `scale` on every value of that type,
   wherever a schema uses it, before anybody reads it. Expressions, rules and programs all see the changed value.
2. A schema changes only types of schemas it builds on, never its own.
3. Two schemas that change the same value on the same element is an error. No order between them is implied. They may change
   different parts of a value when the parts are value types of their own.
4. The result **must** be a value of the type, where `None` for an optional entry leaves it out. It is not changed again. Nor is
   a derived value, or anything in it: it is worked out from values already changed.
5. A schema that changes values is always required (§14.6): without it, the others' values would be wrong.
6. Python computes. To refuse a file, use a rule. A failure in it is a fault in the schema, not in the file. What it is given
   is a copy.
7. It **must** give the same result for the same input: what it reads through `x`, and the `value` and `at` of a change. A
   clock, a random number, or a file read in any other way than `x.file` is no input. A reader **may** use a result again wherever
   the input is the same.

### 14.5 Starlark: rules and functions

The Starlark file for the definition above:

```python
def enough_sockets(x):
    """Every cable of the joins at a part has a socket there."""
    used = 0
    for edge in x.robot().elements("edges"):
        if x.id in [end["node"] for end in edge.field("graph.ends").values()]:
            used += edge.field("wiring.cables", default=0)
    sockets = x.field("wiring.sockets")
    return [] if used <= sockets else ["%d cables, but %d sockets" % (used, sockets)]

def cables(x):
    """The cables in the whole robot."""
    return sum([edge.field("wiring.cables", default=0) for edge in x.robot().elements("edges")])
```

1. **A rule** gets one element (§16) and returns a list of messages: empty when all is well. It runs on every element of
   its target that has the schema's data, itself or through its type, or on all of them with `"always": true`. A rule on `robot` or
   `space` always runs.
2. Rules run once every value has been checked against its type, so they can rely on that.
3. A rule on a type runs on it in the space, and in each robot on the type as each instance has it.
4. **A function** in `functions` is called in expressions as `wiring.cables()`. The core passes the element the expression is
   about as the first argument, and the caller's after it.
5. `load("graph", "neighbors")` loads a function of a schema it builds on, and `load("cdrf", …)` the library of §3.1.

### 14.6 Which schemas a file is read with

A space names its schemas in `space.schemas`. The file names those only its robots use in its own `schemas`:

```json
{"cdrf": "5.0",
 "schemas": {"components": {"version": "1.0", "optional": true}},
 "space": {"schemas": {"graph": {"version": "1.0"}, "wiring": {"version": "1.0", "file": "schemas/wiring.json"}}, …}}
```

| Field | Value | Default | Meaning |
|---|---|---|---|
| `version` **req** | `"major.minor"` | — | the version the data is written for |
| `optional` | bool | `false` | a reader without this schema may read the rest |
| `file` | path in the files table (§4.2) | none | the definition, when the space brings its own; its Starlark file is listed too |

1. Data under a name that is not listed is refused, and so is a list that lacks what a listed schema builds on.
2. A definition reads a file written for the same major version and the same or a lower minor version. One file **must not** need
   two major versions of a schema.
3. A schema in the space **must not** build on one named only beside it. A schema beside the space **must not** put data on
   types or the space, nor declare kinds: that data would change the space without changing its hash.
4. A space **must not** define again a schema that comes with `cdrf`.
5. A schema that declares kinds or changes values **must not** be optional.
6. **The set.** A program reads a file against a set of schemas, by default all it has a definition of. Every required schema
   **must** be in the set, or the file is refused.
7. **What is missing is tracked per value.** An optional schema outside the set, and any that builds on it, is left unread. A
   value that depends on it is unavailable, and asking for one is an error that names the schema. All other values are
   what they would be with it. A rule or constraint that depends on it is not checked, and the reader **must** say so.
8. A schema's definition in the space's files decides what a space means, so it counts in the hash (§12).

### 14.7 Before there is a robot

A space is checked before any robot exists: every value on its types at the features' defaults, and the rules on them.
What depends on a robot (an end's or role's features, `x.robot()`) can't be known then. It waits, and is checked in each robot.
In a robot nothing waits any more: a value, rule or constraint that still needs one, because it reads the space's own types
(`x.space()`), is refused.

A program that builds robots and needs some fields beforehand **may** ask which of them wait. A strict one refuses to
start unless there are none; a lenient one builds, and drops a robot that then fails.

### 14.8 Named sets

A **named set** is a name for several schemas that come with `cdrf`, each at a version. A file writes it among its schemas and need not
name them one by one:

```json
"schemas": {"rigid_body_sim": {"version": "1.0"}, "symmetries": {"version": "1.0", "optional": true}}
```

| Set | Version | Holds |
|---|---|---|
| `kinematics` | 1.0 | `graph`, `frames`, `joints`, `joint_limits` |
| `rigid_body_sim` | 1.0 | those, and `shapes`, `visual`, `collision`, `mass`, `materials`, `contact`, `rigid_body`, `joint_dynamics`, `springs`, `drives`, `sensors`, `rigid_merging`, `solver` |

1. A named set means exactly what naming each of its schemas means. The space hash (§12) is the same either way.
2. Its entry has a `version` and nothing else. All its schemas are required. To make one optional, or to ask for a later minor version, name
   that schema too: its own entry counts.
3. Where two named sets hold the same schema, the later minor version counts. Two major versions are refused.
4. What a version of a named set holds never changes, since that would change the hash of files that name it. A set that gains a schema gets a
   new version, and the old one stays.
5. A named set holds all that its schemas build on. A schema **must not** have the name of a named set.
6. The set of §14.6 may be given by such a name too, and is then that named set in its latest version.

---

## 15. Importers

> **Format 4.0.** This page describes the format before it was split into schemas. The schema that replaces it is
> not written yet: see the table in the introduction.

An importer reads a simulator's robot file once and writes a document whose graph is that robot and whose space
holds only what the file shows. A person then edits the space; nothing reads a simulator file at runtime.

1. Every body (MJCF) or link (URDF) is one node type and one node, named after it; the root body or link is the graph's root. Every other
   body is one edge type and one edge, from its parent to it, through a port on the parent named after the child
   (`c_<child>`, MJCF) or the joint (`j_<joint>`, URDF).
2. A node's frame is its body's or link's frame. Its `in` port sits where its joints act, with no rotation, so the
   child's pose and joint axes are the file's.
3. Joints keep their order. The root's joints are its `anchor` (its default value, `source`); a free root has
   none, so it floats.
4. Every number is the one the file means after its own defaults: the MJCF importer compiles the file with MuJoCo and
   reads the compiled model, plus each geom's density from the file.
5. The importer reports what CDRF doesn't hold, and refuses what it can't build. Written back out by the same
   simulator's converter (MJCF with `keep_bodies`), an imported robot **must** move as the original.

### 15.1 MJCF

1. A geom that collides or has mass is a collision shape with its density (a stated `mass` becomes one); others are
   visual. Spheres, capsules, cylinders, boxes and ellipsoids are read; any other geom is refused.
2. When a body's shape densities don't give its compiled mass (an `<inertial>`, or a compiler rule), it states the
   compiled inertial instead.
3. Contact numbers become materials, one per distinct set (`friction`, `margin`, `mujoco.condim`, `solimp`, `solref`,
   `priority`); the commonest is `settings.material`. Unless every geom has `contype` and `conaffinity` 1, each
   distinct pair becomes a collision group that lists the groups MuJoCo lets it touch, and `world` when bit 0 is in
   either.
4. Actuators on joints become drives on the child's node type, named after the joint: `motor` a `torque` drive
   (`gear`), `position` and `velocity` servos with their gains. `ctrlrange` is `action_range`; `forcerange`, else the
   joint's `actuatorfrcrange`, is `effort`.
5. Joint limit settings that aren't MuJoCo's defaults become the joint's `mujoco`; the integrator becomes
   `settings.mujoco.integrator`. Touch sensors become site sensors; other sites are kept as sites.
6. Reported: a joint's `ref`, other sensors, tendons, equality constraints, keyframes and scene settings (timestep,
   solver, gravity, fluid). Refused: several bodies on the world, a free joint below the root, joints of one body at
   different points.

### 15.2 URDF

1. Collision and visual geometries keep their kind; a mesh is listed in `assets` by its path relative to the file. A
   `package://` or URL mesh is refused.
2. A link's `<inertial>` is its body's inertial; a link with collision shapes and none is massless.
3. A joint with a `<transmission>` is driven: a `torque` drive with its `mechanicalReduction` as `gear` and its limit's
   `effort` and `velocity`. Without one it is passive, and those limits are reported.
4. A `<mimic>` is a coupling: the mimicked joint leads, `multiplier` is `ratio`, `offset` is `offset`.
5. Gazebo's per-link `mu1` becomes the link's friction, and `kp` and `kd` its contact.
6. A `world` root link's joint is the anchor. A floating or planar joint is refused.

---

## 16. What Starlark reads

A schema's rules and functions (§14.5) are Starlark functions. Each gets one argument from the core, called `x` here:
the element, robot or space it is about. `x` has the same members whatever it stands for.

| Member | Gives |
|---|---|
| `x.id` | the element's id; the type's name; the robot's name; the space's name |
| `x.section` | the section it is in, such as `"nodes"` or `"node_types"`; `"robot"` or `"space"` for those two |
| `x.type()` | the type of an instance, **as this instance has it**: its fields are worked out with the instance's own features and values. `None` for anything but an instance |
| `x.robot()` | the robot `x` is in; a robot gives itself |
| `x.space()` | the space |
| `x.feature(name)` | the value of a feature (§3.3) |
| `x.parameter(name)` | the value of a parameter (§5) in this robot, or its default outside one |
| `x.field("schema.field")` | the value of a schema's field (below) |
| `x.elements(section)` | a robot's instances or a space's types in one section, as a list of `x`: instances in file order, types by name. `x.elements(section, types=[…])` keeps those whose type matches a pattern (§3.4) |
| `x.element(section, id)` | one of them. On any element: the one that a pointer in its data means (rule 2) |

1. **Values read as written, worked out.** A number, string or bool is itself; an expression is its result; a list is a
   list; a class or a map is a dictionary, a map's entries in order of name, with `None` for an optional entry of a class that was left out.
2. **A pointer reads as the id it holds.** `x.robot().element("nodes", end["node"])` follows it, and so does
   `x.element("nodes", end["node"])`. In a robot, either gives a type of a kind without instances, such as a material, with that robot's
   parameters. Through `x.space()` it has their defaults.
3. `x.field` on an instance reads the instance's own field, else the field of its type, as `x.type().field` would. Where
   a schema gives both a field of that name, `x.type()` reaches the type's.
4. **A missing value fails**, unless a fallback is given: `x.field("mass.com", default=[0, 0, 0])`. A value is missing when
   the element has no data for that schema, or leaves out an optional field. `x.feature` takes `default` in the same way.
5. **What needs a robot waits for one.** Outside a robot, `x.robot()`, and any value that depends on it, is not known
   yet. A rule or expression that asks for it is not checked on the type; it is checked in each robot. One that still can't be
   worked out there is refused (§14.7).
6. **A schema reads what it builds on.** In a schema's Starlark file, the first argument of `field`, `elements` and `element`
   **must** be written out as a string, and **must** name a field or section of that schema or of one in its `builds_on`. So
   that this can be checked, `getattr` is refused, and those three are always called where they are named. The same holds for
   `load("schema", "function")`, which loads another schema's function; `load("cdrf", …)` is always allowed.
7. Everything is read-only, and values are worked out when they are asked for. A value that depends on itself is refused.

```python
def port_once(x):
    """No port takes two edges."""
    problems, used = [], {}
    for edge in x.elements("edges"):
        for end in edge.field("graph.ends").values():
            port = end["node"] + "." + end["port"]
            if port in used:
                problems.append("port " + port + " is used by two edges: " + used[port] + " and " + edge.id)
            used[port] = edge.id
    return problems
```

**Stability.** This page is what every schema's code relies on. A later version **may** add a member or an optional
argument. It **must not** remove one or change what one gives without a new major version of the format.

---

## 17. Components

`components` is a standard schema (§14), version 1.0. It builds on `graph` only. On a robot:

| Field | Value | Default | Meaning |
|---|---|---|---|
| `components.parts` | name → list of parts | `{}` | the parts of each component |
| `components.parts.*.*.node` **req** | node id | — | one part |

```json
"components": {"parts": {"left_leg": [{"node": "l0"}, {"node": "l1"}, {"node": "f0"}],
                         "right_leg": [{"node": "r0"}, {"node": "f1"}]}}
```

1. A part is listed once in a component. It may be in several components, or in none.
2. The parts of a component need not be joined to each other, and a component may be empty.
3. Its data is on robots only, so it is not in the space hash. A file normally names it beside the space, as optional:
   nothing else in a robot depends on it.

---

## 18. Frames

`frames` is a standard schema (§14), version 1.0. It builds on `graph` only. The core has no geometry, so the types that
other schemas use for positions and rotations are defined here.

A **frame** is a place and an orientation. Three sorts matter:

- the **node frame**: each node's own;
- the **join frame**: each edge's own, in which both of its ports sit;
- the **world frame**: the robot's. Where the world frame itself is put, in a simulator or a room, is not part of CDRF.

### 18.1 Geometric types

| Type | Value | Meaning |
|---|---|---|
| `frames.Point` | 3 numbers, m | a position |
| `frames.Direction` | 3 numbers | a direction, of length 1 within 1e-6 |
| `frames.Pose` | the object below | a frame, given in another frame |

A **pose** has:

| Field | Value | Default | Meaning |
|---|---|---|---|
| `xyz` | point | `[0, 0, 0]` | the frame's origin |
| `rpy` | 3 numbers, rad | `[0, 0, 0]` | its turns about the fixed x, y and z axes, in that order (URDF): `R = Rz(yaw)·Ry(pitch)·Rx(roll)` |

1. A pose of frame A given *in* frame B takes a point's coordinates `p` in A to `R·p + xyz` in B.
2. `{}` is the pose of a frame that coincides with the one it is given in.
3. A direction that is not of length 1 is refused, not scaled. A program may rely on its length.
4. `rpy` is the one way to write a rotation. A quaternion is refused. (Format 4.0 also took `quat`, as `[x, y, z, w]`; the
   sections still on it show that.)

### 18.2 Ports, joins and anchors

On a node type:

| Field | Value | Default | Meaning |
|---|---|---|---|
| `frames.ports` | port name → pose | `{}` | each port, in the node frame |
| `frames.anchor` | pose | none: not held | where the node is held to the world: its node frame, in the world frame. Settable (§3.5) |

On a node of a robot:

| Field | Value | Default | Meaning |
|---|---|---|---|
| `frames.root` | bool | `false` | its piece of the robot is laid out from this node (§18.3) |

On an edge type:

| Field | Value | Default | Meaning |
|---|---|---|---|
| `frames.ends` | end name → pose | `{}` | the port at each end, in the join frame |

```json
"Knee": {"graph": {"ports": {"in": {"type": "knee_in"}, "out": {"type": "knee_out"}}},
         "frames": {"ports": {"in": {}, "out": {"xyz": ["${length}", 0, 0]}}}},
"bent": {"graph": {"ends": {"upper": {"port_type": ["knee_out"]}, "lower": {"port_type": ["knee_in"]}}},
         "frames": {"ends": {"lower": {"rpy": [0, "${pi/6}", 0]}}}},
"torso": {"type": "Torso", "frames": {"root": true, "anchor": {"xyz": [0, 0, 0.5]}}}
```

1. In a space that names `frames`, every port of every node type **must** have a pose, `{}` included, so that a
   forgotten one is found. A type with a pose that waits for a robot (§14.7) is checked there.
2. An end that is left out has its port on the join frame. With both left out, the two ports coincide, axes and all.
3. Neither end comes first. The two poses say how the ports sit *at rest*: with every joint, if a schema gives the edge any,
   at zero. How a joint moves them is that schema's to say: `joints` (§26) in the standard ones.
4. Any node **may** have an anchor, and any number of them. A node's own comes before its type's. A node of a type with an
   anchor can't be let go again, so an anchor that some robots do without goes on their nodes.
5. An anchor says where a node is held, and no more. Unless another schema gives it joints to the world, as `joints` does (§26), it can't move.
6. The type of `frames.ends` is `frames.Ends`. A schema that turns a join at rest, as a joint's offset does, changes that
   type (§14.4). It then works for an end with no pose written, but not for an edge type without `frames` data.

### 18.3 Roots

A robot is laid out from its **roots**, one for each separate piece. The file says which they are; nothing is assumed:

1. In every separate piece of a robot, exactly one node **must** have `"root": true`. A piece with none or with more than
   one is refused. An anchor makes no node a root, and a root needs no anchor.
2. An anchored root is at its anchor. A root that is not anchored is at the world's origin, unturned: a robot does not say where a
   loose piece starts.
3. From each root the edges are followed breadth first, in the order of `edges`, from either end. The edges used make a tree;
   an edge left over closes a loop.
4. The roots come in the order of `nodes`, each before what is reached from it.

The choice of root changes no node's place relative to the others in its piece, unless a loop does not close at rest.
A piece whose root is not anchored starts at the world's origin even if another of its nodes is anchored (§18.4, rule 2).

### 18.4 The layout

On a robot, worked out and never written (§14.4):

| Field | Value | Meaning |
|---|---|---|
| `frames.layout` | list, in the order of §18.3 | every node once, each after the one it was reached from |
| `frames.layout.*.node` | node id | the node |
| `frames.layout.*.parent` | node id | the node it was reached from; none for a root |
| `frames.layout.*.edge` | edge id | the edge it was reached by; none for a root |
| `frames.layout.*.position` | 3 numbers, m | its node frame's origin in the world |
| `frames.layout.*.rotation` | 3 rows of 3 numbers | its rotation in the world: `rotation·p + position` is the point `p` in the world |

1. It is the robot at rest, with every joint at zero.
2. It does not check that a loop closes, nor that an anchor of a node that is not a root is where that node ends up. Either may be meant:
   joints can make up the difference.
3. It is worked out from poses as other schemas have changed them, and is not itself changed (§14.4).

### 18.5 Functions

Expressions and constraints call these as `frames.<name>(…)`. All of them need a robot.

| Function | Gives |
|---|---|
| `roots()` | the roots, in the order of `nodes`, each as §16 describes |
| `parent(id)` | the node that one was reached from; `None` for a root |
| `children(id)` | the nodes reached from it |
| `subtree(id)` | the node and all that hangs from it |
| `depth()`, `depth(id)` | the number of edges from a node to its root; without an id, the most of any node |
| `position(id, point=[0, 0, 0])` | where a point given in a node's frame is in the world, at rest |

```json
{"expr": "len(frames.roots()) == 2", "description": "two fingers, not joined to each other"}
```

A pose that reads one of these depends on itself, and is refused. Each call reads the whole layout, so a constraint that calls
one for every node of a robot with hundreds of them may meet the reader's time limit (§3.1).

---

## 19. Shapes

`shapes` is a standard schema (§14), version 1.0. It builds on `graph` and `frames`. It says what a part's geometry is, and
nothing of what it is for: a shape on its own is neither drawn, nor collides, nor weighs anything.

### 19.1 Fields

On a node type:

| Field | Value | Default | Meaning |
|---|---|---|---|
| `shapes.geometry` | name → shape | `{}` | the part's shapes |
| `shapes.geometry.*.pose` | pose (§18.1) | `{}` | the shape's frame, in the node frame |
| `shapes.geometry.*.`*kind* **req** | one of §19.2 | — | what shape it is |

```json
"Knee": {"shapes": {"geometry": {"link": {
  "pose": {"xyz": ["${length/2}", 0, 0], "rpy": [0, "${pi/2}", 0]},
  "capsule": {"radius": "${knee_radius}", "length": "${length}"}}}},
  "visual": {"shapes": {"link": {"color": [0.8, 0.3, 0.2, 1]}}},
  "collision": {"shapes": {"link": {}}}}
```

1. A shape has exactly one kind.
2. A shape is stated once, however many schemas use it. When what is drawn differs from what collides, they are two
   shapes.
3. The type of a shape is `shapes.Shape`, for other schemas to use. They point at a part's shapes with
   `item<shapes.shape>` (§14.3).

### 19.2 Kinds

Each is given in the shape's own frame:

| Kind | Fields, all **req** but `scale` | Meaning |
|---|---|---|
| `box` | `size` | full lengths along x, y and z; centred |
| `sphere` | `radius` | centred |
| `cylinder` | `radius`, `length` | axis along z; centred |
| `capsule` | `radius`, `length` | axis along z; centred; `length` leaves out the two round caps |
| `ellipsoid` | `radii` | half lengths along x, y and z; centred |
| `mesh` | `file`, `scale` | a triangle mesh |

1. Lengths are in metres, and **must** be more than 0.
2. A mesh's `file` is a path in the space's files table (§4.2). Its unit is the metre.
3. A mesh's `scale` has three numbers, along the mesh's own axes, applied before the shape's `pose`. It is `[1, 1, 1]` by
   default. None is 0, and a negative one mirrors the mesh. (Format 4.0 had one scale for a whole body, along the node's axes.)

---

## 20. Visual

`visual` is a standard schema (§14), version 1.0. It builds on `graph` and `shapes`. On a node type:

| Field | Value | Default | Meaning |
|---|---|---|---|
| `visual.shapes` | shape name (§19) → look | `{}` | the shapes that are drawn |
| `visual.shapes.*.color` | 4 numbers in 0 … 1 | the program's choice | red, green, blue and opacity |
| `visual.shapes.*.texture` | path in the files table (§4.2) | none | an image on its surface |

```json
"visual": {"shapes": {"link": {"color": [0.8, 0.3, 0.2, 1]}}}
```

1. A node type with `visual` data draws the shapes it lists and no others, so `{}` draws nothing.
2. A node type without it says nothing of how it looks. A program that draws it **may** show the shapes that collide
   (§21), if there are any.

---

## 21. Collision

`collision` is a standard schema (§14), version 1.0. It builds on `graph` and `shapes`. It says what can touch what. What happens
when they do is said by `contact` (§24).

### 21.1 Shapes that collide

On a node type:

| Field | Value | Default | Meaning |
|---|---|---|---|
| `collision.shapes` | shape name (§19) → collider | `{}` | the shapes that collide |
| `collision.shapes.*.group` | text | `"default"` | the group it is in (§21.2) |
| `collision.shapes.*.convex` | `hull`, `decompose`, `exact` | `"hull"` | a mesh only: collide its convex hull, convex pieces that make it up, or the mesh as it is |

A program that can't do what `convex` asks **must** say so.

### 21.2 What is left out

| Field | On | Value | Default | Meaning |
|---|---|---|---|---|
| `collision.collide` | an edge type | bool | `false` | whether the two nodes it joins collide with each other |
| `collision.exclude` | the space | list of `{"node_types": [patterns, patterns]}` (§3.4) | `[]` | no node of the first collides with one of the second |
| `collision.groups` | the space | name → `{"collides_with": [group, …]}` | `{}` | groups of shapes, and the groups each collides with |
| `collision.exclude` | a robot | list of `{"nodes": [node id, node id]}` | `[]` | these two nodes don't collide with each other |

```json
"space": {"collision": {"exclude": [{"node_types": [["Palm"], ["re:Finger/.*"]]}]}, …},
"robots": {"hand": {"collision": {"exclude": [{"nodes": ["tip_1", "motor_5"]}]}, …}}
```

1. `collides_with` lists groups of the space, `default` and `world`; it is required. `world` is everything outside the robot.
2. `default` and `world` are always there, and **must not** be defined. `default` collides with everything.
3. A robot's own `exclude` is not in the space hash: robots of one space may differ in it.

### 21.3 Pairs of nodes

Two different nodes of a robot can collide when all of these hold:

1. each has at least one shape that collides;
2. no edge joins them, except of a type with `collide: true`;
3. no `exclude`, of the space or of the robot, has the pair, in either order;
4. some shape of one and some shape of the other are in groups that collide: one of the two groups is `default`, or either lists the other.

Two shapes collide when their nodes can, and their groups do. The shapes of one node never collide with each other. So any set of pairs of
nodes that are not joined can be asked for, by leaving the others out in the robot's `exclude`.

---

## 22. Mass

`mass` is a standard schema (§14), version 1.0. It builds on `graph` and `frames`. On a node type:

| Field | Value | Default | Meaning |
|---|---|---|---|
| `mass.total` **req** | ≥ 0, kg | — | the part's mass |
| `mass.com` | point (§18.1) | `[0, 0, 0]` | its centre of mass, in the node frame |
| `mass.inertia` | `ixx`, `iyy`, `izz` **req**; `ixy`, `ixz`, `iyz`, default `0`; kg·m² | none: a point mass | its inertia about the centre of mass, along the node's axes |

```json
"mass": {"total": 0.023, "com": [0, 0, 0.015], "inertia": {"ixx": 3.5e-6, "iyy": 3.5e-6, "izz": 2e-6}}
```

1. `ixy`, `ixz` and `iyz` are the entries of the inertia matrix, signs included.
2. An inertia that no real body has is refused: no principal moment may be more than the other two together. A part in
   100,000 of the mean of the three is allowed for rounding.
3. A part whose size varies states its mass in expressions. (Format 4.0's `scaling` is gone.) Or it states none, and `rigid_body`
   works one out from its shapes (§25).
4. A node type without `mass` data doesn't state a mass, which is not the same as having none.

---

## 23. Materials

`materials` is a standard schema (§14), version 1.0. It builds on `graph` and `shapes`. It declares a kind, `material`, with a section of types
in the space, `material_types`, and no instances.

| Field | On | Value | Default | Meaning |
|---|---|---|---|---|
| `materials.density` | a material | ≥ 0, kg/m³ | none: not known | mass per volume |
| `materials.shapes` | a node type | shape name (§19) → `{"material": name}` | `{}` | what each shape is made of |

```json
"material_types": {"plastic": {"materials": {"density": 1000}}},
"node_types": {"Knee": {"materials": {"shapes": {"link": {"material": "plastic"}}}}}
```

1. Other schemas put data on materials under their own names, as `contact` does (§24).
2. An expression on a material reads the space's parameters, and in a robot that robot's values of them. Every material is
   checked in every robot, used there or not.
3. A shape has at most one material. One without says nothing of what it is made of.
4. A schema that declares a kind can't be optional (§14.6).

---

## 24. Contact

`contact` is a standard schema (§14), version 1.0. It builds on `graph`, `shapes` and `materials`. Which shapes can touch is said by
`collision` (§21).

### 24.1 Surfaces

| Field | On | Value | Default | Meaning |
|---|---|---|---|---|
| `contact.surface` | a material (§23) | surface | `{}` | how shapes of it touch |
| `contact.shapes` | a node type | shape name (§19) → surface | `{}` | what one shape has instead |

A **surface** has:

| Field | Value | Default | Meaning |
|---|---|---|---|
| `friction.static` | ≥ 0 | not stated * | coefficient before it slips |
| `friction.dynamic` | ≥ 0 | not stated | coefficient while it slips |
| `friction.torsional` | ≥ 0, m | not stated | resistance to spinning on the spot |
| `friction.rolling` | ≥ 0, m | not stated | resistance to rolling |
| `restitution` | 0 … 1 | not stated | bounce |
| `stiffness` | ≥ 0, N/m | not stated | spring of a soft contact |
| `damping` | ≥ 0, N·s/m | not stated | damper of a soft contact |
| `margin` | ≥ 0, m | not stated | distance at which contact starts |

\* What is not stated takes the simulator's own value, or its converter's, which the converter **must** report (§11.4).

```json
"material_types": {"plastic": {"contact": {"surface": {"friction": {"static": 1, "dynamic": 1}, "restitution": 0}}}},
"node_types": {"Foot/Flat": {"contact": {"shapes": {"sole": {"friction": {"static": 1.5, "dynamic": 1.2}}}}}}
```

1. How the surfaces of two shapes that touch combine is up to the simulator.
2. There are no settings here for one simulator only. (Format 4.0 had `mujoco` and `vsim`.)

### 24.2 The surface of a shape

On a node type, worked out and never written (§14.4):

| Field | Value | Meaning |
|---|---|---|
| `contact.surfaces` | shape name → surface | each shape with a material or a surface of its own |

Each of `friction`, `restitution`, `stiffness`, `damping` and `margin` is the shape's own where it states one, else its material's.
`friction` is taken whole: a shape that states only `dynamic` drops the material's other coefficients.

---

## 25. Rigid body

`rigid_body` is a standard schema (§14), version 1.0. It builds on `graph`, `shapes`, `visual`, `collision`, `mass` and `materials`.

### 25.1 Fields

On a node type:

| Field | Value | Default | Meaning |
|---|---|---|---|
| `rigid_body.density` | ≥ 0, kg/m³ | its materials' densities | the density of the whole body |
| `rigid_body.solid` | `collision`, `visual` | `"collision"` | which shapes are filled to work out a mass: those that collide or those that are drawn |

```json
"Foot/Flat": {"shapes": {…}, "collision": {"shapes": {"sole": {}}}, "materials": {…}, "rigid_body": {}},
"Bracket": {"shapes": {…}, "visual": {"shapes": {"cad": {}}}, "rigid_body": {"density": 1059, "solid": "visual"}}
```

A node type with `rigid_body` data, `{}` included, is a rigid body, and **must** have a mass of more than 0, stated or worked out. One
without it need not, even if it has shapes: a file for kinematics alone needs no masses.

### 25.2 Mass

On a node type, worked out and never written (§14.4):

| Field | Value | Meaning |
|---|---|---|
| `rigid_body.inertial.mass` | kg | the body's mass |
| `rigid_body.inertial.com` | 3 numbers, m | its centre of mass, in the node frame |
| `rigid_body.inertial.inertia` | 3 rows of 3 numbers, kg·m² | its inertia about the centre of mass, along the node's axes |

1. With `mass` data (§22), it is what that states, and `density` and `solid` do nothing.
2. Without, it is the sum over the shapes `solid` picks, each filled evenly. Where two overlap, both count.
3. A shape's density is `rigid_body.density`, else its material's. A shape with neither is refused. (Format 4.0 took it to
   weigh nothing.)
4. A mesh that collides as its `hull` (§21.1) is filled as its hull. Any other is filled as it is, and **must** be closed, with
   its triangles facing outward. A closed piece inside out is taken away, as a cavity is.

---

## 26. Joints

`joints` is a standard schema (§14), version 1.0. It builds on `graph` and `frames`. An edge type without its data is
rigid. What else can be said of a joint is in schemas of its own: limits (§27), damping and friction (§28), springs (§29), drives (§30).

### 26.1 Fields

On an edge type, for the joints of the join; and on a node type, for those between the world and a node that is anchored (§18.2):

| Field | Value | Default | Meaning |
|---|---|---|---|
| `joints.joints` | name → joint | `{}` | the joints, each by a name of its own on this type |
| `joints.joints.*.type` **req** | `revolute`, `prismatic` | — | turns about its axis, or slides along it |
| `joints.joints.*.axis` **req** | direction (§18.1) | — | its axis, through the origin of the join frame and given in it; on a node type, of the anchor's frame |
| `joints.order` | list of joint names | `[]` | the joints in series, the first being nearest the end that is held, or the world. With two or more it **must** list each once |
| `joints.moves` **req** | end name; edge types only | — | the end that a positive value moves, with the other held still |
| `joints.zero_offset` | joint name → rad or m; edge types only | `{}`: 0 for each | how far a joint has moved, from the pose the ends are written in, when it reads 0 |
| `joints.initial` | joint name → rad or m | `{}`: 0 for each, or as near as its limits allow (§27) | where a simulation starts, as the joint reads. Settable (§3.5) |

```json
"knee_knee": {
  "graph": {"ends": {"upper": {"port_type": ["knee_out"]}, "lower": {"port_type": ["knee_in"]}}},
  "joints": {"joints": {"hinge": {"type": "revolute", "axis": [0, 1, 0]}}, "moves": "lower"}
}
```

1. **Neither end is the parent.** `moves` fixes only the sign: turning `lower` by +0.1 about the axis is turning `upper` by −0.1 about it.
   Which node is the root (§18.3) changes neither the sign nor the value.
2. A revolute joint turns by the right-hand rule. Whether it can turn without end is said by its limits (§27).
3. A node type's joints are there only while a node has an anchor. Without one the node is loose, and they do nothing. They have no
   zero offset: the anchor is where the node is at rest.
4. A ball joint can't be written yet. A universal joint is two revolute joints in series.
5. An `initial` that a robot gives takes the place of the whole map of its type (§3.5), so for joints in series it states each.

### 26.2 Motion

Let `E_held` and `E_moved` be the poses of the two ends as `frames.ends` gives them **in the file**, and let joints 1 to n be in
order, reading `q` with zero offsets `o`. The moved end's port, in the frame of the held end's port, is

```
E_held⁻¹ · J₁(q₁ + o₁) · … · Jₙ(qₙ + oₙ) · E_moved
```

where `J(v)` turns by `v` about the joint's axis or slides by `v` along it. Each axis is therefore carried along by the joints before it.
For a node held to the world, its frame in the world is `A · J₁(q₁) · … · Jₙ(qₙ)`, with `A` its anchor.

1. **At rest** means that every joint reads 0. `joints` changes `frames.Ends` (§14.4), so that `frames.ends`, `frames.layout` and all that
   reads them have the moved end where it is at rest, `J₁(o₁) · … · Jₙ(oₙ) · E_moved`.
2. An edge type with a zero offset therefore **must** have `frames` data, `"frames": {}` being enough.
3. A schema that changes values is always required (§14.6), so a file can't mark `joints` optional.

### 26.3 Functions

Expressions and constraints call `joints.all()`, or `joints.all(type="revolute")`; a type there is not is refused. It needs a robot, and gives a list of dictionaries with
`edge`, `node`, `joint` and `type`: the edges' joints in the order of `edges`, then those of anchored nodes. One of `edge` and `node` is `None`.

```json
{"expr": "len(joints.all()) <= 12", "description": "at most twelve joints"}
```

---

## 27. Joint limits

`joint_limits` is a standard schema (§14), version 1.0. It builds on `joints`, and on the `graph` whose types it is put on. It needs no drive: the limits are the joint's.

On an edge type or a node type:

| Field | Value | Default | Meaning |
|---|---|---|---|
| `joint_limits.stops` | joint name → `[lowest, highest]`, rad or m | `{}`: none | mechanical stops, measured from the pose the ends are written in |
| `joint_limits.range` | joint name → `[lowest, highest]`, rad or m | `{}`: any value | the values the joint may take, as it reads. Settable (§3.5) |
| `joint_limits.effort` | joint name → ≥ 0, N·m or N | `{}`: unlimited | the most torque or force that may drive the joint, either way |
| `joint_limits.velocity` | joint name → ≥ 0, rad/s or m/s | `{}`: unlimited | its highest speed, either way |
| `joint_limits.limits` | joint name → `[lowest, highest]`, rad or m | worked out | stops and range together, as the joint reads |

```json
"joint_limits": {"stops": {"hinge": [-1.5, 1.5]}, "effort": {"hinge": 3.4}, "velocity": {"hinge": 6.81}}
```

1. **Stops and range.** A joint's zero offset `o` (§26.1) turns the robot's zero, not its parts. So stops stay where they are on the parts and
   read `[lowest − o, highest − o]`, while a range is in the joint's own reading and does not depend on `o`. A joint that hits
   something has stops; a joint that could turn on, but is kept to a window by its controller, has only a range.
2. `limits` holds each joint with either: the values that both allow. A joint that isn't in it has no limit, and a revolute one then turns
   without end. This is the field to read for a joint's limits.
3. Stops and range that share no value are refused, and so is a pair whose first number is the higher.
4. An `initial` (§26.1) outside the joint's limits is refused, whether the robot or the type states it. A joint with none starts at 0, or where 0 is not
   allowed, at the nearest value that is.
5. **A robot's own range** is written on its edge or node. It takes the place of the type's whole `range` map (§3.5), so for joints
   in series it states each. The type's stops still hold. Nothing checks that it is tighter than the type's range.
6. Effort is measured at the joint, after any gear. It holds for whatever drives the joint, and is worth stating for a joint nothing drives.

```json
"e1": {"type": "knee_knee", "graph": {"ends": {…}}, "joint_limits": {"range": {"hinge": [-0.4, 1.1]}}}
```

---

## 28. Joint dynamics

`joint_dynamics` is a standard schema (§14), version 1.0. It builds on `joints`, and on the `graph` whose types it is put on. On an edge type or a node type:

| Field | Value | Default | Meaning |
|---|---|---|---|
| `joint_dynamics.damping` | joint name → ≥ 0, N·m·s/rad or N·s/m | `{}`: 0 for each | resistance in proportion to speed |
| `joint_dynamics.friction` | joint name → ≥ 0, N·m or N | `{}`: 0 for each | dry friction: resistance of the same size at any speed |
| `joint_dynamics.armature` | joint name → ≥ 0, kg·m² or kg | `{}`: 0 for each | inertia of what turns with the joint inside its drive, as felt at the joint |

```json
"joint_dynamics": {"damping": {"hinge": 0.137}, "armature": {"hinge": 0.0001}}
```

---

## 29. Springs

`springs` is a standard schema (§14), version 1.0. It builds on `joints`, and on the `graph` whose types it is put on. On an edge type or a node type:

| Field | Value | Default | Meaning |
|---|---|---|---|
| `springs.joints` | joint name → spring | `{}`: none | the joints with a spring |
| `springs.joints.*.stiffness` **req** | ≥ 0, N·m/rad or N/m | — | torque or force for each unit from `rest` |
| `springs.joints.*.rest` | rad or m | `0` | the value it pulls towards, as the joint reads |

```json
"springs": {"joints": {"hinge": {"stiffness": 0.2, "rest": 0.1}}}
```

1. A spring's damper is the joint's `damping` (§28).
2. `rest` is in the joint's own reading, so a zero offset (§26.1) moves it along.

---

## 30. Drives

`drives` is a standard schema (§14), version 1.0. It builds on `joints`, and on the `graph` whose types it is put on. On an edge type, for the joints of the join, or a node type, for those
to the world:

| Field | Value | Default | Meaning |
|---|---|---|---|
| `drives.drives` | name → drive | `{}` | the drives |
| `drives.drives.*.joint` **req** | joint name, on the same type | — | the joint it drives |
| `drives.drives.*.end` | end name; edge types only | not stated | the end whose part it is mounted in |
| `drives.drives.*.control` | `torque`, `position`, `velocity` | not stated | what an action asks for |
| `drives.drives.*.gear` | number | `1` | torque or force at the joint for an action of 1, under `torque` control |
| `drives.drives.*.action_range` | `[lowest, highest]` | unlimited | an action is clipped to it |
| `drives.drives.*.time_constant` | ≥ 0, s | `0` | lag of the first order from action to torque or force |
| `drives.drives.*.gains` | `kp`, `ki`, `kd`, each ≥ 0 | not stated | for `position` and `velocity` control, where the action is the target |

```json
"drives": {"drives": {"motor": {"joint": "hinge", "end": "upper", "control": "torque", "gear": 0.93, "action_range": [-1, 1]}}}
```

1. A joint that no drive points at is passive.
2. Two drives **must not** point at one joint.
3. A drive has no axis, limits or damping of its own: they are the joint's (§26–28). Its torque or force is held to `joint_limits.effort`.
4. `control` left out says that the joint is driven, and not how. A program that needs to know **must** ask for it, not guess.
5. `gains` need `position` or `velocity` control. A target is in the joint's own reading.
6. `end` changes nothing in how the joint moves. It is for what depends on where the motor is.

Expressions and constraints call `drives.all()`, or `drives.all(control="torque")`; a control there is not is refused. It needs a robot, and gives a list of dictionaries with
`edge`, `node`, `drive`, `joint` and `control`, in the order of `joints.all()` (§26.3).

```json
{"expr": "len(drives.all()) <= 8", "description": "at most eight motors"}
```

---

## 31. Sensors

`sensors` is a standard schema (§14), version 1.0. It builds on `frames`, and on the `graph` whose node types it is put on. On a node type:

| Field | Value | Default | Meaning |
|---|---|---|---|
| `sensors.sensors` | name → sensor | `{}` | the sensors |
| `sensors.sensors.*.kind` **req** | below | — | what it reads |
| `sensors.sensors.*.pose` | pose (§18.1) | `{}` | the sensor's frame, in the node frame |
| `sensors.sensors.*.noise` | ≥ 0 | `0` | standard deviation of the Gaussian noise added to each reading, in the reading's unit |
| `sensors.sensors.*.camera.fov` **req** | ≥ 0, rad | — | field of view, up and down |
| `sensors.sensors.*.camera.resolution` **req** | 2 integers ≥ 1 | — | width and height, in pixels |
| `sensors.sensors.*.max_range` | ≥ 0, m | unlimited | the furthest a rangefinder reads |

| `kind` | Reads |
|---|---|
| `force`, `torque` | the load that the node passes on towards the root of its piece (§18.3), in the sensor's frame |
| `imu` | acceleration and turning speed |
| `touch` | the normal force on the node's shapes near the sensor |
| `camera` | an image, looking along the sensor's +x |
| `rangefinder` | the distance along +x |
| `magnetometer` | the magnetic field |
| `velocimeter` | the linear velocity of the sensor's frame |
| `frame` | the pose of the sensor's frame |

```json
"sensors": {"sensors": {"tip": {"kind": "force", "pose": {"xyz": ["${length}", 0, 0]}}}}
```

1. A sensor has `camera` when its kind is `camera`, and only then. Only a `rangefinder` **may** have `max_range`.
2. A joint's position, speed and effort can always be observed, and need no sensor.

---

## 32. Limit sweep

`limit_sweep` is a standard schema (§14), version 1.0. It builds on `joint_limits`, and on the `graph` whose edges it is put on. On an edge:

| Field | Value | Default | Meaning |
|---|---|---|---|
| `limit_sweep.swept_step` | ≥ 0, rad or m | not stated | how far the joint was moved between two checks for touching parts |
| `limit_sweep.swept_accuracy` | ≥ 0, rad or m | not stated | how closely the value where parts touch was then found |

```json
"e1": {"type": "knee_knee", "graph": {"ends": {…}},
       "joint_limits": {"range": {"hinge": [-0.4, 1.1]}}, "limit_sweep": {"swept_step": 0.01, "swept_accuracy": 0.0005}}
```

1. The limits themselves are the edge's `joint_limits.range` (§27). An edge without `limit_sweep` data was not swept.
2. For a join with several joints, both numbers hold for every one of them.
3. Its data is on robots only, so it is not in the space hash. A file normally names it beside the space, as optional: no other
   value depends on it.

---

## 33. Symmetries

`symmetries` is a standard schema (§14), version 1.0. It builds on `graph` and `frames`. A part has a **symmetry** when some turn
leaves it the same: the same shape and mass, with a port wherever there was one. The author says so; only the ports are
checked (§33.2).

### 33.1 Fields

On a node type:

| Field | Value | Default | Meaning |
|---|---|---|---|
| `symmetries.turns` | list | `[]` | the part is the same after one `order`-th of a full turn about an axis |
| `symmetries.turns.*.axis` **req** | direction | — | the axis, in the node frame |
| `symmetries.turns.*.through` | point | `[0, 0, 0]` | a point the axis passes through, in the node frame |
| `symmetries.turns.*.order` **req** | integer ≥ 2 | — | how many times the part looks the same in a full turn |
| `symmetries.round` | list | `[]` | the part is the same after *any* turn about an axis |
| `symmetries.round.*.axis` **req** | direction | — | the axis, in the node frame |
| `symmetries.round.*.through` | point | `[0, 0, 0]` | a point the axis passes through, in the node frame |

```json
"Plate": {"symmetries": {"turns": [{"axis": [0, 0, 1], "through": [0.01, 0.01, 0], "order": 4}]}},
"Rod": {"symmetries": {"round": [{"axis": [0, 0, 1]}],
                       "turns": [{"axis": [1, 0, 0], "through": [0, 0, "${length/2}"], "order": 2}]}}
```

The plate is square. The rod is round, and its two ends are alike.

1. A part with none of this data, or with both lists empty, is not said to have no symmetry. A program treats it as having none.
2. A mirror image is not a symmetry here: no motion turns a part into its mirror image.
3. Nothing else reads this data. It changes no pose, and leaving a symmetry out makes no file wrong: a search then only
   does more work. So a file normally marks this schema as optional.

### 33.2 The motions they make

A part's **symmetry group** is every motion made by doing its turns one after another, in any order and any number of times.
A file states a few turns, and the group follows from them:

| Written | Group |
|---|---|
| nothing | the motion that moves nothing |
| turns about one axis | the turns by every multiple of 1/n, with n the least common multiple of their orders |
| turns about several axes | a finite number of motions. A plate of order 4 that may be turned over (order 2, across the first axis) has 8, a cube 24 |
| one round axis | every turn about it |
| one round axis, and turns of order 2 across it | every turn about it, and each of them after turning the part over |
| two or more round axes | every turn about the point where they cross: a ball |

1. When there is more than one axis, all of them **must** cross in one point.
2. The turns **must** fit together, making a finite number of motions unless an axis is round. Two axes of order 3 at 45° do not: their
   turns never come back to the start.
3. With exactly one round axis, every other axis **must** be at a right angle to it and have order 2.
4. Every turn **must** take each port to the place of a port of the same type (`graph.ports.*.type`). A port of
   a part with a round axis is on that axis.
5. **What is not checked is the author's to get right**: that the shape and mass are the same, and that a port lands on one facing the
   same way, since neither `graph` nor `frames` says which way a port faces. A symmetry that is not there makes a search
   drop robots that are different, without a word.
6. Points within 1e-5 m are the same point here, and directions and turns within 1e-4 rad the same direction and turn. A reader that
   multiplies the turns out **must** allow as much, or the turns of a rounded axis never close. Six digits do for a part with a few
   motions; one with many needs its axes in full, for which an expression such as `${sqrt(0.5)}` serves.
7. Turns about several axes **must not** take the axis of highest order to more than 120 places. A finite group meets this limit only when it is
   written without its turn of highest order, as two half turns that make a plate of order above 120: write that turn and one half turn instead.
   These rules are checked with the values each instance has (§14.5).

### 33.3 Telling two attachments apart

This is what the data is for. CDRF has no such test of its own, and a program may use another.

Let a part be attached to a parent in two ways, and let `A` and `B` be its frame in the parent's in each, at rest. With `P` the poses of the
ports (`frames.ports`) and `E` those of the edge's ends (`frames.ends`), for the parent's end `1` and the part's end `2`:

`A = P₁ · E₁⁻¹ · E₂ · P₂⁻¹`

1. The two put the part in the same place, as far as anybody can tell, when `A⁻¹·B` is in its symmetry group. The motion that moves
   nothing is always in it.
2. A search that is about to attach the part, with nothing on it yet, then needs only one of the two: whatever could be hung on it one way can
   be hung on it the other way, at the port that the motion takes the first port to. In two *finished* robots, what hangs on the part must
   match in that way too.
3. A schema that lets a join move, or drives it, adds its own conditions: both must move the part alike, within the same limits.
4. A search **must not** use the *parent's* symmetries in this way. Other parts may already hang on the parent, and then its other
   side is another robot.

---

## 34. Rigid merging

`rigid_merging` is a standard schema (§14), version 1.0. It builds on `graph`.

On the space:

| Field | Value | Default | Meaning |
|---|---|---|---|
| `rigid_merging.merge` | bool | `true` | for the parts that say nothing themselves |

On a node type, and a node may set its own (§3.5):

| Field | Value | Default | Meaning |
|---|---|---|---|
| `rigid_merging.merge` | bool | the space's | whether the part may merge into the one it was reached from (§18.3) |

```json
"space": {"rigid_merging": {"merge": false}, "node_types": {"Bracket": {"rigid_merging": {"merge": true}}}}
```

1. What a node says comes first, then its type, then the space. Without any of them, or without the schema, parts merge.
2. `false` keeps the part as a body of its own, named after it, even when it has no mass and no shapes. Parts further out may still merge into it.
3. `true` only allows it. It removes no joint, and a converter keeps a part apart when its sensors need that (§11.2).
4. It changes how a robot is simulated, not what it is: motion and total mass are the same either way.

---

## 35. Solver

`solver` is a standard schema (§14), version 1.0. It builds on no other.

On the space:

| Field | Value | Default | Meaning |
|---|---|---|---|
| `solver.timestep` | > 0, s | the simulator's | the time between two steps |
| `solver.integrator` | `semi_implicit`, `implicit`, `rk4` | the simulator's | how speeds and positions are carried over a step |
| `solver.iterations` | integer ≥ 1 | the simulator's | the most rounds that the solver of contacts and limits takes in a step |
| `solver.stage.mass` **req** | > 0, kg | — | the mass of a body that a converter adds, or that has none of its own (§11.3) |
| `solver.stage.inertia` **req** | > 0, kg·m² | — | its inertia, the same about every axis |

```json
"solver": {"timestep": 0.002, "integrator": "implicit", "stage": {"mass": 1e-5, "inertia": 1e-10}}
```

1. What is left out is not written: the simulator, or the scene that the robot is put into, decides.
2. A simulator that lacks an integrator of the kind stated **must not** use another without a report (§11.4).
3. These are in the space hash (§12), as all of a space's data is. A study that varies them leaves them out and sets them in its scene.
4. Gravity, the floor and what surrounds the robot are the scene's, not the robot's. What only one simulator understands has no place here.
