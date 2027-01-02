---
title: Expressions are Starlark, not Python
summary: "Formulas, rules and functions in a file are Starlark, which reaches nothing outside the file. A file never brings Python."
order: 3
---
**The choice.** [[Core/Expressions|Expressions]], and the rules and functions of schemas, are written in Starlark, a small
language that looks like Python. A file never says which Python to run.

| Starlark in a file has | It has no |
|---|---|
| numbers, text, lists, `if`, `for`, functions | files or network |
| what schemas offer, such as `graph.is_tree()` | clock or random numbers |
| | Python imports |

## Why
- The same file gives the same values every time.
- Opening somebody's file doesn't run their Python.
- A real language has functions, so a rule can be as long as it needs to be.

## What it costs
- No `numpy`. Heavy work, such as the mass of a mesh, is in a schema's Python, which has to be
  [[Guides/Writing a schema|installed]].
- It guards against accidents, not attacks. [[Core/Reading a robot|Limits]] stop a run that takes too long, but it is not a
  sandbox for hostile files.
