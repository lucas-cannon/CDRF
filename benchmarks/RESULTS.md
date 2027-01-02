# How long the rules take on a search's robots

**The last section, [Joins remembered](#joins-remembered), says how long a robot takes now.** The sections before it were each measured before the next
change, and are kept for how the choices were made. Each says which commit or branch it is of.

- **Do not compare times across sections.** The same walker took 21.7 ms in one and 15.2 ms in the last, with the same settings, because the laptop held
  another clock. Within a table, and for a share of the time, they compare.
- **Some of their commands are gone**: `floor` and `batch`, and the sketch in `reuse.py`, which the core now does itself. They are in the history, up to `722094a`.

# Before anything was reused

Measured on 2027-01-01 at commit `0e91abd` (branch `fix-starlark-memory`).

**Should rule shapes be written as data? No.** Rules in Starlark are a large part of the time, but most of what they cost
comes from how the core runs them, and that can be fixed without a new way to write rules. See [the verdict](#the-verdict).

## What was measured

- **Robots:** made up from `examples/walker.cdrf`. Small ones are the walker (6 nodes) with other lengths and parameters. Large ones are a torso with two long legs.
  The script adds symmetries to the parts, which the example has not, and lifts its limit of eight motors.
- **Time:** one process, from a robot's JSON to a robot read and checked (`Model.robot`). Every table gives the median.
- **Machine:** a laptop with an Intel Core Ultra 7 265H, which holds 2.3 GHz under a steady load. In the first seconds of a load it
  runs about twice as fast, so a single quick test gives about half these times.
- **Run it again** (about ten minutes): `PYTHONPATH=src python benchmarks/time_rules.py`. The old format: `benchmarks/time_format4.py`.

## The numbers

Milliseconds. Each row adds schemas to the one above. The space is read once, then each robot.

| Schemas | The space, in a new process | One walker | 1,024 walkers |
|---|---|---|---|
| graph | 12 | 8.5 | 8.9 s |
| + frames | 19 | 15 | 14.6 s |
| + bodies (shapes, visual, collision, mass, materials, contact, rigid_body) | 32 | 25 | 21.7 s |
| + joints (joints, joint_limits, joint_dynamics, drives, sensors) | 61 | 45 | 43.5 s |
| + symmetries | 76 | 50 | 51.3 s |

- Loading the schemas and compiling their Starlark is a one-off of less than 0.1 s. It does not matter in a search.
- Memory did not grow over the 1,024 robots.

By size, in milliseconds a robot:

| Schemas | 10 nodes | 50 nodes | 100 nodes | 200 nodes |
|---|---|---|---|---|
| graph | 12 | 42 | 78 | 151 |
| + frames | 21 | 75 | 142 | 275 |
| + bodies | 40 | 180 | 354 | 704 |
| + joints | 69 | 308 | 608 | 1207 |
| + symmetries | 75 | 326 | 638 | 1258 |
| + a constraint on every knee that calls `frames.depth()` | 86 | 480 | 1158 | 3112 |

- The standard schemas' time grows in step with the robot's size, at about 6 ms a node.
- A constraint that asks the whole robot for each node grows faster than that. At 200 nodes it more than doubles the time.

Invalid walkers, with every schema (a valid one takes 49 ms):

| What is wrong | ms |
|---|---|
| a type that is not there, or a length out of range | 0.2 |
| a port used twice, a join of the wrong port types, a broken constraint | 49 |
| a loose piece (one join fewer) | 47 |

A robot that breaks a rule costs as much as a valid one, since all rules run so that all problems are reported.

## Where the time goes

Every schema. The shares are nearly the same for both sizes.

| Part | 6 nodes | 200 nodes |
|---|---|---|
| Loading Starlark modules again | 31% | 25% |
| Python: reading values, working out masses and poses | 25% | 32% |
| Rules (17 runs a robot) | 24% | 16% |
| Constraints | 7% | 6% |
| Checks on values, such as a unit length | 5% | 8% |
| Expressions | 5% | 9% |
| The core's answers to Starlark | 4% | 4% |

- **Loading again is the largest single waste.** Each run of a rule, a check, a constraint or an expression starts a new execution,
  which loads and freezes its modules again. A walker takes 64 runs and loads 109 modules. `stdlib.star` alone is 13% of the time.
- **No one rule stands out.** The dearest are `symmetries.ports_land_on_ports` and `graph.fits_its_type`, at 1.6 ms each for a walker.
- The constraint `len(drives.all()) <= 8` costs 2.1 ms, more than any rule.

## What a change could save

Each row swaps a part of the core inside the benchmark only; nothing in `cdrf` was changed. Every schema, in milliseconds a robot.
"Numbers only" is a space whose parts have no expressions and nothing to choose, like a library of bought parts.

| Change | 6 nodes | 50 nodes | 200 nodes | 6, numbers only | 50, numbers only |
|---|---|---|---|---|---|
| As it is | 49 | 336 | 1266 | 38 | 187 |
| **Every rule free: more than rules as data could save** | 28 | 259 | 1020 | 17 | 113 |
| A. One execution per robot, so each module loads once | 29 | 189 | 721 | 24 | 130 |
| B. One execution per space | 25 | 184 | 712 | 20 | 127 |
| C. Remember checks on equal values | 43 | 289 | 1074 | 32 | 134 |
| E. Remember a rule on types for a part seen before | 50 | 341 | 1278 | 27 | 138 |
| B + C | 24 | 181 | 702 | 19 | 121 |
| B + C + E | 25 | 187 | 720 | 13 | 78 |
| B + C, and every rule free | 14 | 118 | 466 | 9 | 58 |

A to E gave the same problems as now on a valid walker and on six broken ones.

## What a search can afford

These are assumptions, from two kinds of search the format is meant for.

| Search | Robots | What its own work takes | Now, one process | With B + C |
|---|---|---|---|---|
| One generation of an evolutionary search | 1,024 | 10 to 15 s to rebuild the simulator's scene, so about 12 ms a robot | 51 s | 25 s |
| Trying every design, a part at a time | about 200,000 | 1 to 2 ms a robot | 2.8 hours | 1.4 hours |

Format 4.0 is the other yardstick. With `resolve_many` it took 15 ms a walker to check in a batch of 1,024, and 2 ms to read it.
Alone it took 29 ms, and 12 ms to read. The new core, with the schemas that hold the same data (up to joints), takes 45 ms. So it is
about as fast as 4.0 was on one robot, and nearly three times as slow as 4.0 was on a batch.

## The verdict

**No: do not write rule shapes as data for the sake of speed.**

- **It would not be enough.** With every rule free, a walker still takes 28 ms: over the 12 ms of the first search, and far over the
  second. Real rules as data would save less, since they still have to run, and several rules do not fit a simple shape (the
  symmetries, one root for each piece).
- **A cheaper fix does about as well.** One execution per robot takes a walker to 29 ms, and a robot of 200 nodes to 721 ms where free
  rules reach 1020 ms. Free rules do win where parts hold only numbers (17 ms against 24 ms), until B + C + E brings that to 13 ms.
  None of these changes how a file or a schema is written.
- **What is left is small where it matters most.** With parts that hold only numbers, B + C + E comes to 13 ms, and free rules to 9 ms.
- **The generation of 1,024 fits once the work is shared out.** B + C takes 25 s in one process, so two or three processes bring it within 12 s.
- **The exhaustive search is out of reach either way.** With every rule and check free, a walker still takes 9 to 13 ms. Such a search should keep its own
  quick tests and read only the designs that pass through CDRF.

This would be worth asking again if, after the remedies below, rules were still most of the time of a search that someone runs.

## Cheaper remedies, best first

1. **One execution per robot (A).** Saves about 40%. Small and safe: the modules are frozen, and the same problems come out. To settle: the limit
   of 5 s is now for each run, and would be for the whole robot unless it is counted anew for each run.
2. **Several processes.** Robots do not depend on each other, so a search can read them on all its cores. It needs no change to `cdrf`. Not measured here.
3. **Remember a rule on types for a part seen before (E).** Saves a further third where parts hold only numbers, and nothing where every part differs. Only right
   for a rule that reads no more than its part. The core can see that, since a rule asks it for everything else.
4. **One execution per space (B).** Saves a few milliseconds more than A on small robots, and little on large ones. The limit on time must then start again for each robot.
5. **Remember checks on equal values (C).** Saves 12 to 28% alone, and almost nothing after A or B.
6. **Batching**, as `resolve_many` did. The largest change, as the core and every rule would have to work on many robots at once. Not measured.

Running a rule on types once for each different part *within* one robot saves little: 0 to 4% with expressions, up to 19% with numbers only.
For constraints, prefer one on the whole robot to one on each node that asks for the whole robot.

# The core against the schemas, and what reuse would leave

Measured on 2027-01-01 on branch `speed-profiler`, whose `src` is that of `f3b2199`. Same machine, held to one processor. A robot that ran while the
processor was at its fast clock was run again, or left out. Milliseconds a robot, in one process.

**Run it again** (about five minutes): `PYTHONPATH=src taskset -c 2 python benchmarks/time_rules.py profile crossing floor`. It prints more tables than are here.

- **Schemas' installed Python is about 3% of the time** with one execution per space. The core is a little over half, and the Starlark of schemas and the space about 40%.
- **Reuse does not reach 17 ms** on walkers whose parts all differ. One execution per space takes 25 ms, and remembering parts as well 21 ms.
- **With every part and join seen before**, a robot of 6 nodes still takes 6 ms and one of 50 nodes 36 ms, mostly for what reads the whole robot.

## The core, and each schema

Self times, in milliseconds a robot (calls), with the clocks running. A schema's Python does not count what it waits for when it reads values.

| Part | Walkers up to joints, now | One execution per space | 50 nodes, every schema, now | One execution per space |
|---|---|---|---|---|
| loading modules | 19.89 (105) | 0 | 119.69 (813) | 0 |
| schemas: rules | 7.19 (15) | 6.66 (15) | 52.93 (17) | 52.78 (17) |
| schemas: checks on values | 0.50 (19) | 0.36 (19) | 4.92 (195) | 3.41 (195) |
| schemas: installed Python | 0.75 (24) | 0.71 (24) | 6.37 (200) | 5.77 (200) |
| the space: expressions | 0.78 (23) | 0.67 (23) | 8.83 (287) | 7.33 (287) |
| the space: constraints | 2.94 (5) | 2.79 (5) | 16.82 (49) | 16.65 (49) |
| core: starting Starlark runs | 6.68 (92) | 4.18 (188) | 55.36 (888) | 35.10 (1646) |
| core: reading and checking values | 5.53 (319) | 4.97 (319) | 49.65 (2883) | 42.90 (2883) |
| core: answers to Starlark | 1.64 (217) | 1.45 (217) | 11.70 (2057) | 11.47 (2057) |
| core: finding the names in expressions | 1.56 (28) | 1.26 (28) | 15.32 (336) | 13.54 (336) |
| core: going over entries and fields | 1.33 (13) | 1.17 (13) | 11.78 (101) | 9.93 (101) |
| core: calling rules, checks, constraints, expressions | 1.18 (63) | 0.97 (63) | 7.72 (549) | 6.35 (549) |
| core: answers to installed Python | 0.79 (136) | 0.73 (136) | 6.49 (1148) | 5.86 (1148) |
| core: values that expressions read | 0.34 (28) | 0.30 (28) | 3.92 (336) | 3.32 (336) |
| core: filling the robot, checking its JSON, the rest | 0.31 | 0.28 | 1.61 | 1.55 |
| **Sum of the parts** | 51.39 | 26.50 | 373.11 | 215.99 |
| Measured, with the clocks | 51.40 | 26.50 | 373.12 | 215.99 |
| Measured, without the clocks | 45.84 | 22.51 | 328.64 | 182.27 |
| The clocks' own cost | 5.56 | 3.99 | 44.48 | 33.72 |

- The parts add up to what was measured, to within 0.01 ms.
- The clocks add 12 to 19%, mostly to the parts with many calls. So read shares from this table, and times from the line without clocks.
- The 6-node walkers with every schema take 49.8 ms now and 24.7 ms with one execution per space. With numbers only, 38.4 and 19.8 ms.

By schema, for the walkers up to joints with one execution per space:

| Schema | Installed Python | Rules | Checks | Expressions in its data | Core, its values | Together |
|---|---|---|---|---|---|---|
| frames | 0.25 (`placed`) | 1.26 | 0 | 0.22 | 1.03 | 2.76 |
| graph | 0 | 2.05 | 0 | 0 | 0.45 | 2.49 |
| joint_limits | 0.09 (`limits`) | 0.99 | 0.12 | 0 | 0.67 | 1.88 |
| rigid_body | 0.29 (`inertial`) | 0.56 | 0 | 0 | 0.53 | 1.39 |
| joints | 0 | 0.84 | 0 | 0 | 0.28 | 1.12 |
| collision | 0 | 0.61 | 0 | 0 | 0.22 | 0.83 |
| shapes | 0 | 0 | 0.09 | 0.37 | 0.35 | 0.81 |
| drives | 0 | 0.35 | 0.09 | 0 | 0.29 | 0.72 |
| contact | 0.07 (`surfaces`) | 0 | 0 | 0 | 0.33 | 0.40 |
| sensors | 0 | 0 | 0.06 | 0.09 | 0.19 | 0.34 |
| joint_dynamics, visual, mass, materials | 0 | 0 | 0 | 0 | 0.62 | 0.62 |

- **Labels come from the schema in hand.** A schema made up in the benchmark, `paint`, gets its own row with every schema and no change to the profiler:
  0.05 ms for its `area` in Python, 0.32 ms for its rule and 0.10 ms for the core to read its values. Its check shows no time, since
  a value without expressions is read once for the space.
- **Most of a rule's time is asking the core.** A field read from Starlark costs 0.026 ms, and the same one from Python 0.002 ms. Each element handed
  to Starlark costs 0.010 ms. The clocks see the core's answer, but not the crossing, which they count as the rule's. A walker asks 217 times.
- **Each run that reads a robot costs about 0.1 ms** before it does anything, and a run that does nothing 0.02 ms.
- **Finding the names in expressions is work done again**: the core parses each expression anew for every robot.

## The floor

The design under consideration remembers a *configured type*: a node or edge type with one robot's settings filled in, recognised by its type,
its settings and the robot parameters it read. `benchmarks/reuse.py` does so in the benchmark only, with one execution per space.

- **It reuses** the type's values and derived values, the checks on them, the rules and constraints on types, and that the features are in range.
  The same goes for materials. It sees what each value and rule reads, so what reads beyond its type is done again in each robot.
- **With joins**, it also reuses a rule on an edge that read only its own type and the types of the parts at its ends.
- **It leaves out** values an edge type reads across a join (the walker has none), anything from a robot that failed, a limit on memory, and work on
  the whole robot. It still goes over each node's and edge's own entries.
- **Same answers**: it gave the same problems, and the same value for every field, as the unchanged core. That was on valid walkers and the six
  broken ones, seen before or not, and on a space whose edge types read across a join.

Parts seen before means that the same robot was read once already. Every schema; median of 15 robots.

| | 6 nodes | 10 nodes | 17 nodes | 50 nodes |
|---|---|---|---|---|
| As it is | 51.8 | 78.0 | 124.8 | 346.8 |
| One execution per space | 25.7 | 41.1 | 68.0 | 192.2 |
| **Parts seen before** | **7.8** | **11.7** | **18.3** | **48.9** |
| of it, constraints on the whole robot | 3.4 | 4.8 | 7.3 | 18.4 |
| of it, rules on the whole robot (`graph.port_once`, `frames.one_root_a_piece`) | 1.3 | 1.8 | 2.7 | 6.9 |
| of it, `frames.layout` | 0.7 | 1.1 | 1.7 | 4.8 |
| of it, a single join (`graph.fits_its_type`) | 1.6 | 2.7 | 4.5 | 12.8 |
| of it, the rest | 0.9 | 1.3 | 2.1 | 6.0 |
| **Joins seen before too** | **6.3** | **9.2** | **14.0** | **36.4** |

- The shares come from the profiler, scaled to the time without clocks. With schemas up to joints the numbers are the same to within 0.2 ms, as what is left reads
  no more than `graph`, `frames`, `joints` and `drives`.
- The constraints are the walker's own two, `graph.is_tree()` and `len(drives.all()) <= 1000`. A space without them has 3 ms less to do at 6 nodes.

The 1,024 walkers of `time_format4.py`'s kind, up to joints. Of a walker's 12 types (6 nodes, 5 edges, one material), 5 are new in every robot.

| | ms a robot | 1,024 walkers |
|---|---|---|
| As it is | 48.5 | 49.6 s |
| One execution per space | 24.6 | 25.2 s |
| Parts remembered | 21.1 | 21.6 s |
| Parts and joins remembered | 22.2 | 22.7 s |
| Format 4.0, reading and checking | 17 | |

These are means over the three quarters of the walkers read at the steady clock. So neither change reaches 17 ms here, nor both together. Of the 21 ms, the
whole robot and the joins take about 7. Remembering joins costs more than it saves when the parts differ.

# Modules loaded once

Measured on 2027-01-01 on branch `speed-2-modules-once`. One process on the same laptop, held to one processor, one run of each table.
`Speed(load_modules="once")` is now in the core and is the default. `"every_run"` is the way the tables above call "as it is".

**Run it again** (about ten minutes): `PYTHONPATH=src taskset -c 2 python benchmarks/time_rules.py profile batch floor`.

**A walker takes half as long as before, in the same memory.** Schemas up to joints, 6 nodes, milliseconds a robot:

| | One walker, mean of 60 | 1,024 different walkers, mean |
|---|---|---|
| Before this branch (`defe1ac`) | 46.9 | not measured |
| Now, modules loaded every run | 44.1 | 47.9 |
| **Now, modules loaded once** | **21.1** | **24.0** |

- **The names that expressions read are found once per space.** Most of the difference between the first two rows is from that.
- **By size**, with every schema, loaded every run and once: 49.0 and 23.9 for 6 nodes, 74.7 and 38.8 for 10, 117.8 and 63.3 for 17, 320.2 and 181.5 for 50.
- **Memory:** 1,024 walkers in one open space added 0.0 to 0.7 MB, for every set of schemas and both settings.

The profiler now listens to the core's hook, `Diagnostics.on_step`, and swaps no part of the core. Self times of one walker, schemas up to joints, in
milliseconds (calls), with the clocks:

| Part | Loaded every run | Loaded once |
|---|---|---|
| loading modules | 18.56 (105) | 0 |
| rules | 7.26 (15) | 6.51 (15) |
| core: reading and checking values | 6.09 (319) | 5.32 (319) |
| core: starting Starlark runs | 5.90 (62) | 3.43 (62) |
| constraints | 2.91 (5) | 2.71 (5) |
| core: the robot's entries, and the rest | 1.87 (1) | 1.58 (1) |
| core: answers to Starlark | 1.65 (217) | 1.45 (217) |
| expressions | 0.86 (23) | 0.59 (23) |
| core: answers to installed Python | 0.83 (136) | 0.76 (136) |
| installed Python | 0.72 (24) | 0.62 (24) |
| checks on values | 0.68 (19) | 0.34 (19) |
| core: calling rules, checks, constraints, changes | 0.32 (39) | 0.26 (39) |
| **Sum of the parts** | 47.65 | 23.56 |
| Measured, with the clocks | 47.66 | 23.57 |
| Measured, without the clocks | 44.09 | 21.13 |

- It has fewer parts than the tables above. Filling the robot, going over its entries and checking its JSON are now one part, and what expressions read
  counts with the values and constraints they are in.
- The sketch in `reuse.py` still gives the same answers as the core. On top of modules loaded once, it takes the 1,024 walkers to 19.9 ms with types remembered, and 20.2 with joins too.

# Configured types remembered, and not yet joins

Measured on 2027-01-01 on branch `speed-3-remember-types`. One process on the same laptop, held to one processor, and one run of each table.
`Speed(remember=...)` is now in the core, and `"everything"` is the default. The sketch above called "parts remembered" did much the same.

**Run it again** (about twenty minutes): `PYTHONPATH=src taskset -c 2 python benchmarks/time_rules.py remember remembered`.

**How much it saves depends on how often types come back.** Means over 1,024 walkers, in milliseconds a robot. "All different" draws every length
and parameter at random, so 5 of a walker's 12 types are new each time. "From short lists" draws them from five lengths and a few parameters,
which makes 22 configured types in all.

| `remember` | All different, up to joints | All different, every schema | From short lists, up to joints | From short lists, every schema |
|---|---|---|---|---|
| `"nothing"` | 21.7 | 24.7 | 22.1 | 24.5 |
| `"checks"` | 20.5 | 23.2 | 15.1 | 15.5 |
| `"results"` | 20.2 | 22.7 | 13.4 | 13.6 |
| **`"everything"`** | **18.2** | **20.6** | **7.8** | **7.8** |
| `"everything"`, `remember_continuous=False` | 17.9 | 20.1 | 17.9 | 19.5 |
| `"everything"`, `max_remembered=100` | 18.2 | 20.7 | 8.0 | 7.7 |

- These are means over the walkers read at the steady clock: nearly all, but about two thirds in the last column.
- **When all differ**, nearly all that is saved comes from the few types that do come back. So keeping none with a continuous value is as fast, and
  takes no memory. Within one run, differences of some 0.5 ms say little.
- **17 ms, what format 4.0 took**, is still not reached when all differ. It is when types come back.

Megabytes that the same 1,024 walkers add to one open space, each measured in a process of its own, up to joints:

| `remember` | All different | Types kept | From short lists | Types kept |
|---|---|---|---|---|
| `"nothing"` | 2.4 | 0 | 2.4 | 0 |
| `"checks"` | 5.8 | 5,000 | 3.8 | 22 |
| `"results"` | 13.6 | 5,000 | 3.5 | 22 |
| `"everything"` | 36.7 | 5,000 | 0.4 | 22 |
| `"everything"`, `remember_continuous=False` | 1.9 | 6 | 1.9 | 6 |
| `"everything"`, `max_remembered=100` | 2.2 | 100 | 0.4 | 22 |

So the default cap of 5,000 costs about 35 MB with the walker's types, some 7 kB each. Types with more data take more.

With every type seen before, every schema, median of 15 robots:

| `remember` | 6 nodes | 10 nodes | 17 nodes | 50 nodes |
|---|---|---|---|---|
| `"nothing"` | 23.6 | 38.1 | 61.7 | 175.7 |
| `"everything"` | 7.6 | 11.3 | 18.1 | 48.0 |

Where the time goes, from the profiler. Self times of one walker up to joints, in milliseconds (calls), with the clocks. Means over 300 walkers, half of them with the clocks:

| Part | Nothing | Everything, all different | Everything, from short lists |
|---|---|---|---|
| rules | 6.73 (15) | 5.33 (15) | 2.30 (3) |
| core: reading and checking values | 5.44 (319) | 3.54 (150) | 0.63 (19) |
| core: starting Starlark runs | 3.55 (62) | 3.03 (54) | 0.54 (5) |
| constraints | 2.84 (5) | 2.82 (5) | 2.67 (2) |
| core: the robot's entries, and the rest | 1.77 (1) | 1.91 (1) | 0.78 (1) |
| core: answers to Starlark | 1.48 (217) | 1.27 (169) | 0.80 (131) |
| core: answers to installed Python | 0.77 (136) | 0.63 (93) | 0.18 (32) |
| expressions | 0.61 (23) | 0.62 (23) | 0.01 (0) |
| installed Python | 0.61 (24) | 0.47 (14) | 0.23 (1) |
| checks on values | 0.35 (19) | 0.22 (11) | 0.00 (0) |
| core: calling rules, checks, constraints, changes | 0.26 (39) | 0.24 (31) | 0.09 (5) |
| **Sum of the parts** | 24.42 | 20.08 | 8.24 |
| Measured, with the clocks | 24.44 | 20.09 | 8.25 |
| Measured, without the clocks | 21.91 | 18.14 | 7.57 |

- "Nothing" is for the walkers that all differ. Those from short lists take the same to within 0.3 ms.
- **What is left when all types come back** is mostly about the whole robot: its two constraints (2.67 ms), two rules on it, its layout, and `graph.fits_its_type`,
  a rule on joins that takes 1.3 ms.

# Joins remembered

Measured on 2027-01-01 on branch `speed-4-remember-joins`, with everything of the sections above in the core. `Speed(remember_joins=...)` is new, and on by default.

**No steady clock could be had**: another program was busy on the same laptop, and the processor moved between about 2.5 and 4 GHz. So in the first tables every row
has a process of its own, held to the same processor, and the rows take turns, 64 walkers at a time. Format 4.0 takes its turns among them.
The rows of a table compare to within a few percent. The times themselves do not compare with those of the sections above.

**Run it again**: `PYTHONPATH=src taskset -c 2 python benchmarks/time_batches.py /tmp/format4` (about ten minutes; its top says how to get format 4.0), and
`PYTHONPATH=src taskset -c 2 python benchmarks/time_rules.py series remembered` (about half an hour).

**A walker whose parts are all new takes as long as format 4.0 took in a batch. One whose parts come back takes a third of that.** Means over 1,024 walkers
of 6 nodes, in milliseconds a walker. "All different" and "from short lists" are as in the section above.

| | All different, up to joints | All different, every schema | From short lists, up to joints | From short lists, every schema |
|---|---|---|---|---|
| The reference: modules loaded every run, nothing remembered | 32.7 | 35.5 | 32.3 | 36.2 |
| Modules loaded once | 15.2 | 16.4 | 14.9 | 16.7 |
| Types remembered too | 12.9 | 13.9 | 5.1 | 5.0 |
| **Joins remembered too (the defaults)** | **12.1** | **13.1** | **4.1** | **4.2** |
| The defaults with `remember_continuous=False` | 11.4 | 12.2 | 11.3 | 12.7 |
| Format 4.0, read and resolved 64 at a time | 12.0 | | | |

- **Format 4.0 is the 17 ms of the sections above**, measured again beside the rest. In batches of 1,024 it is 1 to 2% faster than in batches of 64. It remembers
  nothing, so walkers whose parts come back should take it as long. Alone, and not in a batch, a walker took it 24 to 29 ms the same evening.
- **Joins save 0.8 to 1.0 ms a walker**, most of it from `graph.fits_its_type`. They do so also where all lengths differ, since whether two ports fit does not depend on a length.
- **When no length ever comes back, `remember_continuous=False` is the fastest**, by 0.7 to 0.9 ms: what is kept of a part is never used.
  It still keeps joins that read only port types. When lengths do come back it is nearly three times as slow as the defaults.

Megabytes that the 1,024 walkers add to one open space, each in a process of its own, up to joints:

| | All different | Types kept | From short lists | Types kept | Answers about joins kept |
|---|---|---|---|---|---|
| The reference | 2.2 | 0 | 2.2 | 0 | 0 |
| Modules loaded once | 2.4 | 0 | 2.4 | 0 | 0 |
| Types remembered too | 36.8 | 5,000 | 0.4 | 22 | 0 |
| **Joins remembered too (the defaults)** | 36.8 | 5,000 | 0.6 | 22 | 5 |
| The defaults with `remember_continuous=False` | 1.9 | 6 | 1.9 | 6 | 5 |

Joins add almost nothing here: a walker's five joins are the same five every time. A space whose joins read lengths keeps more, up to `max_remembered` answers.

By size, with every schema, median of 30 robots in milliseconds a robot. Here all rows are in one process, which makes each a little slower.

| All different | 6 nodes | 10 nodes | 17 nodes | 50 nodes |
|---|---|---|---|---|
| The reference | 35.3 | 51.8 | 84.4 | 220.0 |
| Modules loaded once | 17.1 | 26.5 | 45.6 | 123.9 |
| Types remembered too | 14.4 | 21.2 | 36.9 | 105.5 |
| **Joins remembered too (the defaults)** | **13.6** | **19.7** | **34.7** | **99.0** |
| The defaults with `remember_continuous=False` | 12.9 | 18.5 | 32.4 | 91.4 |

| Seen before | 6 nodes | 10 nodes | 17 nodes | 50 nodes |
|---|---|---|---|---|
| The reference | 35.3 | 52.1 | 83.0 | 218.5 |
| Modules loaded once | 17.1 | 26.6 | 44.3 | 123.9 |
| Types remembered too | 5.4 | 7.8 | 12.5 | 33.6 |
| **Joins remembered too (the defaults)** | **4.4** | **6.5** | **9.9** | **26.0** |
| The defaults with `remember_continuous=False` | 12.9 | 18.9 | 32.3 | 90.0 |

Where the time goes now, from the profiler. Self times of one walker up to joints, in milliseconds (calls), with the clocks. Means over 300 walkers, half of them with the clocks:

| Part | Nothing remembered | The defaults, all different | The defaults, from short lists |
|---|---|---|---|
| rules | 4.67 (15) | 2.79 (14) | 0.74 (2) |
| core: reading and checking values | 3.89 (319) | 2.53 (150) | 0.47 (19) |
| core: starting Starlark runs | 2.48 (62) | 2.08 (53) | 0.28 (4) |
| constraints | 1.95 (5) | 1.90 (5) | 1.84 (2) |
| core: the robot's entries, and the rest | 1.35 (1) | 1.65 (1) | 0.61 (1) |
| core: answers to Starlark | 1.07 (212) | 0.74 (129) | 0.42 (91) |
| core: answers to installed Python | 0.56 (136) | 0.43 (94) | 0.14 (32) |
| installed Python | 0.44 (24) | 0.34 (14) | 0.15 (1) |
| expressions | 0.43 (23) | 0.43 (23) | 0.00 (0) |
| checks on values | 0.25 (19) | 0.16 (11) | 0.00 (0) |
| core: calling rules, checks, constraints, changes | 0.19 (39) | 0.17 (30) | 0.06 (4) |
| **Sum of the parts** | 17.28 | 13.22 | 4.72 |
| Measured, with the clocks | 17.29 | 13.24 | 4.73 |
| Measured, without the clocks | 15.56 | 11.98 | 4.35 |

**What is left when everything was seen before is about the whole robot**: the walker's own two constraints (`len(drives.all()) <= 1000` 1.33 ms, `graph.is_tree()` 0.50 ms),
two rules on the robot (`frames.one_root_a_piece` 0.46 ms, `graph.port_once` 0.27 ms), its layout, and going over its entries. Reuse between robots cannot save
those, as they depend on all of the robot.
