---
title: Assets
tags: [leaf]
---
> **Lives in:** the [[Concepts/Space/index|space]], under `files`.

## Summary
Assets are the files a space needs besides itself: meshes, textures, and the schemas of its own. Each is listed with a
hash of its bytes, so swapping a mesh for a different one changes the space's identity.

An illustration (the walker uses no files):

```json
"files": {"meshes/knee.obj": "sha256:3b7e…", "schemas/wiring.json": "sha256:90ac…"}
```

## Details
- **Paths** are relative to the `.cdrf` file, use `/`, are never absolute and never contain `..`. A space and its
  files travel as one folder.
- **Used by path.** A [[Concepts/Space/Node types/Body/Shapes|shape]] names a mesh by its path in this table, as does the entry of a schema that the
  space brings.
- **Meshes** carry geometry only. Mass comes from a density times the mesh's volume, or is stated: see
  [[Mass and inertia]].
- **Keeping the hashes right.** `cdrf files F` writes the present hash of every file into the table. The space's own
  hash then changes, and its robots must name the new one.

Format 4.0 called the table `assets`.

## Rules
- Every file the space uses must be listed, and its SHA-256 must match. A missing file or wrong hash is refused.

## In simulators
The MJCF converter reads STL, OBJ and MSH meshes and writes each at its own path beside the output. MuJoCo reads only
binary STL, so a text STL is written as a binary one under a new name. The converters for VSim and URDF are not on
this branch.

## Reference
- [[Specification/03 Space and parameters#4.2 Files table|§4.2 Files table]]

## Relates To
- [[Concepts/Space/index|Space]]: parent
- [[Concepts/Space/Node types/Body/Shapes|Shapes]]: where meshes are used
- [[Space hash]]: files enter it through their hashes
- [[Command line]]: `cdrf files`
