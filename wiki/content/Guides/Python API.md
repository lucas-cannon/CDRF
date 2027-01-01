---
title: Python API
tags: [leaf]
---
## Summary
Everything CDRF does is a call in the `cdrf` package: read and check a file, hash its space, ask a robot for its
values, lay it out and convert it.

```python
import cdrf
from cdrf.convert import mjcf

file = cdrf.read("examples/walker.cdrf")          # checked; raises ValidationError with every problem
file.space_hash                                    # "sha256:…"
walker = file.robots["walker"]
walker.element("nodes", "l0").feature("length")    # 0.05
walker.element("edges", "e2").field("graph.ends")  # {"knee": {"node": "l1", "port": "out"}, "foot": {…}}
cdrf.layout(walker).pose["f0"].p                   # where the left foot is, at rest
mjcf.save(mjcf.convert(walker), "out/walker.xml")  # the file, its meshes and its sidecar
```

## Details
### Files
| Call | Does |
|---|---|
| `cdrf.read(source, schemas=None, extra=(), base=None)` | reads and checks a path, JSON text or parsed JSON, and gives a `Model`. `schemas` is the set to read against, as names of schemas or named sets (default: all there is a definition of); `extra` adds `Schema`s of your own; `base` is the folder of the space's files when `source` is not a path |
| `cdrf.check(source, …)` | every problem, as a list of `Problem`; `[]` for a valid file |
| `cdrf.write(data)` | a file's JSON (a `dict`) as text |
| `cdrf.space_hash(space)` | the [[Space hash]] of a space given as JSON, before any robot names it. Pass `base` when it uses files |
| `cdrf.partial_hash(space)` | a `PartialHash` when a schema the space names isn't known here, else `None` |
| `cdrf.update_files(path)` | writes the present hash of every file the space uses into its table |

A `Problem` is a string with a `pointer`, the JSON Pointer to its place in the file, and a `message`.
`ValidationError.problems` lists them.

There are no helpers to edit a file: change the `dict` and read it again.

### The model
| On a `Model` | Is |
|---|---|
| `.space`, `.robots` | the space, and name → robot |
| `.robot(data, name="robot")` | one more robot of this space, checked. The space is read only once, so a search calls this for each candidate |
| `.space_hash`, `.partial_hash` | the space's identity, and what there is when it can't be worked out |
| `.schemas` | name → `Schema`, those the file is read with |
| `.notes` | what was not read or could not be checked, and why |
| `.raw` | the file's JSON |

### Elements
The space, a robot, a type and an instance are all an `Element`, and are asked in the same way as from Starlark:

| On an element | Gives |
|---|---|
| `.field("schema.field", default=…)` | a schema's field, with defaults, expressions and changes applied. Without a `default`, a value that isn't stated raises `Missing`, and one that needs an unread schema `Unavailable` |
| `.feature(name)`, `.parameter(name)` | the value of a feature or a parameter |
| `.element(section, id)` | one element, such as `("nodes", "l0")` of a robot or `("node_types", "Knee")` of the space |
| `.elements(section, types=None)` | all of them, or those whose type matches a list of [[Patterns]] |
| `.type` | an instance's type, as this instance has it |
| `.id`, `.section`, `.robot`, `.space` | what it is, and what it is in |

### Robots
| Call | Gives |
|---|---|
| `cdrf.layout(robot)` | `.roots`, `.order`, `.tree`, `.loops` and `.pose`: see [[Layout]] |
| `cdrf.robot_joints(robot)` | every joint, as a `RobotJoint`: where it is, what it holds and moves, its axis and a point on it at rest |
| `cdrf.poses(robot, values)` | each node's place with joints at `values`, which maps `RobotJoint.key`, such as `("edges", "e0", "hinge")`, to rad or m |
| `cdrf.collision_pairs(robot)` | the pairs of nodes to check against each other: see [[Collision]] |
| `cdrf.needs_robot(file, fields)` | which of the fields can't be known from the types alone |

A place is a `cdrf.Tf`, with `R` and `p`, `a * b`, `.inverse()`, `.apply(point)`, `.rotate(vector)`, `.quat` (x, y, z,
w) and `.rpy`. `cdrf.pose_tf` makes one from a pose in the file.

### Schemas
| Call | Gives |
|---|---|
| `cdrf.standard_schemas()` | name → `Schema`, those that come with `cdrf` |
| `cdrf.named_sets()` | name → version → the schemas a named set holds |
| `cdrf.schema_from_file(path, code=None)` | a schema of your own, from its JSON file and the Starlark beside it, to pass as `extra` |

### Converting
| Call | Does |
|---|---|
| `mjcf.convert(robot, strict=False, keep_bodies=False)` | one robot, or a file that holds one, as an `MJCF`: `.xml`, `.sidecar`, and maps from names back to parts. See [[MJCF converter]] |
| `mjcf.save(made, path)` | writes the file, its meshes beside it, and `<path>.json` |

### Limits
Starlark runs under limits of time and work, so that a runaway formula stops. An application sets its own, for its
thread or async context:

```python
with cdrf.evaluation_limits(cdrf.EvaluationLimits(seconds=30, checkpoints=20000), cancelled=lambda: stop):
    file = cdrf.read(path)
```

They guard against accidents. They are not a hard memory ceiling, nor a sandbox for hostile code.

Format 4.0's `resolve`, `resolve_many`, `validate`, `derive`, `GraphBuilder`, `measurements` and the `with_…` helpers
are not in the new form. Their code is kept in `old/cdrf4`, to read.

## Rules
From the folder holding the package's `pyproject.toml`:
- Install: `uv pip install .` (brings `rfc8785`, `starlark-pyo3`, `trimesh`, `scipy` and `numpy`).
- Tests: `uv run --group dev pytest`. The `dev` group has `pytest`, `jsonschema` and `mujoco` below 4.1.

## Reference
- [[Reference/13 What Starlark reads|§16 What Starlark reads]]: the same members, in Starlark
- [[Reference/11 Schemas|§14 Schemas]]

## Relates To
- [[Guides/index|Guides]]: parent
- [[Pipeline/index|Pipeline]]: what each call does
- [[Resolve]]: how a value is worked out
- [[Command line]]: the same steps as commands
