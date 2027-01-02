---
title: Sidecar
tags: [leaf]
---
## Summary
The sidecar is a JSON file written next to a converter's output (`walker.xml` → `walker.xml.json`), reporting what the
target couldn't hold. No simulator file can hold everything CDRF can describe. A slice of the walker's MJCF sidecar:

```json
{"cdrf": "5.0", "target": "mjcf", "robot": "walker",
 "space": {"name": "examples/walker", "hash": "sha256:8227…"},
 "applied": {},
 "features": {"nodes": {"l0": {"length": 0.05}, "f1": {"pattern": "spotted"}}},
 "report": [{"element": "nodes/torso", "what": "stage mass 1e-05 kg, inertia 1e-10 kg m²", "action": "default"},
            {"element": "edges/e0/joints/hinge", "what": "a velocity limit; MuJoCo has none", "action": "dropped"}]}
```

## Details
- **`report`**: one entry per thing defaulted, emulated or dropped, with the `element` (a path in the robot), `what` it
  was, and the `action`: `default` (a value the converter picked), `emulated` (built another way) or `dropped`.
- **`applied`**: what a runtime helper should set up through the simulator's API after
  loading. Empty today.
- **`features`**: the value of every [[Core/Values|feature]], by element.
- **`robot`**, **`space`**: which robot it is, and the space it came from. When a schema of the space isn't known,
  `space` has a `partial_hash` instead of a `hash`: see [[Core/Space hash|Space hash]].

In format 4.0 `features` held only those that no expression read, as `user_features`, and `tags` held the type tags of
every element.

## Rules
- A converter prefers, in order: native; sidecar with a helper; emulate and report; drop and report.
- With `--strict`, emulating or dropping refuses the conversion instead; defaults are still allowed.

## Reference
- [[Specification/09 Converters#11.4 What the target cannot hold|§11.4 What the target cannot hold]] ·
  [[Specification/09 Converters#11.5 The sidecar|§11.5 The sidecar]]

## Relates To
- [[Pipeline/Converters/index|Converters]]: parent
- [[Sidecar, not embedding]]: why it's a separate file
