---
title: Patterns
tags: [leaf]
---
> **Lives in:** the [[Concepts/Space/index|space]].

## Summary
A pattern names one or many types at once. The walker's rule about knees applies to one type, which it names:

```json
{"on": {"node": ["Knee"]}, "expr": "length >= 2 * knee_radius"}
```

A rule about every foot would write `["re:Foot/.*"]`, which covers the flat foot, the ball foot and any foot added
later.

## Details
| Form | Matches |
|---|---|
| `"Knee"` | the type of that name |
| `"re:Foot/.*"` | every type whose *whole* name matches the regex |

A field that takes patterns takes a list of them, and selects what any of them matches. They are used for:

- the types a [[Constraints|constraint]] is checked on;
- the node or edge types that can play a role of a [[Concepts/Space/Hyperedge types/index|hyperedge type]];
- the pairs of node types that never collide ([[Concepts/Space/Collision|Collision]]);
- a schema's functions and rules, as in `graph.nodes(["re:Foot/.*"])`.

A type's name may contain `/`, so a family can share a prefix (`Foot/Flat`, `Foot/Ball`) and a regex picks the family.

**Not for joins.** Which parts an edge type joins is said by [[Ports|port types]], which are compared letter for
letter and never matched as patterns.

### In format 4.0
Format 4.0 had two more forms, and used patterns for the ends of edge types. Neither form is in format 5.0:

- `"@feet"`: a **group**, a named list of patterns among the space's parameters.
- `"#motor"`: every type carrying that **tag**, a word its author put in the type's `tags`. Tags were never changed by
  a robot, had no built-in meaning, and counted in the space hash.

A list of patterns, or a `re:` over names, says the same.

## Rules
- A pattern that matches nothing is refused: a typo is caught when the space is read.
- Regexes use only syntax Python and JavaScript share: literals, `.`, `[…]`, `\d \w \s`, anchors,
  `* + ? {m,n}`, alternation and non-capturing groups.

## Reference
- [[Specification/02 Values#3.4 Patterns|§3.4 Patterns]]
- [[Specification/03 Space and parameters#4.3 What format 4.0 had and this leaves out|§4.3 What format 4.0 had]]: groups
  and tags

## Relates To
- [[Concepts/index|Concepts]]: parent
- [[Constraints]] · [[Concepts/Space/Collision|Collision]] · [[Concepts/Space/Hyperedge types/index|Hyperedge types]]: where they are used
- [[Ports]]: how joins are allowed instead
