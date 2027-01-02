---
title: One-way conversion
summary: "Simulator files are written from CDRF and never read back: the CDRF file is the source."
order: 4
---
**The choice.** Converters write simulator files. No program reads one back into a CDRF file that it came from.

```mermaid
flowchart LR
    C["<b>arm.cdrf</b><br/>the source:<br/>edit this"] --> V(["<b>cdrf convert</b><br/>as often as you like"]) --> X["<b>arm.xml</b><br/>made from it:<br/>never edit this"]
```

## Why
A simulator's file has lost what makes a design a design:

| In the CDRF file | In `arm.xml` |
|---|---|
| `"length": {"min": 0.05, "max": 0.2}`, and 0.15 in this robot | a capsule of that size |
| which parts may join | only those that did |
| a friction that MuJoCo can't hold | nothing |

To read it back, a program would have to guess, and the guesses would look like facts.

## What it costs
- A change made by hand in the simulator's file is lost at the next conversion. Make it in the CDRF file.
- A robot that exists only as MJCF or URDF has to be written as CDRF by hand, for now.

See [[Converters/index|Converters]].
