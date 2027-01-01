---
title: Pipeline
tags: [node]
---
## Summary
What happens to a CDRF file on its way to a simulator. It is **read** against a set of schemas and checked, its robots
are laid out from their roots, and a **converter** writes one of them as a simulator's file plus a sidecar. MJCF
(MuJoCo) is the only target on this branch.

```
walker.cdrf ──read──▶ model ──────────────▶ robot ──layout──▶ trees ──convert──▶ walker.xml + walker.xml.json
               (schemas, types, rules,     (values worked    (one for each      (MJCF, and what it
                constraints, space hash)    out when asked)   separate piece)    could not hold)
```

## Details
- **Read.** `cdrf.read` chooses the schemas, checks every value against its type, runs the schemas' rules and the
  space's [[Constraints]], and gives a model that holds the space and its robots. Anything wrong is refused, each
  problem with its place in the file.
- **[[Resolve|Values worked out]].** Every default, expression and change by another schema is applied before anybody
  sees a value. Nothing after this step meets an expression.
- **[[Layout]].** Where every part is at rest, starting from the [[Root|roots]].
- **[[Pipeline/Converters/index|Converters]].** Each writes one simulator's file and a [[Sidecar]] reporting what
  it couldn't hold.
- **[[Space hash]].** Alongside: how a space's identity is computed, so a robot can name exactly the space it
  came from.
- **[[Importers]].** The other way, once: a MuJoCo or URDF robot to a starting `.cdrf`. They are of format 4.0 and not
  on this branch.

Conversion is one way at runtime: no run reads a simulator file. See [[One-way conversion]].

## Contains
- [[Resolve]]: reading a file, and working its values out
- [[What is remembered]]: what one robot leaves for the next, and what is always done again
- [[Layout]]: where every part is, from the roots
- [[Space hash]]: a space's identity
- [[Pipeline/Converters/index|Converters]]: MJCF, and format 4.0's VSim and URDF
- [[Importers]]: format 4.0's way from an existing robot to a starting file

## Relates To
- [[index|CDRF Wiki]]: parent
- [[Python API]]: these steps as calls
- [[Command line]]: these steps as commands
