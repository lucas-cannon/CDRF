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
| `cdrf.read(source, schemas=None, extra=(), base=None, settings=None)` | reads and checks a path, JSON text or parsed JSON, and gives a `Model`. `schemas` is the set to read against, as names of schemas or named sets (default: all there is a definition of); `extra` adds `Schema`s of your own; `base` is the folder of the space's files when `source` is not a path; `settings` is below |
| `cdrf.check(source, …)` | every problem, as a list of `Problem`; `[]` for a valid file |
| `cdrf.write(data)` | a file's JSON (a `dict`) as text |
| `cdrf.space_hash(space)` | the [[Space hash]] of a space given as JSON, before any robot names it. Pass `base` when it uses files |
| `cdrf.partial_hash(space)` | a `PartialHash` when a schema the space names isn't known here, else `None` |
| `cdrf.update_files(path)` | writes the present hash of every file the space uses into its table |

A `Problem` is a string with a `pointer`, the JSON Pointer to its place in the file, and a `message`.
`ValidationError.problems` lists them.

`NotFinished` is raised instead when a limit was hit: see Settings and limits, below.

There are no helpers to edit a file: change the `dict` and read it again.

### The model
| On a `Model` | Is |
|---|---|
| `.space`, `.robots` | the space, and name → robot |
| `.robot(data, name="robot")` | one more robot of this space, checked. The space is read only once, so a search calls this for each candidate. `check=False` skips the checks, and `check_limits=…` replaces the limits for this one robot: both are below |
| `.settings` | the `Settings` it was read with, fixed while it is open |
| `.space_hash`, `.partial_hash` | the space's identity, and what there is when it can't be worked out |
| `.schemas` | name → `Schema`, those the file is read with |
| `.notes` | what was not read or could not be checked, and why |
| `.raw` | the file's JSON |

An open space (a `Model`, with its robots) belongs to one thread. For parallel work, open the space in each process.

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

### Settings and limits
One object holds every setting, and is given when a space is read. Each setting has a default:

```python
settings = cdrf.Settings(check_limits=cdrf.CheckLimits(seconds_per_robot=30, cancelled=lambda: stop))
file = cdrf.read(path, settings=settings)
```

`Settings` has three groups: `check_limits`, `speed` and `diagnostics`. None of it is part of the format or the space
hash.

| In `CheckLimits` | Default | Limits |
|---|---|---|
| `seconds_per_robot` | 5 | everything done to read one robot, a schema's Python included; it starts again for each robot |
| `steps_per_run` | 10 000 | one run of Starlark; a step is about 1,000 instructions. Loading a module counts as a run of its own |
| `seconds_to_load` | 30 | loading the space, with its files and schemas, before any robot |
| `cancelled` | `None` | a function asked between steps: when it answers true, the work stops |
| `call_depth` | 64 | how deep Starlark functions call each other |
| `module_bytes` | 1 000 000 | the size of one piece of Starlark source |
| `modules` | 128 | how many Starlark files there are, the built-in library included |

The clock is read between steps, such as working out a field or running a rule. One long step, such as a large mesh, can
run past the time before that is noticed. The limits guard against accidents. They are not a hard memory ceiling, nor
a sandbox for hostile code.

Hitting a limit raises `NotFinished`. It is no verdict on the robot, so it is no `ValueError` and no `ValidationError`:
the caller decides what to do. Its text is like `/robots/walker: not finished: out of time in rigid_body.inertial`.

| On a `NotFinished` | Is |
|---|---|
| `.reason`, `.step` | why it stopped (`"out of time"`), and where (`"rigid_body.inertial"`) |
| `.problems` | every `Problem` found so far; there may be more |
| `.robots` | the names of the robots not finished; empty when it was the space |
| `.stops` | one `Stop` for each, with its own `reason` and `step` |

In a file of several robots, one that runs out does not stop the others: `cdrf.read` raises at the end, with the
problems of them all. A cancel stops the whole read.

Nothing under `speed` can change an answer: the same robots pass, with the same problems in the same order and the
same values. The one exception is a chain of some 160 values that depend on each other: it reaches Python's limit on nested
calls, and one setting may refuse such a robot where another reads it.

| In `Speed` | Default | Does |
|---|---|---|
| `load_modules` | `"once"` | loads each Starlark file once, and keeps it while the space is open. `"every_run"` loads it again for each run. That takes about twice as long, and is there to compare with |
| `remember` | `"everything"` | what is kept of a configured type (a type with one robot's settings filled in) for later robots that have the same one: `"nothing"`; `"checks"`, that its checks, rules and constraints passed; `"results"`, also what schemas' Python worked out, such as a mass; or `"everything"`, all its values |
| `remember_joins` | `True` | whether to remember joins too, such as that an edge fits the ports it joins, as far as `remember` says. `False` works that out again in every robot |
| `max_remembered` | 5 000 | how many configured types are kept, and how many answers about joins. When there are more, the one used longest ago goes |
| `remember_after` | 1 | in how many valid robots one must have been seen before it is kept |
| `remember_continuous` | `True` | `False` keeps no type on which the robot sets a continuous value, or that reads a continuous parameter the robot sets. Continuous is a real number with no fixed list of values |
| `never_remember` | `()` | names of types that are not kept |
| `should_remember` | `None` | a function that says whether to keep one: `f(kind, name, settings, times)`, with `times` the number of valid robots it was seen in. It is asked last |

An answer about a join that depends on what the robot sets on a type is kept only when that type is, so the last four of these count for it too.
Only what is safe to reuse is ever kept, whatever these say. A search whose robots share parts gains most: see
`benchmarks/RESULTS.md` for times. If memory is short, lower `max_remembered`. If nearly every part has a length of its own,
`remember_continuous=False` saves the memory of keeping them:

```python
speed = cdrf.Speed(max_remembered=1000, never_remember=["Torso"],
                   should_remember=lambda kind, name, settings, times: kind == "node")
file = cdrf.read(path, settings=cdrf.Settings(speed=speed))
```

A robot given `check_limits` of its own can use the modules loaded before only when the limits on steps, call depth,
module size and module count are the same. If they differ, its modules are loaded anew, and kept in place of the others.
So give limits that hold for a whole search in the settings. `seconds_per_robot` and `cancelled` can differ freely.

| In `Diagnostics` | Default | Does |
|---|---|---|
| `on_step` | `None` | a function told of each part of the work, for a profiler: `(sort, schema, name, section)` when one begins, and `None` when the latest one still open ends |
| `verify_remembered` | `False` | works everything out again even if it is remembered, and raises `RememberedDiffers` when the two are not the same |

`verify_remembered` is for the tests of a schema, since Python must give the same result for the same input (§14.4): read the
same robot twice with it on. It saves no time, so leave it off in real use. `RememberedDiffers` is no verdict on the robot, and
so no `ValueError`.

`benchmarks/profiler.py` listens to `on_step`, and shows how long the core and each schema take. A schema of your own
gets its own rows there. `benchmarks/time_rules.py profile` prints them for the walker.

### Without checks
A search that makes only robots within a space's bounds can skip the checks:

```python
robot = file.robot(data, "candidate", check=False)
robot.checked                                      # False
```

- **Skipped:** the schemas' rules, the space's constraints, and the `check` of a value type.
- **Still done:** every value is read, and masses, poses and limits are worked out. A value that is missing, malformed or out
  of its range is refused, and the limits above hold. The space itself is always checked when it loads.
- **The risk:** a robot that breaks a rule may have wrong values without an error. A node that is not connected to a
  root, for example, gets no pose. Check such robots now and then, to notice when the search and the space drift apart.

`cdrf.read` always checks a file's robots. The [[MJCF converter]] takes an unchecked robot as it takes any other.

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
- [[What is remembered]]: what the settings under `speed` keep
- [[Command line]]: the same steps as commands
