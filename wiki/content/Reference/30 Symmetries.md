---
title: "§33 Symmetries"
tags: [leaf]
---
<!-- wiki -->
## Summary
The `symmetries` schema: the turns that leave a part the same. With them a search can tell that two ways of attaching a
part, such as a square plate and the same plate a quarter turn round, make one robot and not two.
<!-- /wiki -->
## 33. Symmetries

`symmetries` is a standard schema (§14), version 1.0. It builds on `graph` and `frames`. A part has a **symmetry** when some turn
leaves it the same: the same shape and mass, with a port wherever there was one. The author says so; only the ports are
checked (§33.2).

### 33.1 Fields

On a node type:

| Field | Value | Default | Meaning |
|---|---|---|---|
| `symmetries.turns` | list | `[]` | the part is the same after one `order`-th of a full turn about an axis |
| `symmetries.turns.*.axis` **req** | direction | — | the axis, in the node frame |
| `symmetries.turns.*.through` | point | `[0, 0, 0]` | a point the axis passes through, in the node frame |
| `symmetries.turns.*.order` **req** | integer ≥ 2 | — | how many times the part looks the same in a full turn |
| `symmetries.round` | list | `[]` | the part is the same after *any* turn about an axis |
| `symmetries.round.*.axis` **req** | direction | — | the axis, in the node frame |
| `symmetries.round.*.through` | point | `[0, 0, 0]` | a point the axis passes through, in the node frame |

```json
"Plate": {"symmetries": {"turns": [{"axis": [0, 0, 1], "through": [0.01, 0.01, 0], "order": 4}]}},
"Rod": {"symmetries": {"round": [{"axis": [0, 0, 1]}],
                       "turns": [{"axis": [1, 0, 0], "through": [0, 0, "${length/2}"], "order": 2}]}}
```

The plate is square. The rod is round, and its two ends are alike.

1. A part with none of this data, or with both lists empty, is not said to have no symmetry. A program treats it as having none.
2. A mirror image is not a symmetry here: no motion turns a part into its mirror image.
3. Nothing else reads this data. It changes no pose, and leaving a symmetry out makes no file wrong: a search then only
   does more work. So a file normally marks this schema as optional.

### 33.2 The motions they make

A part's **symmetry group** is every motion made by doing its turns one after another, in any order and any number of times.
A file states a few turns, and the group follows from them:

| Written | Group |
|---|---|
| nothing | the motion that moves nothing |
| turns about one axis | the turns by every multiple of 1/n, with n the least common multiple of their orders |
| turns about several axes | a finite number of motions. A plate of order 4 that may be turned over (order 2, across the first axis) has 8, a cube 24 |
| one round axis | every turn about it |
| one round axis, and turns of order 2 across it | every turn about it, and each of them after turning the part over |
| two or more round axes | every turn about the point where they cross: a ball |

1. When there is more than one axis, all of them **must** cross in one point.
2. The turns **must** fit together, making a finite number of motions unless an axis is round. Two axes of order 3 at 45° do not: their
   turns never come back to the start.
3. With exactly one round axis, every other axis **must** be at a right angle to it and have order 2.
4. Every turn **must** take each port to the place of a port of the same type (`graph.ports.*.type`; a port
   without a type goes to another without one). A port of a part with a round axis is on that axis.
5. **What is not checked is the author's to get right**: that the shape and mass are the same, and that a port lands on one facing the
   same way, since neither `graph` nor `frames` says which way a port faces. A symmetry that is not there makes a search
   drop robots that are different, without a word.
6. Points within 1e-5 m are the same point here, and directions and turns within 1e-4 rad the same direction and turn. A reader that
   multiplies the turns out **must** allow as much, or the turns of a rounded axis never close. Six digits do for a part with a few
   motions; one with many needs its axes in full, for which an expression such as `${sqrt(0.5)}` serves.
7. Turns about several axes **must not** take the axis of highest order to more than 120 places. A finite group meets this limit only when it is
   written without its turn of highest order, as two half turns that make a plate of order above 120: write that turn and one half turn instead.
   These rules are checked with the values each instance has (§14.5).

### 33.3 Telling two attachments apart

This is what the data is for. CDRF has no such test of its own, and a program may use another.

Let a part be attached to a parent in two ways, and let `A` and `B` be its frame in the parent's in each, at rest. With `P` the poses of the
ports (`frames.ports`) and `E` those of the edge's ends (`frames.ends`), for the parent's end `1` and the part's end `2`:

`A = P₁ · E₁⁻¹ · E₂ · P₂⁻¹`

1. The two put the part in the same place, as far as anybody can tell, when `A⁻¹·B` is in its symmetry group. The motion that moves
   nothing is always in it.
2. A search that is about to attach the part, with nothing on it yet, then needs only one of the two: whatever could be hung on it one way can
   be hung on it the other way, at the port that the motion takes the first port to. In two *finished* robots, what hangs on the part must
   match in that way too.
3. A schema that lets a join move, or drives it, adds its own conditions: both must move the part alike, within the same limits.
4. A search **must not** use the *parent's* symmetries in this way. Other parts may already hang on the parent, and then its other
   side is another robot.
<!-- wiki -->

`tests/attachments.py` is such a test, written against a file alone. `tests/fixtures/symmetric.cdrf` has parts to try it on:
96 attachments, 59 of them different.

## Relates To
- [[Reference/index|Reference]]: parent
- [[Reference/15 Frames|§18 Frames]]: directions, points, and the poses of ports and ends
- [[Reference/08 Graph|§10 Graph]]: ports and their types
- [[Reference/11 Schemas|§14 Schemas]]: how a schema's fields and rules work
<!-- /wiki -->
