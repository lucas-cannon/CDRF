---
title: Expressions are not code
tags: [leaf]
---
## Decision in CDRF 4.0
Expressions use Starlark, including reusable functions in hash-pinned `.star` files. CDRF does
not execute source as Python. The old custom arithmetic grammar is removed.

Authors are trusted. The host supplies graph queries and numerical helpers, and permits only
declared module loads. Filesystem/network access, native/Python imports, clocks and randomness
are unavailable. Cooperative cancellation and application limits guard accidental runaways;
this is not hostile-code isolation or a hard memory sandbox.

See [[Core/Expressions|Expressions]] and [[Specification/02 Values|the language profile]].

**In format 5.0** this stands. Reusable functions moved from a space's own modules into
[[Specification/11 Schemas|schemas]]: a schema's rules and functions are Starlark too, and no file ever says which Python
to run.

## Relates To
- [[Decisions/index|Decisions]]: parent
- [[Core/Expressions|Expressions]]: what they are
