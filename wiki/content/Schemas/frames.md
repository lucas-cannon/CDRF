---
title: frames
summary: "Where things are: the pose of each port, how the two ports of a join sit, and which parts are held to the world."
source:
  - src/cdrf/standard/frames.json
  - src/cdrf/standard/frames.star
  - src/cdrf/standard/frames.py
  - src/cdrf/frames.py
order: 2
---

A **frame** is a place and a way to face. A **pose** gives one frame in another: `xyz` moves it, in metres, and `rpy` turns it, in
radians. `{}` does neither. Here are a knee's two ports, in the knee's own frame:

<!-- drawing: port-frames -->
<svg viewBox="-95 -72 430 142" role="img" aria-label="A knee from the side: its port in is at its near end, its port out at its far end, one length along x" style="display:block;width:100%;max-width:480px;margin:1rem auto;font-family:var(--bodyFont);font-size:13px" fill="currentColor">
<rect x="-26.4" y="-26.4" width="272.8" height="52.8" rx="26.4" fill="#cc4d33" fill-opacity="0.4" stroke="#cc4d33" transform="translate(220 0) rotate(180)"/>
<line x1="0" y1="0" x2="42" y2="0" stroke="#d1495b" stroke-width="2"/><polygon points="42,0 36.6,-2.6 36.6,2.6" fill="#d1495b"/><text x="50" y="4" text-anchor="middle" font-weight="600" fill="#d1495b">x</text><line x1="0" y1="0" x2="0" y2="-42" stroke="#3d85c6" stroke-width="2"/><polygon points="0,-42 -2.6,-36.6 2.6,-36.6" fill="#3d85c6"/><text x="0" y="-46" text-anchor="middle" font-weight="600" fill="#3d85c6">z</text><circle cx="0" cy="0" r="3"/>
<line x1="220" y1="0" x2="262" y2="0" stroke="#d1495b" stroke-width="2"/><polygon points="262,0 256.6,-2.6 256.6,2.6" fill="#d1495b"/><text x="270" y="4" text-anchor="middle" font-weight="600" fill="#d1495b">x</text><line x1="220" y1="0" x2="220" y2="-42" stroke="#3d85c6" stroke-width="2"/><polygon points="220,-42 217.4,-36.6 222.6,-36.6" fill="#3d85c6"/><text x="220" y="-46" text-anchor="middle" font-weight="600" fill="#3d85c6">z</text><circle cx="220" cy="0" r="3"/>
<text x="-34" y="5" text-anchor="end" font-weight="600">in</text>
<text x="282" y="5" font-weight="600">out</text>
<line x1="0" y1="34" x2="0" y2="54" stroke="currentColor" stroke-width="0.8"/>
<line x1="220" y1="34" x2="220" y2="54" stroke="currentColor" stroke-width="0.8"/>
<line x1="110" y1="48" x2="0" y2="48" stroke="currentColor" stroke-width="1"/><polygon points="0,48 5.4,50.6 5.4,45.4" fill="currentColor"/>
<line x1="110" y1="48" x2="220" y2="48" stroke="currentColor" stroke-width="1"/><polygon points="220,48 214.6,45.4 214.6,50.6" fill="currentColor"/>
<text x="110" y="64" text-anchor="middle">length = 0.05 m</text>
</svg>
<!-- /drawing -->

<!-- snippet: examples/walker.cdrf | space.node_types.Knee.frames -->
```json
"frames": {"ports": {"in": {}, "out": {"xyz": ["${length}", 0, 0]}}}
```
<!-- /snippet -->

| Frame | Whose | Given in it |
|---|---|---|
| node frame | each part's | its ports, shapes, sensors and centre of mass |
| join frame | each edge's | the ports at its two ends, and its joints' axes |
| world frame | the robot's | anchors |

Two joined ports lie on each other, axes and all, unless the edge type's `frames.ends` says otherwise.

## Where every part is
One part of each separate piece of a robot is its **root**. The layout starts there and walks out along the edges, nearest parts
first, with every joint at 0:

<!-- drawing: layout -->
<svg viewBox="-230 -122 460 452" role="img" aria-label="The walker from the side, at rest. Each part has its own frame, and a number: 1 torso, 2 l0, 3 r0, 4 l1, 5 f1, 6 f0" style="display:block;width:100%;max-width:520px;margin:1rem auto;font-family:var(--bodyFont);font-size:13px" fill="currentColor">
<circle cx="0" cy="0" r="90" fill="#8a8a96" fill-opacity="0.4" stroke="#8a8a96"/>
<text x="0" y="-102" text-anchor="middle"><tspan font-weight="600">1. torso</tspan>, the root, at the world's origin</text>
<rect x="-18" y="-18" width="186" height="36" rx="18" fill="#cc4d33" fill-opacity="0.4" stroke="#cc4d33" transform="translate(90 150) rotate(-90)"/>
<text x="136" y="80"><tspan font-weight="600">2. l0</tspan>, by e0</text>
<rect x="-18" y="-18" width="186" height="36" rx="18" fill="#cc4d33" fill-opacity="0.4" stroke="#cc4d33" transform="translate(-90 150) rotate(-90)"/>
<text x="-136" y="80" text-anchor="end"><tspan font-weight="600">3. r0</tspan>, by e3</text>
<rect x="-18" y="-18" width="156" height="36" rx="18" fill="#cc4d33" fill-opacity="0.4" stroke="#cc4d33" transform="translate(90 270) rotate(-90)"/>
<text x="136" y="215"><tspan font-weight="600">4. l1</tspan>, by e1</text>
<circle cx="-90" cy="168" r="18" fill="#5f9482" fill-opacity="0.4" stroke="#5f9482"/>
<text x="-136" y="173" text-anchor="end"><tspan font-weight="600">5. f1</tspan>, by e4</text>
<polygon points="84,270 84,330 96,330 96,270" fill="#5f9482" fill-opacity="0.4" stroke="#5f9482"/>
<text x="136" y="305"><tspan font-weight="600">6. f0</tspan>, by e2</text>
<line x1="0" y1="0" x2="30" y2="0" stroke="#d1495b" stroke-width="2"/><polygon points="30,0 24.6,-2.6 24.6,2.6" fill="#d1495b"/><text x="38" y="4" text-anchor="middle" font-weight="600" fill="#d1495b">x</text><line x1="0" y1="0" x2="0" y2="-30" stroke="#3d85c6" stroke-width="2"/><polygon points="0,-30 -2.6,-24.6 2.6,-24.6" fill="#3d85c6"/><text x="0" y="-34" text-anchor="middle" font-weight="600" fill="#3d85c6">z</text><circle cx="0" cy="0" r="3"/>
<line x1="90" y1="0" x2="90" y2="30" stroke="#d1495b" stroke-width="2"/><polygon points="90,30 92.6,24.6 87.4,24.6" fill="#d1495b"/><text x="90" y="42" text-anchor="middle" font-weight="600" fill="#d1495b">x</text><line x1="90" y1="0" x2="120" y2="0" stroke="#3d85c6" stroke-width="2"/><polygon points="120,0 114.6,-2.6 114.6,2.6" fill="#3d85c6"/><text x="128" y="4" text-anchor="middle" font-weight="600" fill="#3d85c6">z</text><circle cx="90" cy="0" r="3"/>
<line x1="-90" y1="0" x2="-90" y2="30" stroke="#d1495b" stroke-width="2"/><polygon points="-90,30 -87.4,24.6 -92.6,24.6" fill="#d1495b"/><text x="-90" y="42" text-anchor="middle" font-weight="600" fill="#d1495b">x</text><line x1="-90" y1="0" x2="-60" y2="0" stroke="#3d85c6" stroke-width="2"/><polygon points="-60,0 -65.4,-2.6 -65.4,2.6" fill="#3d85c6"/><text x="-52" y="4" text-anchor="middle" font-weight="600" fill="#3d85c6">z</text><circle cx="-90" cy="0" r="3"/>
<line x1="90" y1="150" x2="90" y2="180" stroke="#d1495b" stroke-width="2"/><polygon points="90,180 92.6,174.6 87.4,174.6" fill="#d1495b"/><text x="90" y="192" text-anchor="middle" font-weight="600" fill="#d1495b">x</text><line x1="90" y1="150" x2="120" y2="150" stroke="#3d85c6" stroke-width="2"/><polygon points="120,150 114.6,147.4 114.6,152.6" fill="#3d85c6"/><text x="128" y="154" text-anchor="middle" font-weight="600" fill="#3d85c6">z</text><circle cx="90" cy="150" r="3"/>
<line x1="-90" y1="150" x2="-90" y2="180" stroke="#d1495b" stroke-width="2"/><polygon points="-90,180 -87.4,174.6 -92.6,174.6" fill="#d1495b"/><text x="-90" y="192" text-anchor="middle" font-weight="600" fill="#d1495b">x</text><line x1="-90" y1="150" x2="-60" y2="150" stroke="#3d85c6" stroke-width="2"/><polygon points="-60,150 -65.4,147.4 -65.4,152.6" fill="#3d85c6"/><text x="-52" y="154" text-anchor="middle" font-weight="600" fill="#3d85c6">z</text><circle cx="-90" cy="150" r="3"/>
<line x1="90" y1="270" x2="90" y2="300" stroke="#d1495b" stroke-width="2"/><polygon points="90,300 92.6,294.6 87.4,294.6" fill="#d1495b"/><text x="90" y="312" text-anchor="middle" font-weight="600" fill="#d1495b">x</text><line x1="90" y1="270" x2="120" y2="270" stroke="#3d85c6" stroke-width="2"/><polygon points="120,270 114.6,267.4 114.6,272.6" fill="#3d85c6"/><text x="128" y="274" text-anchor="middle" font-weight="600" fill="#3d85c6">z</text><circle cx="90" cy="270" r="3"/>
</svg>
<!-- /drawing -->

An **anchor** holds a part to the world, here the torso at the world's origin. A root without one also starts there, but is loose.

<!-- snippet: examples/walker.cdrf | robots.walker.nodes.torso -->
```json
"torso": {"type": "Torso", "frames": {"root": true, "anchor": {}}}
```
<!-- /snippet -->

```python
lay = cdrf.layout(walker)
lay.order          # ["torso", "l0", "r0", "l1", "f1", "f0"]
lay.pose["f0"].p   # (0.03, 0, -0.09), to within a rounding
```

Another root would change the order, and no part's place against the others. An edge left over closes a loop: `lay.loops` lists
it, and nothing checks that its two parts meet.

<!-- schema: generated by wiki/build_schemas.py, do not edit -->
| Version | Builds on | Needed by | In the sets |
|---|---|---|---|
| 1.0 | [[Schemas/graph\|graph]] | [[Schemas/joints\|joints]], [[Schemas/mass\|mass]], [[Schemas/sensors\|sensors]], [[Schemas/shapes\|shapes]], [[Schemas/symmetries\|symmetries]] | [[Schemas/Sets\|kinematics 1.0]], [[Schemas/Sets\|rigid_body_sim 1.0]] |

```mermaid
flowchart RL
  subgraph below["builds on"]
    s_graph["graph"]
  end
  subgraph above["needed by"]
    s_joints["joints"]
    s_mass["mass"]
    s_sensors["sensors"]
    s_shapes["shapes"]
    s_symmetries["symmetries"]
  end
  s_frames(["<b>frames</b>"])
  s_frames --> s_graph
  s_joints --> s_frames
  s_mass --> s_frames
  s_sensors --> s_frames
  s_shapes --> s_frames
  s_symmetries --> s_frames
```

## Fields
### On node types
| Field | Type | Default | Meaning |
|---|---|---|---|
| `ports` | [[Schemas/graph\|port]] → [[#Value types\|Pose]] | empty | each port in the node's frame |
| `ports.*.xyz` | [[#Value types\|Point]] | `[0, 0, 0]` | the origin |
| `ports.*.rpy` | 3 × real, in rad | `[0, 0, 0]` | turns about the fixed x, y and z axes, in that order |
| `anchor` | [[#Value types\|Pose]] | optional | where the node is held to the world (entries as for `ports.*` above) · *a robot may set it* |

### On nodes
| Field | Type | Default | Meaning |
|---|---|---|---|
| `root` | bool | `false` | whether its piece of the robot is laid out from this node |

### On edge types
| Field | Type | Default | Meaning |
|---|---|---|---|
| `ends` | [[#Value types\|Ends]] | empty | the port at each end in the frame of the join; an end left out has its port on that frame |

### On the robot
| Field | Type | Default | Meaning |
|---|---|---|---|
| `layout` | list of [[#Value types\|Placed]] | worked out | every node in the world, at rest; those of a piece with no root are left out, and a rule refuses it |
| `layout.*.node` | name of [[Schemas/graph\|a node]] | always | the node that is placed |
| `layout.*.parent` | name of [[Schemas/graph\|a node]] | optional | the node it was reached from; none for a root |
| `layout.*.edge` | name of [[Schemas/graph\|an edge]] | optional | the edge it was reached by; none for a root |
| `layout.*.position` | 3 × real, in m | always | its origin in the world |
| `layout.*.rotation` | 3 × 3 × real | always | its rotation in the world, a matrix by rows |

## Value types
| Type | Holds | What it is |
|---|---|---|
| `Point` | 3 × real, in m | a position: x, y, z |
| `Direction` | 3 × real | a direction, of length 1 |
| `Pose` | `xyz`, `rpy` | a frame given in another: where its origin is and how it is turned |
| `Ends` | [[Schemas/graph\|end]] → [[#Value types\|Pose]] | each end's port in the frame of the join |
| `Placed` | `node`, `parent`, `edge`, `position`, `rotation` | where a node is in the world, and how it was reached from its root |

## Rules
- Every port of a node type has a pose, which may be an empty one. *(node types)*
- Each separate piece of a robot has exactly one node marked as its root. *(robot)*
- A direction has length 1, to within a millionth. *(every `Direction`)*

## Functions
For expressions and constraints:

| Call | Gives |
|---|---|
| `frames.roots()` | The nodes marked as roots, one for each separate piece. |
| `frames.parent(node)` | The node that the one with this id was reached from, or None for a root. |
| `frames.children(node)` | The nodes reached from the one with this id. |
| `frames.subtree(node)` | The node with this id and all that hangs from it. |
| `frames.depth(node=None)` | How many edges a node is from its root; without a node, the most of any. |
| `frames.position(node, point=[0, 0, 0])` | Where a point given in a node's frame is in the world, with every joint at rest. |

## Worked out in Python
| What | By | How |
|---|---|---|
| `layout`, on the robot | `placed` | The derived field `frames.layout`: one entry for each node, a root before what hangs from it. |
<!-- /schema -->
