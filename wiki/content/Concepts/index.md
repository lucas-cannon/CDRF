---
title: Concepts
tags: [node]
---
## Summary
What each part of a CDRF file is. Every page starts in plain words with an example, usually from the walker
(`examples/walker.cdrf`), then gets technical, then lists the rules and what simulators do with it. The field tables
live in [[Specification/index|Specification]].

## Details
A CDRF file holds a **space**, one or more **robots**, or both.

- The [[Concepts/Space/index|Space]] is the catalogue: the kinds of part, and the rules for joining them. It says what
  is *allowed*.
- A robot is built from that catalogue: these parts, joined like this. It says what *is*. Its parts and joins are its
  [[Concepts/Graph/index|Graph]].

What can be said of a part or a join comes from **schemas**. Each holds one sort of data: `frames` says where things
are, `shapes` what they look like, `joints` how they move. A file names the schemas it uses, and each one's data sits
under its name:

```json
"Foot/Flat": {"graph": {"ports": {"in": {"type": "foot_in"}}},
              "frames": {"ports": {"in": {}}},
              "shapes": {"geometry": {"sole": {"pose": {"xyz": [0.01, 0, 0]}, "box": {"size": [0.02, 0.012, 0.004]}}}}}
```

So a program that only cares where parts are reads `graph` and `frames`, and need not understand the rest. How a
schema is defined is in [[Specification/11 Schemas|§14 Schemas]]; each standard one has a page in
[[Specification/index|Specification]].

Some ideas cut across both halves: [[Features]] (the knobs on every type), [[Expressions]] (numbers that depend on
features), [[Patterns]] (naming many types at once), and [[Frames and units]]. New words are defined in the
[[Concepts/Glossary|Glossary]].

A few pages describe a part of format 4.0 that no schema holds yet, or that is gone. Each says so at its top.

## Contains
- [[Concepts/Space/index|Space]]: the catalogue of parts and joins
- [[Concepts/Graph/index|Graph]]: the parts and joins of one robot
- [[Features]]: named, typed knobs on a type
- [[Expressions]]: `${…}` values computed from features
- [[Patterns]]: `Name` and `re:` selectors over types
- [[Frames and units]]: positions, rotations, SI units
- [[Concepts/Glossary|Glossary]]: every term in one place

## Relates To
- [[index|CDRF Wiki]]: parent
- [[Specification/index|Specification]]: the normative field tables
