---
title: "§10 Graph"
tags: [leaf]
---
<!-- wiki -->
## Summary
The `graph` schema: parts with ports, joins between two ports, and relations over several parts or joins.
Plain-words versions: [[Ports]], [[Nodes]], [[Edges]], [[Hyperedges]].
<!-- /wiki -->
## 10. Graph
<!-- wiki -->
What this is → [[Concepts/Graph/index|Graph]]
<!-- /wiki -->

`graph` is a standard schema (§14), version 1.0. It says which parts there are and what is joined to what. It gives
nothing a place, a mass or a way to move: other schemas do that, and a file that needs no graph leaves it out.

It declares three kinds of element:

| Kind | Types, in the space | Instances, in a robot |
|---|---|---|
| `node` | `node_types` | `nodes` |
| `edge` | `edge_types` | `edges` |
| `hyperedge` | `hyperedge_types` | `hyperedges` |

### 10.1 Ports

On a node type:

| Field | Value | Default | Meaning |
|---|---|---|---|
| `graph.ports` | name → port | `{}` | the places an edge can attach |
| `graph.ports.*.type` | string | none | what sort of port it is, in the author's words |

```json
"Knee": {"graph": {"ports": {"in": {"type": "leg"}, "out": {"type": "leg"}}}}
```

1. A port has a name and nothing about where it is: that is in `frames.ports` (§18).
2. A port's `type` has no rule attached: ports of different types join wherever an edge type says so.

### 10.2 Ends

An edge type names its two **ends** and what each takes:

| Field | Value | Default | Meaning |
|---|---|---|---|
| `graph.ends` **req** | name → end | — | exactly two |
| `graph.ends.*.node` **req** | patterns over node types | — | the node types allowed at this end |
| `graph.ends.*.port` **req** | patterns over their ports | — | the ports it may take |

An edge says what is at each:

| Field | Value | Default | Meaning |
|---|---|---|---|
| `graph.ends` **req** | the type's end names → attachment | — | both ends |
| `graph.ends.*.node` **req** | node id | — | the node at this end |
| `graph.ends.*.port` **req** | port name | — | the port of it that is used |

```json
"torso_knee": {"graph": {"ends": {"torso": {"node": ["Torso"], "port": ["re:slot[0-9]+"]},
                                  "leg":   {"node": ["Knee"],  "port": ["in"]}}}},
"e0": {"type": "torso_knee", "graph": {"ends": {"torso": {"node": "torso", "port": "slot0"},
                                                "leg":   {"node": "l0",    "port": "in"}}}}
```

1. The two ends have names and no order. Neither is a parent.
2. Each end's node **must** be of a type its end allows, and its port one the end allows.
3. No port of a node carries two edges in a robot.
4. Loops, separate pieces and a robot with no nodes are valid. A space that wants otherwise says so in a constraint, such
   as `graph.is_tree()`.

### 10.3 Roles and members

A hyperedge type names its **roles**; a hyperedge gives each its **member**:

| Field | Value | Default | Meaning |
|---|---|---|---|
| type: `graph.roles` **req** | name → role | — | the places in the relation |
| type: `graph.roles.*.node` | patterns over node types | — | the node types that can play it |
| type: `graph.roles.*.edge` | patterns over edge types | — | the edge types that can play it |
| instance: `graph.members` **req** | the type's role names → member | — | who plays each |
| instance: `graph.members.*.node` | node id | — | the node |
| instance: `graph.members.*.edge` | edge id | — | the edge |

```json
"curl": {"graph": {"roles": {"leader": {"edge": ["knuckle"]}, "follower": {"edge": ["knuckle"]}}}},
"c0": {"type": "curl", "graph": {"members": {"leader": {"edge": "e0"}, "follower": {"edge": "e1"}}}}
```

1. A role says either `node` or `edge`, and its member gives the same one.
2. Every role has one member, of a type the role allows.
3. A hyperedge says only that these belong together. What the relation does is another schema's to say.

### 10.4 Functions

Expressions and constraints call these as `graph.<name>(…)`. A schema that builds on `graph` loads them (§16).

| Function | Gives |
|---|---|
| `nodes(types=None)`, `edges(types=None)`, `hyperedges(types=None)` | the robot's elements, or those whose type matches a list of patterns, each as §16 describes |
| `neighbors(id)` | the nodes joined to a node, each once |
| `is_connected()` | whether edges join every node into one piece; `False` for a robot with no nodes |
| `is_tree()` | whether it is connected and has no loop |

All of them need a robot. Hyperedges join nothing.
<!-- wiki -->

## Relates To
- [[Reference/index|Reference]]: parent
- [[Concepts/Graph/index|Graph]] · [[Nodes]] · [[Edges]] · [[Hyperedges]] · [[Ports]]: in plain words
- [[Reference/11 Schemas|§14 Schemas]]: what a schema is
- [[Reference/14 Components|§17 Components]]: names for groups of these nodes
- [[Reference/15 Frames|§18 Frames]]: where they are
<!-- /wiki -->
