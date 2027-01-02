---
title: "§4–5 Space and parameters"
tags: [leaf]
---
<!-- wiki -->
## Summary
The space object, the types in it, the table of files it uses, what format 4.0 had that this one leaves out, and parameters.
Plain-words versions: [[Concepts/Space/index|Space]], [[Assets]], [[Parameters]].
<!-- /wiki -->
## 4. Space
<!-- wiki -->
What this is → [[Concepts/Space/index|Space]]
<!-- /wiki -->

```json
"space": {"name": "…", "schemas": {…}, "files": {…}, "parameters": {…}, "constraints": […],
          "node_types": {…}, "edge_types": {…}, "hyperedge_types": {…}}
```

| Field | Value | Default | Meaning |
|---|---|---|---|
| `name` **req** | string without spaces | — | label for this space (below) |
| `description` | text | — | documentation |
| `schemas` | name → schema entry (§14.6) | `{}` | the schemas the space's data uses |
| `files` | path → hash (§4.2) | `{}` | the files the space uses |
| `parameters` | name → parameter (§5) | `{}` | knobs of the whole space |
| `constraints` | list (§9.2) | `[]` | rules every robot keeps |
| *section* | name → type (§4.1) | `{}` | the types of a kind, such as `node_types` (§10) |
| *schema* | the schema's fields | — | a schema's data about the whole space |

A space is identified by its name together with its hash (§12).

### 4.1 Types

A type, in any section, has:

| Field | Value | Default | Meaning |
|---|---|---|---|
| `features` | name → feature (§3.3) | `{}` | the knobs each instance may set |
| `description` | text | — | documentation |
| *schema* | the schema's fields | — | a schema's data about this type |

Everything else that can be said of a type comes from a schema, under that schema's name:

```json
"Knee": {"features": {"length": {"type": "real", "min": 0.01, "max": 0.08, "default": 0.05, "unit": "m"}},
         "graph": {"ports": {"in": {"type": "knee_in"}, "out": {"type": "knee_out"}}}}
```

### 4.2 Files table
<!-- wiki -->
What this is → [[Assets]]
<!-- /wiki -->

```json
"files": {"meshes/knee.obj": "sha256:3b7e…", "schemas/wiring.json": "sha256:90ac…"}
```

1. Every file the space uses **must** be listed, with the lower-case hex SHA-256 of its bytes: meshes, and the JSON
   and Starlark of the space's own schemas. `cdrf files` writes the hashes.
2. A path is relative to the `.cdrf` that lists it, uses `/`, and never holds a `..` segment. A space and its files are
   shared as one folder.
3. A missing file or a wrong hash is refused.

### 4.3 What format 4.0 had and this leaves out

| In 4.0 | Now |
|---|---|
| `modules`, `measurements` (Starlark files a space brings) | the space's own schema, whose functions constraints call (§14.5) |
| `assets` | `files` (§4.2) |
| `imports` (types of another space) | none yet |
| `extends`, `overrides` (a space derived from another) | none yet |
| namespaces (`"group": [{…}]`) | none yet; a type's name may hold `/` |
| `@groups` and `#tags` in patterns | a list of patterns, or `re:` over names |
| `shared` features (one value per type in a robot) | a parameter |
| fixed features (`value`) | a literal where it is used |
| `config` | none |

Each marked "none yet" can be added without breaking a file.

---

## 5. Parameters
<!-- wiki -->
What this is → [[Parameters]]
<!-- /wiki -->

A parameter is a knob of the whole space, declared as a feature is (§3.3). A robot sets it in its own `parameters`.

```json
"parameters": {"scale": {"type": "real", "min": 0.5, "max": 2, "default": 1}}
```
<!-- wiki -->

## Relates To
- [[Specification/index|Specification]]: parent
- [[Concepts/Space/index|Space]] · [[Not yet ported from format 4.0|imports]] · [[Assets]] · [[Parameters]]: in plain words
- [[Specification/11 Schemas|§14 Schemas]]: where everything else on a type comes from
<!-- /wiki -->
