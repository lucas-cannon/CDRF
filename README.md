# cdrf

**CDRF** (Co-Design Robot Format) is a JSON format for co-designed robots. A **space** describes the parts a
robot may be built from and how they may join. A **robot** is drawn from a space. What can be said about a part or a
join comes from **schemas**: short definitions, each holding one thing, that a file names and combines.

> **This branch is being rebuilt.** CDRF 5.0 is a thin core with schemas. So far it has the core, and the `graph`,
> `frames`, `components` and `symmetries` schemas: enough to say which parts there are, how they join, where they sit and
> which turns leave them the same. Bodies have `shapes`, `visual`, `collision`, `mass`, `materials`, `contact` and
> `rigid_body`. How they move is in `joints`, `joint_limits`, `joint_dynamics`, `springs`, `drives`, `sensors` and
> `limit_sweep`. The MJCF converter follows. A 4.0 file is refused; the 4.0 code is in [old/](old/README.md).

**[Read the wiki](https://willsumerfield.github.io/CDRF/)**, or go straight to a
[complete example](https://willsumerfield.github.io/CDRF/complete-example).

```
pip install git+https://github.com/WillSumerfield/CDRF.git
```

- [wiki/](wiki/): the wiki's source: what each part is, guides, and the normative Reference pages (to build it, see
  [wiki/README.md](wiki/README.md))
- [SPEC.md](SPEC.md): the Reference pages as one file, generated from them
- [src/cdrf/standard/](src/cdrf/standard/): the standard schemas
- [examples/walker5.cdrf](examples/walker5.cdrf): a planar walker in the new form. The other examples are still 4.0

```python
import cdrf

file = cdrf.read("examples/walker5.cdrf")          # checked; raises ValidationError with every problem
file.space_hash                                    # "sha256:…" (SPEC §12)
walker = file.robots["walker"]
walker.element("nodes", "l0").feature("length")    # 0.05
walker.element("edges", "e2").field("graph.ends")  # {"knee": {"node": "l1", "port": "out"}, "foot": …}
cdrf.layout(walker).pose["f0"].p                   # where the left foot is, at rest: (0.03, 0, -0.09)
cdrf.poses(walker, {("edges", "e0", "hinge"): 0.5})["f0"].p  # and with the left hip at 0.5 rad
walker.element("nodes", "l0").field("rigid_body.inertial")["mass"]  # 0.00656, from its shape and density
cdrf.collision_pairs(walker)                       # the parts to check against each other: [("torso", "l1"), …]
file.robot({...}, "candidate")                     # one more robot in the same space, checked
```

The `cdrf` command does the same without Python:

```
cdrf check examples/walker5.cdrf
cdrf hash examples/walker5.cdrf
cdrf files examples/walker5.cdrf
cdrf inspect examples/walker5.cdrf
```

Depends on `rfc8785` (the hash) and `starlark-pyo3==2026.1.3` (expressions and rules). `trimesh`, `scipy` and `numpy`
work out the mass of a mesh.

```
uv run --group dev pytest
```
