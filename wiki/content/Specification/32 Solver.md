---
title: "§35 Solver"
tags: [leaf]
---
<!-- wiki -->
## Summary
The `solver` schema: how a simulator should step the robots of a space, in terms that simulators share. A space states these when its robots
were designed with them, since another step or integrator can give another result.
<!-- /wiki -->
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

<!-- snippet: examples/schemas/solver.json | space.solver -->
```json
"solver": {
  "timestep": 0.002,
  "integrator": "implicit",
  "stage": {"mass": 1e-5, "inertia": 1e-10}
}
```
<!-- /snippet -->

1. What is left out is not written: the simulator, or the scene that the robot is put into, decides.
2. A simulator that lacks an integrator of the kind stated **must not** use another without a report (§11.4).
3. These are in the space hash (§12), as all of a space's data is. A study that varies them leaves them out and sets them in its scene.
4. Gravity, the floor and what surrounds the robot are the scene's, not the robot's. What only one simulator understands has no place here.
<!-- wiki -->

## Relates To
- [[Specification/index|Specification]]: parent
- [[Specification/09 Converters|§11 Converters]]: how each setting is written
<!-- /wiki -->
