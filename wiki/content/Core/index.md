---
title: Core
summary: "The part of `cdrf` that knows no robotics: it reads a file, works out its values and checks them."
order: 1
---
The core is the small part of `cdrf` that knows no robotics. It reads a file, works out its values and checks them; what a
joint or a shape is comes from the [[Schemas/index|schemas]].

```mermaid
flowchart LR
    A["<b>A file</b><br/>a space and its robots"] --> R["<b>Reading a robot</b><br/>every check, in order"]
    V["<b>Values</b><br/>what a robot may set"] --> R
    E["<b>Expressions</b><br/>values worked out from others"] --> R
    S["<b>How a schema works</b><br/>what the data means"] --> R
    A --> H["<b>Space hash</b><br/>which space this is"]
    R --> M["<b>What is remembered</b><br/>for the next robot"]
```

<!-- children -->
- [[Core/A file|A file]]: A `.cdrf` file is JSON that holds a space, robots built from it, or both, and names the schemas its data uses.
- [[Core/Values|Values]]: What a space lets a robot set, within which range, and what holds when the robot sets nothing.
- [[Core/Expressions|Expressions]]: An expression is a value written as a formula, `${…}`, that reads features, parameters and other fields.
- [[Core/How a schema works|How a schema works]]: A schema defines one sort of data, such as joints: its fields, what each may hold, and the rules they keep.
- [[Core/Reading a robot|Reading a robot]]: Reading a file checks everything in it and gives robots whose values are all worked out, or says what is wrong and where.
- [[Core/Space hash|Space hash]]: The identity of a space: a SHA-256 of what it means, which each of its robots names.
- [[Core/What is remembered|What is remembered]]: What an open space keeps from one robot to use in the next, which saves time and never changes an answer.
<!-- /children -->
