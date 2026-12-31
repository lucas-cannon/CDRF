---
title: "§1–2 Terms and files"
tags: [leaf]
---
<!-- wiki -->
## Summary
The words the spec uses, and what a `.cdrf` file is: its top-level keys, units, frames and identifiers.
Plain-words versions: [[Glossary]], [[Frames and units]].
<!-- /wiki -->
## 1. Terms

| Term | Meaning |
|---|---|
| **Space** | the catalogue robots are drawn from: types, parameters, constraints, and the files they use |
| **Robot** | one robot from a space, held by name in a file's `graphs` |
| **Schema** | a definition of one sort of data: which fields it puts on which elements, and the rules they keep (§14) |
| **Field** | one named value a schema defines |
| **Set** | the schemas one reading of a file uses (§14.6) |
| **Builds on** | a schema builds on another when it uses that one's values, elements or functions |
| **Element** | what data attaches to: a type, an instance, a robot, or the space |
| **Section** | a map of elements of one kind, such as `node_types` or `nodes`; schemas declare them |
| **Type** / **instance** | a kind of element, in the space / one element of a type, in a robot |
| **Node type** / **node** | a kind of part / one part (§10) |
| **Edge type** / **edge** | a permitted join between two ports / one join (§10) |
| **Hyperedge type** / **hyperedge** | a kind of relation over several nodes or edges / one relation (§10) |
| **Port** | a named place on a node type where an edge attaches (§10) |
| **End** | one of the two sides of an edge; the two have names and no order (§10) |
| **Role** / **member** | a named place in a hyperedge type / the node or edge that fills it in a hyperedge (§10) |
| **Feature** | a named knob on a type, which each instance may set (§3.3) |
| **Parameter** | a named knob of the whole space, which each robot may set (§5) |
| **Component** | a named group of parts on a robot (§17) |
| **Converter** | a program that writes a robot as a simulator file |

---

## 2. Files

A `.cdrf` file is UTF-8 JSON (RFC 8259) whose top level has:

| Field | Value | Default | Meaning |
|---|---|---|---|
| `cdrf` **req** | `"5.0"` | — | format version |
| `meta` | `description`, `authors`, `license`, `url` | — | about the file; not part of the space hash |
| `schemas` | name → schema entry (§14.6) | `{}` | the schemas only the robots use |
| `space` | a space (§4) | — | the types robots are made of |
| `graphs` | name → robot (§2.1) | `{}` | robots, each by a name unique in the file |

1. At least one of `space` and `graphs` **must** be present, and `graphs` alone **must not** be empty.
2. Every robot in a file is from the same space. In a file without a `space`, every robot **must** give the same
   `space.path`.
3. An unknown key is refused everywhere, and so is a name given twice in one object.
4. A whole number is at most 2^53 − 1 in size, and any other number is finite. Text holds no NUL.
5. **Units** are SI: m, kg, s, rad, N, N·m, Pa. Angles are radians.
6. A reader **must** report every problem it can find, each with its place in the file as a JSON Pointer (RFC 6901). It
   **may** stop where the rest can't be judged: a space that is wrong stops it before the robots.

### 2.1 Robots

| Field | Value | Default | Meaning |
|---|---|---|---|
| `space.name` **req** | string | — | the space's name |
| `space.hash` **req** | `sha256:…` (§12) | — | the space's hash |
| `space.path` | relative path | — | where the space is, when it is not in this file |
| `description` | text | — | documentation |
| `parameters` | name → value | each `default` | the robot's parameters (§5) |
| *section* | id → instance | `{}` | the instances of a kind, such as `nodes` (§10) |
| *schema* | the schema's fields | — | a schema's data about the whole robot |

An **instance** has:

| Field | Value | Default | Meaning |
|---|---|---|---|
| `type` **req** | a type's name | — | what it is one of |
| `features` | name → value | each `default` | its features (§3.3) |
| `description` | text | — | documentation |
| *schema* | the schema's fields | — | a schema's data about this instance, and the fields its type leaves to it (§3.5) |

1. The space's name and hash **must** match the space.
2. A robot's data holds plain values, never expressions (§3.1).
3. Nothing in a robot changes the space hash.

### 2.2 Frames

A frame is an object. No schema uses one yet; the `frames` schema will.

| Field | Value | Default | Meaning |
|---|---|---|---|
| `xyz` | 3 numbers, m | `[0, 0, 0]` | origin |
| `rpy` | 3 numbers, rad | identity | fixed-axis X then Y then Z (URDF): `R = Rz(yaw)·Ry(pitch)·Rx(roll)` |
| `quat` | `[x, y, z, w]`, unit norm within 1e-6 | identity | rotation; instead of `rpy` |

A frame given *in* frame F maps coordinates in the new frame to coordinates in F.

### 2.3 Identifiers

| What | Form |
|---|---|
| robots, instances, and what a schema names in a map (ports, ends, roles, components) | `[A-Za-z0-9_-]+` |
| types | `[A-Za-z0-9_/-]+` |
| features, parameters, schemas | `[A-Za-z_][A-Za-z0-9_]*` |

Each is unique in its own map. An end's name **must** also have a feature's form, since expressions read through it (§3.2).

<!-- wiki -->

## Relates To
- [[Reference/index|Reference]]: parent
- [[Glossary]]: the same terms, in plain words
- [[Frames and units]]: what frames mean, with examples
- [[Reference/11 Schemas|§14 Schemas]]: what a schema is
<!-- /wiki -->
