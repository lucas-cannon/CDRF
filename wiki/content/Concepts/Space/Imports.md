---
title: Imports
tags: [leaf]
---
> **Format 4.0.** Format 5.0 has no imports yet. This page describes those of format 4.0. They can be added later
> without breaking a file ([[Reference/03 Space and parameters#4.3 What format 4.0 had and this leaves out|§4.3]]).
> Links to other pages lead to the new form.

> **Lives in:** the [[Concepts/Space/index|space]].

## Summary
An import lets one space use another's parts. A hand space can import a finger space and use its phalanges as
`acme.Proximal`, so the fingers are written once and shared. An illustration (neither example imports anything):

```json
"imports": {"acme": {"name": "acme/fingers", "hash": "sha256:…", "path": "../fingers.cdrf"}}
```

## Details
- The alias (`acme`) prefixes everything the import brings: node, edge and hyperedge types (`acme.Name`), groups
  (`@acme.group`), materials and parameters (`acme.param`).
- The import names the other space by **name and hash**, so the exact version is pinned. `path` is a hint for
  where to find it, relative to this file; a reader may also find it by name and hash.
- Imported types keep their own scope: their expressions read *their* space's parameters.
- Imported constraints still apply.

## Rules
- The imported space must hash to `hash`, or it is refused.
- Import cycles are refused.
- `path` is left out of the hash: moving a file doesn't change the space.

## Reference
- [[Reference/03 Space and parameters#4.3 What format 4.0 had and this leaves out|§4.3]]: what is left of them in the
  spec

## Relates To
- [[Concepts/Space/index|Space]]: parent
- [[Space hash]]: how the import is pinned
- [[Patterns]]: `alias.Name` and `@alias.group`
