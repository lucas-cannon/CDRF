---
title: A small core with schemas
summary: "The core knows no parts, joints or masses. Schemas define them, and a file names the schemas it uses."
order: 1
---
**The choice.** The core works out values, and has no word for a mass, a joint or even a part. Schemas define all of those.

```mermaid
flowchart TB
    subgraph C["The core"]
        V["values and<br/>expressions"] ~~~ R["rules and<br/>constraints"] ~~~ H["files and<br/>the space hash"]
    end
    G["<b>graph</b><br/>parts and joins"] --> C
    F["<b>joints</b>, <b>shapes</b>,<br/><b>drives</b>, …"] --> C
    O["<b>yours</b>"] --> C
```

## Why
- A new sort of data is a new schema file. The format and the core stay as they are.
- Schemas are short, so you can build on several without taking more than you want.
- Designs of different hardware can use the same simulators and the same search programs, since these agree on the standard
  schemas.
- Each schema has its own version, so one can change without the rest.

Even `graph` is a schema. A prototype tried it, and it fitted.

## What it costs
- A file must name its schemas. A [[Schemas/index|named set]] keeps that to one line.
- Two schemas may not change the same value of one element: that is an error.
- The space hash covers a schema's name and major version, and not what its installed Python works out.
- A general mechanism is slower than code written for one purpose. [[Core/What is remembered|What is remembered]] is there
  to win time back.

See [[Core/How a schema works|How a schema works]].
