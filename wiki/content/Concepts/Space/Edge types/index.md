---
title: Edge types
tags: [node]
---
> **Lives in:** the [[Concepts/Space/index|space]]. An edge type is a *permission*; an [[Edges|edge]] of a robot is one use
> of it.

## Summary
An edge type is a permitted join between two kinds of port: "this sort of port may be joined to that sort, and this is
how the joint between them moves." If no edge type allows a connection, a robot can't have it. That's what keeps a
design search from building nonsense.

In the walker, three rules say everything about how it goes together:

- a knee may hang off any of the torso's slots, and it swings,
- a knee may hang off another knee,
- any foot may go on the end of a knee, on a hinge that a motor in the knee turns.

Cut down to who may join whom:

```json
"edge_types": {
  "torso_knee": {"graph": {"ends": {"torso": {"port_type": ["slot"]},     "leg":   {"port_type": ["knee_in"]}}}, …},
  "knee_knee":  {"graph": {"ends": {"upper": {"port_type": ["knee_out"]}, "lower": {"port_type": ["knee_in"]}}}, …},
  "knee_foot":  {"graph": {"ends": {"knee":  {"port_type": ["knee_out"]}, "foot":  {"port_type": ["foot_in"]}}}, …}
}
```

Then each edge in the walker names the rule it follows:

```json
"e0": {"type": "torso_knee", "graph": {"ends": {"torso": {"node": "torso", "port": "slot0"}, "leg": {"node": "l0", "port": "in"}}}}
```

## Details
- **Two ends.** An edge type names its two ends and lists, for each, the [[Ports|port types]] it takes. The ends have
  names and no order: neither is a parent.
- **Adding a part.** A new foot needs only a port of type `foot_in`. No edge type changes.
- **How they sit.** `frames.ends` places the port at each end in the **join frame**, the edge's own. Left out, the two
  ports coincide, axes and all. An illustration, a knee bent by 30°:
  `"frames": {"ends": {"lower": {"rpy": [0, "${pi/6}", 0]}}}`.
- **How they move.** `joints` gives the join one joint or several in series; without it the join is rigid. Limits,
  damping, springs and [[Concepts/Space/Node types/Drives|Drives]] are in schemas beside it. See [[Concepts/Space/Edge types/Joints|Joints]].
- **Whether they touch.** `"collision": {"collide": true}` lets the two parts collide. By default they don't.
- **Only for some settings.** A join that depends on the parts' features is restricted by a [[Constraints|constraint]]
  on the edge type, which reads `lower.length` and the like.

Edge types also take their own [[Features]], set on each edge.

**Pose.** With `P` the pose of each end's port on its part and `E` that of each end in the join frame, part 2's frame
in part 1's, at rest, is

```
T = P₁ · E₁⁻¹ · E₂ · P₂⁻¹
```

Joints act between `E₁⁻¹` and `E₂`, in the join frame.

**More than one match.** Two edge types may both take the same pair of ports. That's allowed: the edge's `type` picks
one.

## Rules
`cdrf check` refuses:

- an end that takes a port type no port has, e.g. a typo like `"knee_inn"`,
- an edge whose port is not of a type its end takes,
- a port with two edges on it,
- joints in series whose `order` doesn't list each once,
- a drive, limit or spring of a joint the type doesn't have.

## In simulators
In MJCF, from the [[MJCF converter]]:

| | Written as |
|---|---|
| rigid edge | one body, unless the further part has sensors that need its own or [[Reference/31 Rigid merging\|rigid merging]] says no |
| one joint | a joint |
| joints in series | the same, with a stage body between each two |
| an edge that closes a loop | refused, naming the edge |

How `collide` carries over is on [[Concepts/Space/Collision|Collision]]. The converters for VSim and URDF are not on this branch.

## Reference
- [[Reference/08 Graph#10.2 Ends|§10.2 Ends]]
- [[Reference/15 Frames#18.2 Ports, joins and anchors|§18.2 Ports, joins and anchors]] ·
  [[Reference/23 Joints|§26 Joints]]

## Contains
- [[Concepts/Space/Edge types/Joints|Joints]]: how a join moves
- [[Compliance]]: format 4.0's springs on the locked axes
- [[Where]]: format 4.0's conditions on an edge type

## Relates To
- [[Concepts/Space/index|Space]]: parent
- [[Edges]]: one use of an edge type, in a robot
- [[Ports]]: what edge types join
- [[Concepts/Space/Node types/Drives|Drives]]: motors, on the edge type whose joint they drive
- [[Edge types are permissions]]: why joins are listed, not inferred
