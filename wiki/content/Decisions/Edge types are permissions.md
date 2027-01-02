---
title: Edge types are permissions
tags: [leaf]
---
## Summary
Which parts may join is listed explicitly, one [[Concepts/Space/Edge types/index|edge type]] per kind of join. A
graph edge is valid only against the edge type it names; nothing is inferred from shapes or ports.

## Details
- **Why.** A design search must never build a robot the space didn't allow. Listing joins makes the rule set
  checkable, and lets each join carry its own joints, mate and compliance.
- **Keeping it short.** [[Core/Values|Patterns]] (`@group`, `re:`) and [[Not yet ported from format 4.0|where]] let one edge type cover many pairs.
- **Orientation** of a part is a plain feature or port choice, not a special field.

**In format 5.0** the decision stands, and the way a join is listed has changed. An edge type names the
[[Ports|port types]] that each of its two ends takes, not node types and ports by pattern, and a
[[Core/How a schema works|constraint]] does what `where` did. An edge is still valid only against the type it names, and nothing
is inferred from shapes or from what a port is called.

## Relates To
- [[Decisions/index|Decisions]]: parent
- [[Concepts/Space/Edge types/index|Edge types]]: what they are
