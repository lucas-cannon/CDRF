---
title: Space hash
summary: "The identity of a space: a SHA-256 of what it means, which each of its robots names."
source:
  - src/cdrf/hashing.py
order: 6
---
A space's hash is its identity. Each robot names its space by name and hash, so it can't be read against a space that has
changed since.

```python
cdrf.read("examples/walker.cdrf").space_hash   # "sha256:8227d5e8f476…"
```

<!-- snippet: examples/walker.cdrf | robots.walker | keep space -->
```json
"walker": {
  "space": {
    "name": "examples/walker",
    "hash": "sha256:8227d5e8f476de2ba3964de0b3d50d40b7972ee04858eef749d9333cb27d414b"
  },
  …
}
```
<!-- /snippet -->

```mermaid
flowchart LR
    S["The <b>space</b><br/>of a file"] --> C["What means nothing<br/>is taken out:<br/>defaults, descriptions"]
    C --> J["Written as JSON<br/>in one fixed way<br/>(RFC 8785)"]
    J --> H(["SHA-256:<br/>sha256:8227…"])
```

## What changes it
| The same hash | Another hash |
|---|---|
| a schema's default written out | any other value |
| a `description` of a type, feature, parameter or constraint | the space's `name`, or a `unit` |
| a named set in place of its schemas | another schema, or another major version of one |
| types, features or parameters in another order | constraints in another order |
| anything in a robot, or in `meta` | a file the space uses, by its own hash |

The rules of the schemas that come with `cdrf` aren't in it: their name and major version stand for them. A schema that the
space brings is one of its files, so it counts.

## When a schema is missing
A default can only be left out by a program that knows it. One that lacks an `optional` schema gets a **partial hash** of
the rest:

```python
# the walker, with an unknown schema 'glue' added
file.partial_hash.text       # "partial:sha256:df2945…"
file.partial_hash.left_out   # ("glue",)
```

It never passes for the space hash. The hash that the robot names is then not checked, and `file.notes` says so.

## Keeping it right
After a change to a space, its robots have to name the new hash. `cdrf hash F` prints it, and says whether each robot in the
file names it.

**Code:** `src/cdrf/hashing.py`

**Exact rules:** [[Specification/10 Hash and defaults|Specification: Hash and defaults]]
