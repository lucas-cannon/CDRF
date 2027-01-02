---
title: "§1–2 Terms and files"
tags: [leaf]
---
<!-- wiki -->
## Summary
The words the spec uses, and what a `.cdrf` file is: its top-level keys, units and identifiers.
Plain-words versions: [[Concepts/Glossary|Glossary]], [[Frames and units]].
<!-- /wiki -->
## 1. Terms

| Term | Meaning |
|---|---|
| **Space** | the catalogue robots are drawn from: types, parameters, constraints, and the files they use |
| **Robot** | one robot from a space, held by name in a file's `robots` |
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
| **Anchor** | where a node is held to the world (§18) |
| **Join frame** | an edge's own frame, in which the ports at its two ends sit (§18) |
| **Root** | the node a separate piece of a robot is laid out from; the file marks it (§18) |
| **At rest** | with every joint at zero (§18) |
| **Component** | a named group of parts on a robot (§17) |
| **Joint** | one way two joined parts, or a part and the world, can move against each other (§26) |
| **Zero offset** | how far a joint has moved from the pose its ends are written in when it reads 0 (§26) |
| **Drive** | what drives a joint, such as a motor (§30) |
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
| `robots` | name → robot (§2.1) | `{}` | robots, each by a name unique in the file |

1. At least one of `space` and `robots` **must** be present, and `robots` alone **must not** be empty.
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

1. The space's name and hash **must** match the space. A reader that can't work the hash out says so (§12, rule 8).
2. A robot's data holds plain values, never expressions (§3.1).
3. Nothing in a robot changes the space hash.

### 2.2 Frames

The core has no geometry. Positions, rotations and frames are the `frames` schema's (§18).

### 2.3 Identifiers

| What | Form |
|---|---|
| robots, instances, and what a schema names in a map (ports, ends, roles, components) | `[A-Za-z0-9_-]+` |
| types | `[A-Za-z0-9_/-]+` |
| features, parameters, schemas | `[A-Za-z_][A-Za-z0-9_]*` |

Each is unique in its own map. An end's name **must** also have a feature's form, since expressions read through it (§3.2).

<!-- wiki -->

## Relates To
- [[Specification/index|Specification]]: parent
- [[Concepts/Glossary|Glossary]]: the same terms, in plain words
- [[Frames and units]]: what frames mean, with examples
- [[Specification/15 Frames|§18 Frames]]: the schema for them
- [[Specification/11 Schemas|§14 Schemas]]: what a schema is
<!-- /wiki -->
