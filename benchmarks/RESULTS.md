# How long the rules take on a search's robots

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
