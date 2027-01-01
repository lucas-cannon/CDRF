---
title: Where
tags: [leaf]
---
> **Format 4.0.** Format 5.0 has no `where`. This page describes that of format 4.0. In the new form a
> [[Constraints|constraint]] on an edge type does the same, reading the parts at its ends by the ends' names:
> `{"on": {"edge": ["thumb_tip"]}, "expr": "finger.mount == 'up'"}`. Links to other pages lead to the new form.

> **Lives in:** the [[Concepts/Space/index|space]], on an [[Concepts/Space/Edge types/index|edge type]].

## Summary
`where` makes an edge type conditional on the parts' settings. A hand might have fingers that mount either upright
or sideways, and only upright ones may take a thumb tip (an
illustration):

```json
"edge_types": {"thumb_tip": {"parent": "Finger", "child": "Tip/Thumb", "where": "parent.mount == 'up'", …}}
```

## Details
- `where` is a boolean [[Expressions|expression]]. It reads the edge type's own features, `parent.<f>` and
  `child.<f>`, and [[Parameters]].
- Absent, the edge type always applies.
- With a [[Patterns|pattern]] end, `where` may read only features every matched type has.

## Rules
- A graph edge whose `where` is false is invalid.

## Reference
- [[Reference/05 Materials and edge types#7.2 Edge types|§7.2 Edge types]]

## Relates To
- [[Concepts/Space/Edge types/index|Edge types]]: parent
- [[Expressions]]: what `where` is written in
