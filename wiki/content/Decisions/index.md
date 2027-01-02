---
title: Decisions
summary: "The choices that shape CDRF: what was chosen, why, and what it costs."
order: 5
---
Each page has one choice, its reasons and its price, so that nobody undoes it by accident.

<!-- children -->
- [[Decisions/A small core with schemas|A small core with schemas]]: The core knows no parts, joints or masses. Schemas define them, and a file names the schemas it uses.
- [[Decisions/Edge types are permissions|Edge types are permissions]]: Parts may join only where the space has an edge type for it. Nothing is inferred from shapes or names.
- [[Decisions/Expressions are Starlark, not Python|Expressions are Starlark, not Python]]: Formulas, rules and functions in a file are Starlark, which reaches nothing outside the file. A file never brings Python.
- [[Decisions/One-way conversion|One-way conversion]]: Simulator files are written from CDRF and never read back: the CDRF file is the source.
- [[Decisions/Sidecar, not embedding|Sidecar, not embedding]]: What a simulator's file can't hold goes in a JSON file beside it, not in extra tags inside it.
<!-- /children -->
