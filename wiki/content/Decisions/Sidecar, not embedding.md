---
title: Sidecar, not embedding
summary: "What a simulator's file can't hold goes in a JSON file beside it, not in extra tags inside it."
order: 5
---
**The choice.** CDRF is a file of its own, and a converter writes a plain simulator file. What that file can't hold is
reported in a second one beside it, the **sidecar**.

```mermaid
flowchart LR
    C["walker.cdrf"] --> X["<b>walker.xml</b><br/>only what<br/>MuJoCo knows"]
    C --> S["<b>walker.xml.json</b><br/>what was lost<br/>or changed"]
```

**Why**
- An early prototype put the format inside a simulator's XML, as tags of its own. That tied it to one simulator and to XML.
- Every language can read and write JSON.
- The simulator's file is just what the simulator expects.
- All that was lost is in one place, for each conversion.

**What it costs**
- There are two files to keep together. The name of the sidecar is that of the other file with `.json` after it.
- A simulator doesn't know about the sidecar, so nothing in it has an effect unless a program reads it.

[[Converters/MJCF|MJCF]] shows one.
