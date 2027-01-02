---
title: How a schema works
summary: "A schema defines one sort of data, such as joints: its fields, what each may hold, and the rules they keep."
source:
  - src/cdrf/schemas.py
  - src/cdrf/standard/__init__.py
order: 4
---
A **schema** defines one sort of data: `frames` says where things are, `joints` how they move. The core treats them all
alike, those that come with `cdrf` and your own. Each has up to three pieces:

```mermaid
flowchart LR
    J["<b>A JSON file</b>, always<br/>fields, their types and defaults"] --> C(["The core reads<br/>and checks a file with it"])
    S["<b>A Starlark file</b><br/>rules, and functions<br/>for expressions"] --> C
    P["<b>Installed Python</b><br/>values worked out, such as<br/>a mass from a shape"] --> C
```

A small one, made for this wiki. It counts the cables that run through a robot's joins:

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

| Entry | Says |
|---|---|
| `builds_on` | the schemas it uses, each with the lowest version that will do |
| `on` | the fields it adds, and to what: types of part, join or material, single parts or joins, the `robot` or the `space` |
| `rules`, `functions` | which functions of its Starlark file check, and which an expression may call |
| `kinds` | new kinds of element. [[Schemas/graph\|graph]] declares nodes, edges and hyperedges |
| `value_types` | types of its own, such as [[Schemas/frames\|frames]]' `Pose` |
| `changes` | values of other schemas that its Python changes |

## What a field may hold
| Type | Holds |
|---|---|
| `real`, `integer`, `bool`, `string`, `enum<a\|b>` | one value |
| `list<real>`, `real[3]`, `map<Port>` | several, in a row or by name |
| `ref<nodes>`, `item<port>` | a pointer: the name of a node, or of a port |
| `select<node_types>` | [[Core/Values\|patterns]] that pick types |
| `file` | one of the space's files |
| `Pose`, `graph.Port` | a value type, its own or another schema's |

Where a schema is used, a field is required unless it has a `default` or is `optional`.

## Rules
A **rule** is a function that gets one element, `x`, and returns what is wrong with it: a list of messages, empty when all is
well. [[Core/Expressions|Expressions]] lists what `x` can be asked. A rule on a type, part or join runs only where the
schema is used, unless it is marked `always`.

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

A **constraint** is the space's own rule, one expression that must be true. With `on` it is checked for each part or join of
those types, and without it once for the robot:

<!-- snippet: examples/walker.cdrf | space.constraints -->
```json
"constraints": [
  {
    "on": {"node": ["Knee"]},
    "expr": "length >= 2 * knee_radius",
    "description": "a knee is longer than it is wide"
  },
  {
    "expr": "graph.is_tree()",
    "description": "the walker is one piece with no loop"
  },
  {
    "expr": "len(drives.all()) <= 8",
    "description": "at most eight motors"
  }
]
```
<!-- /snippet -->

They run last, so they can rely on every value being there and of its type:

```mermaid
flowchart LR
    V["Every value is<br/>of its type"] --> R["The schemas' rules,<br/>in the order they build<br/>on each other"]
    R --> C["The space's<br/>constraints"]
    C --> K(["The robot is valid"])
```

## Python
A schema's Python computes, and never says that a file is wrong.

| It can | For example |
|---|---|
| work a field out, which a file can't set | `rigid_body.inertial`: mass and inertia from shapes and densities |
| change a value of a schema it builds on | `joints` turns the ends of a join by its joints' zero offsets |

It has to be installed: a file never says which code to run.

## How a file names schemas
<!-- snippet: examples/walker.cdrf | keep schemas, space.schemas -->
```json
{
  "schemas": {"components": {"version": "1.0", "optional": true}},
  "space": {"schemas": {"rigid_body_sim": {"version": "1.0"}}, …},
  …
}
```
<!-- /snippet -->

- `space.schemas` has those that the space's data uses. `schemas`, at the top, has those that only the robots use.
- `rigid_body_sim` is a **named set**: it stands for 17 schemas. [[Schemas/index#set-rigid_body_sim-1-0|The map]] shows them.
- A program that lacks an `optional` schema can still read the rest.
- A schema of your own also has a `file`: its JSON, which the space lists among its [[Core/A file|files]].

The [[Schemas/index|schema map]] shows all that come with `cdrf`.

**Code:** `src/cdrf/schemas.py`, `src/cdrf/standard/`

**Exact rules:** [[Specification/11 Schemas|Specification: Schemas]] and
[[Specification/07 Collision and constraints|Specification: Collision and constraints]]
