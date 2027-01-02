---
title: Writing a schema
summary: "A schema of your own, from its two files to a space that uses it and a package that others can install."
order: 3
---
When your parts have data that no [[Schemas/index|standard schema]] holds, write a schema for it. This one counts cables.
[[Core/How a schema works|How a schema works]] explains each entry.

```mermaid
flowchart LR
    J["<b>wiring.json</b><br/>the fields"] --> H["<b>hub.cdrf</b><br/>a space that<br/>names them"]
    S["<b>wiring.star</b><br/>the rules"] --> H
```

## 1. Say what the data is
Parts get `sockets`, and joins get `cables`:

<!-- snippet: examples/wiring/wiring.json -->
```json
{
  "schema": "wiring",
  "version": "1.0",
  "description": "Cables through the joins of a robot.",
  "builds_on": {"graph": "1.0"},
  "starlark": "wiring.star",
  "on": {
    "graph.node_types": {"sockets": {"type": "integer", "min": 0, "default": 2}},
    "graph.edge_types": {"cables": {"type": "integer", "min": 0, "default": 1}}
  },
  "rules": [{"on": "graph.nodes", "check": "enough_sockets"}],
  "functions": ["cables"]
}
```
<!-- /snippet -->

## 2. Say what must hold
A rule gets one element and returns what is wrong with it. A function can be used in a space's expressions:

<!-- snippet: examples/wiring/wiring.star -->
```python
def enough_sockets(x):
    """Every cable of the joins at a part has a socket there."""
    used = 0
    for edge in x.robot().elements("edges"):
        if x.id in [end["node"] for end in edge.field("graph.ends").values()]:
            used += edge.field("wiring.cables", default=0)
    sockets = x.field("wiring.sockets")
    return [] if used <= sockets else ["%d cables, but %d sockets" % (used, sockets)]

def cables(x):
    """The cables in the whole robot."""
    return sum([edge.field("wiring.cables", default=0) for edge in x.robot().elements("edges")])
```
<!-- /snippet -->

## 3. Use it in a space
Name the schema with its `file`, and list both files under `files`. Its data then stands beside that of any other schema,
and the constraint calls `wiring.cables()`:

<!-- snippet: examples/wiring/hub.cdrf | space | keep schemas, files, node_types.Hub, edge_types.hub_motor.wiring, constraints -->
```json
"space": {
  "schemas": {
    "graph": {"version": "1.0"},
    "wiring": {"version": "1.0", "file": "wiring.json"}
  },
  "files": {
    "wiring.json": "sha256:36f6ad16857496d9a7db3b4d763b47d4ba3d77842e3a1c039de4709fe08e048d",
    "wiring.star": "sha256:2e24a96ff33607cfd714148263763edb70947c5689ace3c161c91b73ff5db91e"
  },
  "node_types": {
    "Hub": {
      "graph": {
        "ports": {"left": {"type": "plug"}, "right": {"type": "plug"}}
      },
      "wiring": {"sockets": 4}
    },
    …
  },
  "edge_types": {"hub_motor": {"wiring": {"cables": 2}, …}},
  "constraints": [
    {
      "expr": "wiring.cables() <= 6",
      "description": "at most six cables"
    }
  ],
  …
}
```
<!-- /snippet -->

The hashes are written for you. Run this again whenever a schema file changes, and give the robots the new hash:

```bash
cdrf files examples/wiring/hub.cdrf
cdrf hash examples/wiring/hub.cdrf
```

With only 3 sockets on the hub, and the space's new hash in the robot, `cdrf check` says:

```text
/robots/pair/nodes/h: 4 cables, but 3 sockets
```

## 4. Values worked out in Python
A field may be worked out by a function instead of stated. In the schema, among the fields of an edge type:

```json
"weight": {"type": "real", "unit": "kg", "derive": "weight"}
```

and in a Python module of yours, `my_wiring.py`:

```python
def weight(x):
    return 0.004 * x.field("wiring.cables", default=0)
```

A file never says which code to run, so the module has to be installed. A package offers it under the schema's name, in
the entry point group `cdrf.schemas`:

```toml
[project.entry-points."cdrf.schemas"]
wiring = "my_wiring"
```

It brings the Python only. The JSON and Starlark files still come with the space, or from
`cdrf.read(path, extra=[cdrf.schema_from_file("wiring.json")])`.

## What to expect
- **Converters** don't know your schema, and refuse a file that requires it. Mark it `"optional": true` in the space, and
  they report it and go on.
- **Versions.** Raise the second number for an addition, and the first when old files would no longer mean the same.

**Exact rules:** [[Specification/11 Schemas|Specification: Schemas]]
