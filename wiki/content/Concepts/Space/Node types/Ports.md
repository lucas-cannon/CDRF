---
title: Ports
tags: [leaf]
---
> **Lives in:** the [[Concepts/Space/index|space]], on a [[Concepts/Space/Node types/index|node type]]. An
> [[Edges|edge]] of a robot names the ports it uses.

## Summary
A port is a named place on a part where another part plugs in. Its **port type**, a plain word, decides what may go
there. The walker's knee has two ports, `in` at its base and `out` at its tip, so knees stack end to end:

```json
"Knee": {"graph":  {"ports": {"in": {"type": "knee_in"}, "out": {"type": "knee_out"}}},
         "frames": {"ports": {"in": {}, "out": {"xyz": ["${length}", 0, 0]}}}, …}
```

The torso has two leg sockets, `slot0` and `slot1`, both of type `slot`.

## Details
- **Two schemas.** `graph` says which ports there are and of what type; `frames` says where each is on the part, as a
  [[Frames and units|pose]] in the node frame.
- **Port types.** Each end of an [[Concepts/Space/Edge types/index|edge type]] lists the port types it takes, and that
  alone decides what fits. Ports that fit the same ends share a type, whatever parts they are on: both feet have a
  port of type `foot_in`. Ports that must be told apart, like a knee's two, have types of their own.
- **Plain text.** A port type is declared by being used, is compared letter for letter, and is never an expression. So
  which parts fit together is the same in every robot, and a search can work it out once from the space.
- **How they meet.** Two joined ports coincide, axes and all, unless the edge type's `frames.ends` says otherwise.

## Rules
- Every port states a type, and in a space with `frames` a pose.
- Each port carries at most one edge in a robot.

## In simulators
Ports are not written: a converter works out from them where each body and joint is.

## Reference
- [[Specification/08 Graph#10.1 Ports|§10.1 Ports]]
- [[Specification/15 Frames#18.2 Ports, joins and anchors|§18.2 Ports, joins and anchors]]: their poses

## Relates To
- [[Concepts/Space/Node types/index|Node types]]: parent
- [[Concepts/Space/Edge types/index|Edge types]]: which port types may join
- [[Frames and units]]: what a pose is
