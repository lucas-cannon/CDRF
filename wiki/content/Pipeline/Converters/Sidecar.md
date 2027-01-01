---
title: Sidecar
tags: [leaf]
---
## Summary
No simulator file can hold everything CDRF can describe. The sidecar is a small JSON file written next to the
output (`walker.xml` → `walker.xml.json`) that reports what was lost or changed. A slice of the walker's MJCF sidecar:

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
- **`features`**: the value of every [[Features|feature]], by element. Format 4.0 had only the user's own, as `user_features`.
- **`robot`**, **`space`**: which robot it is, and the space it came from.
- **`tags`** *(4.0)*: when any element has tags, maps `nodes`, `edges` and `hyperedges` to their original graph-element ids
  and sorted qualified tag names. Kind separation keeps equal ids distinct; merged nodes retain separate entries.
  Tag-free outputs omit this field. Tags are retained metadata and do not cause strict conversion to fail.

## Rules
- A converter prefers, in order: native; sidecar with a helper; emulate and report; drop and report.
- With `--strict`, emulating or dropping refuses the conversion instead; defaults are still allowed.

## Reference
- [[Reference/09 Converters#11.4 What the target cannot hold|§11.4 What the target cannot hold]]

## Relates To
- [[Pipeline/Converters/index|Converters]]: parent
- [[Sidecar, not embedding]]: why it's a separate file
