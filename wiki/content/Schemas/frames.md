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
<table>
<thead><tr><th>Version</th><th>Builds on</th><th>Needed by</th><th>In the sets</th></tr></thead>
<tbody>
<tr><td>1.0</td><td><a href="Schemas/graph">graph</a></td><td><a href="Schemas/joints">joints</a>, <a href="Schemas/mass">mass</a>, <a href="Schemas/sensors">sensors</a>, <a href="Schemas/shapes">shapes</a>, <a href="Schemas/symmetries">symmetries</a></td><td><a href="Schemas/index#set-kinematics-1-0">kinematics 1.0</a>, <a href="Schemas/index#set-rigid_body_sim-1-0">rigid_body_sim 1.0</a></td></tr>
</tbody>
</table>
<div class="sm-single"><div class="sm-scroll">
<svg class="sm-links" data-fields="frames" viewBox="0 0 748 314" width="748" style="min-width:620px" role="group" aria-label="The fields of frames, and those they are joined to">
<g class="sm-fields needs"><rect x="8" y="102" width="165" height="110" rx="6" fill="none" stroke="currentColor"/>
<g class="sm-name" data-pick="graph" role="button" tabindex="0" aria-label="graph"><rect x="8" y="102" width="165" height="22" rx="6" fill="none"/><text x="18" y="113" dominant-baseline="central" fill="currentColor">graph</text></g>
<g><title>the places an edge can attach, by name</title><text x="18" y="135" dominant-baseline="central" fill="currentColor">ports<tspan class="sm-where" dx="8">on node types</tspan></text></g>
<g><title>its two ends, by name; neither comes first</title><text x="18" y="157" dominant-baseline="central" fill="currentColor">ends<tspan class="sm-where" dx="8">on edge types</tspan></text></g>
<g><title>edges</title><text x="18" y="179" dominant-baseline="central" fill="currentColor">edges<tspan class="sm-where" dx="8">part of the file</tspan></text></g>
<g><title>nodes</title><text x="18" y="201" dominant-baseline="central" fill="currentColor">nodes<tspan class="sm-where" dx="8">part of the file</tspan></text></g>
</g>
<g class="sm-fields picked"><rect x="263" y="58" width="158" height="198" rx="6" fill="none" stroke="currentColor"/>
<g class="sm-name"><rect x="263" y="58" width="158" height="22" rx="6" fill="none"/><text x="273" y="69" dominant-baseline="central" fill="currentColor">frames</text></g>
<g><title>each port in the node&#x27;s frame</title><text x="273" y="91" dominant-baseline="central" fill="currentColor">ports<tspan class="sm-where" dx="8">on node types</tspan></text></g>
<g><title>where the node is held to the world</title><text x="273" y="113" dominant-baseline="central" fill="currentColor">anchor<tspan class="sm-where" dx="8">on node types</tspan></text></g>
<g><title>whether its piece of the robot is laid out from this node</title><text x="273" y="135" dominant-baseline="central" fill="currentColor">root<tspan class="sm-where" dx="8">on nodes</tspan></text></g>
<g><title>the port at each end in the frame of the join; an end left out has its port on that frame</title><text x="273" y="157" dominant-baseline="central" fill="currentColor">ends<tspan class="sm-where" dx="8">on edge types</tspan></text></g>
<g><title>every node in the world, at rest; those of a piece with no root are left out, and a rule refuses it</title><text x="273" y="179" dominant-baseline="central" fill="currentColor">layout<tspan class="sm-where" dx="8">on robot</tspan></text></g>
<g><title>Direction</title><text x="273" y="201" dominant-baseline="central" fill="currentColor">Direction<tspan class="sm-where" dx="8">value type</tspan></text></g>
<g><title>Point</title><text x="273" y="223" dominant-baseline="central" fill="currentColor">Point<tspan class="sm-where" dx="8">value type</tspan></text></g>
<g><title>Pose</title><text x="273" y="245" dominant-baseline="central" fill="currentColor">Pose<tspan class="sm-where" dx="8">value type</tspan></text></g>
</g>
<g class="sm-fields needed"><rect x="511" y="8" width="229" height="44" rx="6" fill="none" stroke="currentColor"/>
<g class="sm-name" data-pick="joints" role="button" tabindex="0" aria-label="joints"><rect x="511" y="8" width="229" height="22" rx="6" fill="none"/><text x="521" y="19" dominant-baseline="central" fill="currentColor">joints</text></g>
<g><title>the joints of the join, by name; without any it is rigid</title><text x="521" y="41" dominant-baseline="central" fill="currentColor">joints<tspan class="sm-where" dx="8">on edge types, node types</tspan></text></g>
</g>
<g class="sm-fields needed"><rect x="511" y="66" width="229" height="66" rx="6" fill="none" stroke="currentColor"/>
<g class="sm-name" data-pick="symmetries" role="button" tabindex="0" aria-label="symmetries"><rect x="511" y="66" width="229" height="22" rx="6" fill="none"/><text x="521" y="77" dominant-baseline="central" fill="currentColor">symmetries</text></g>
<g><title>the part is the same after any turn</title><text x="521" y="99" dominant-baseline="central" fill="currentColor">round<tspan class="sm-where" dx="8">on node types</tspan></text></g>
<g><title>the part is the same after 1/order of a turn</title><text x="521" y="121" dominant-baseline="central" fill="currentColor">turns<tspan class="sm-where" dx="8">on node types</tspan></text></g>
</g>
<g class="sm-fields needed"><rect x="511" y="146" width="229" height="44" rx="6" fill="none" stroke="currentColor"/>
<g class="sm-name" data-pick="mass" role="button" tabindex="0" aria-label="mass"><rect x="511" y="146" width="229" height="22" rx="6" fill="none"/><text x="521" y="157" dominant-baseline="central" fill="currentColor">mass</text></g>
<g><title>the centre of mass, in the node frame</title><text x="521" y="179" dominant-baseline="central" fill="currentColor">com<tspan class="sm-where" dx="8">on node types</tspan></text></g>
</g>
<g class="sm-fields needed"><rect x="511" y="204" width="229" height="44" rx="6" fill="none" stroke="currentColor"/>
<g class="sm-name" data-pick="sensors" role="button" tabindex="0" aria-label="sensors"><rect x="511" y="204" width="229" height="22" rx="6" fill="none"/><text x="521" y="215" dominant-baseline="central" fill="currentColor">sensors</text></g>
<g><title>the sensors on the part, by name</title><text x="521" y="237" dominant-baseline="central" fill="currentColor">sensors<tspan class="sm-where" dx="8">on node types</tspan></text></g>
</g>
<g class="sm-fields needed"><rect x="511" y="262" width="229" height="44" rx="6" fill="none" stroke="currentColor"/>
<g class="sm-name" data-pick="shapes" role="button" tabindex="0" aria-label="shapes"><rect x="511" y="262" width="229" height="22" rx="6" fill="none"/><text x="521" y="273" dominant-baseline="central" fill="currentColor">shapes</text></g>
<g><title>shape name → the shape</title><text x="521" y="295" dominant-baseline="central" fill="currentColor">geometry<tspan class="sm-where" dx="8">on node types</tspan></text></g>
</g>
<path class="sm-link needs" fill="none" stroke="currentColor" d="M263 91C218 91 218 135 173 135M180 131L173 135L180 139"/>
<path class="sm-link needs" fill="none" stroke="currentColor" d="M263 157C218 157 218 157 173 157M180 153L173 157L180 161"/>
<path class="sm-link needs" fill="none" stroke="currentColor" d="M263 179C218 179 218 179 173 179M180 175L173 179L180 183"/>
<path class="sm-link needs" fill="none" stroke="currentColor" d="M263 179C218 179 218 201 173 201M180 197L173 201L180 205"/>
<path class="sm-link needed" fill="none" stroke="currentColor" d="M511 41C466 41 466 201 421 201M428 197L421 201L428 205"/>
<path class="sm-link needed" fill="none" stroke="currentColor" d="M511 179C466 179 466 223 421 223M428 219L421 223L428 227"/>
<path class="sm-link needed" fill="none" stroke="currentColor" d="M511 237C466 237 466 245 421 245M428 241L421 245L428 249"/>
<path class="sm-link needed" fill="none" stroke="currentColor" d="M511 295C466 295 466 245 421 245M428 241L421 245L428 249"/>
<path class="sm-link needed" fill="none" stroke="currentColor" d="M511 121C466 121 466 201 421 201M428 197L421 201L428 205"/>
<path class="sm-link needed" fill="none" stroke="currentColor" d="M511 121C466 121 466 223 421 223M428 219L421 223L428 227"/>
<path class="sm-link needed" fill="none" stroke="currentColor" d="M511 99C466 99 466 201 421 201M428 197L421 201L428 205"/>
<path class="sm-link needed" fill="none" stroke="currentColor" d="M511 99C466 99 466 223 421 223M428 219L421 223L428 227"/>
</svg>
</div>
<p>The small text says where in the file a field is written.</p>
</div>

## Fields

### On node types
<table>
<thead><tr><th>Field</th><th>Type</th><th>Default</th><th>Meaning</th></tr></thead>
<tbody>
<tr><td><code>ports</code></td><td><a href="Schemas/graph">port</a> → <a href="#value-types">Pose</a></td><td>empty</td><td>each port in the node's frame</td></tr>
<tr><td><code>ports.*.xyz</code></td><td><a href="#value-types">Point</a></td><td><code>[0, 0, 0]</code></td><td>the origin</td></tr>
<tr><td><code>ports.*.rpy</code></td><td>3 × real, in rad</td><td><code>[0, 0, 0]</code></td><td>turns about the fixed x, y and z axes, in that order</td></tr>
<tr><td><code>anchor</code></td><td><a href="#value-types">Pose</a></td><td>optional</td><td>where the node is held to the world (entries as for <code>ports.*</code> above) · <em>a robot may set it</em></td></tr>
</tbody>
</table>

### On nodes
<table>
<thead><tr><th>Field</th><th>Type</th><th>Default</th><th>Meaning</th></tr></thead>
<tbody>
<tr><td><code>root</code></td><td>bool</td><td><code>false</code></td><td>whether its piece of the robot is laid out from this node</td></tr>
</tbody>
</table>

### On edge types
<table>
<thead><tr><th>Field</th><th>Type</th><th>Default</th><th>Meaning</th></tr></thead>
<tbody>
<tr><td><code>ends</code></td><td><a href="#value-types">Ends</a></td><td>empty</td><td>the port at each end in the frame of the join; an end left out has its port on that frame</td></tr>
</tbody>
</table>

### On the robot
<table>
<thead><tr><th>Field</th><th>Type</th><th>Default</th><th>Meaning</th></tr></thead>
<tbody>
<tr><td><code>layout</code></td><td>list of <a href="#value-types">Placed</a></td><td>worked out</td><td>every node in the world, at rest; those of a piece with no root are left out, and a rule refuses it</td></tr>
<tr><td><code>layout.*.node</code></td><td>name of <a href="Schemas/graph">a node</a></td><td>always</td><td>the node that is placed</td></tr>
<tr><td><code>layout.*.parent</code></td><td>name of <a href="Schemas/graph">a node</a></td><td>optional</td><td>the node it was reached from; none for a root</td></tr>
<tr><td><code>layout.*.edge</code></td><td>name of <a href="Schemas/graph">an edge</a></td><td>optional</td><td>the edge it was reached by; none for a root</td></tr>
<tr><td><code>layout.*.position</code></td><td>3 × real, in m</td><td>always</td><td>its origin in the world</td></tr>
<tr><td><code>layout.*.rotation</code></td><td>3 × 3 × real</td><td>always</td><td>its rotation in the world, a matrix by rows</td></tr>
</tbody>
</table>

## Value types
<table>
<thead><tr><th>Type</th><th>Holds</th><th>What it is</th></tr></thead>
<tbody>
<tr><td><code>Point</code></td><td>3 × real, in m</td><td>a position: x, y, z</td></tr>
<tr><td><code>Direction</code></td><td>3 × real</td><td>a direction, of length 1</td></tr>
<tr><td><code>Pose</code></td><td><code>xyz</code>, <code>rpy</code></td><td>a frame given in another: where its origin is and how it is turned</td></tr>
<tr><td><code>Ends</code></td><td><a href="Schemas/graph">end</a> → <a href="#value-types">Pose</a></td><td>each end's port in the frame of the join</td></tr>
<tr><td><code>Placed</code></td><td><code>node</code>, <code>parent</code>, <code>edge</code>, <code>position</code>, <code>rotation</code></td><td>where a node is in the world, and how it was reached from its root</td></tr>
</tbody>
</table>

## Rules
<table>
<thead><tr><th>Rule</th><th>On</th><th>By</th></tr></thead>
<tbody>
<tr><td>Every port of a node type has a pose, which may be an empty one.</td><td>node types</td><td><code>every_port_has_a_pose</code></td></tr>
<tr><td>Each separate piece of a robot has exactly one node marked as its root.</td><td>robot</td><td><code>one_root_a_piece</code></td></tr>
<tr><td>A direction has length 1, to within a millionth.</td><td>every <code>Direction</code></td><td><code>unit_length</code></td></tr>
</tbody>
</table>

## Functions
<p>For expressions and constraints:</p>
<table>
<thead><tr><th>Call</th><th>Gives</th></tr></thead>
<tbody>
<tr><td><code>frames.roots()</code></td><td>The nodes marked as roots, one for each separate piece.</td></tr>
<tr><td><code>frames.parent(node)</code></td><td>The node that the one with this id was reached from, or None for a root.</td></tr>
<tr><td><code>frames.children(node)</code></td><td>The nodes reached from the one with this id.</td></tr>
<tr><td><code>frames.subtree(node)</code></td><td>The node with this id and all that hangs from it.</td></tr>
<tr><td><code>frames.depth(node=None)</code></td><td>How many edges a node is from its root; without a node, the most of any.</td></tr>
<tr><td><code>frames.position(node, point=[0, 0, 0])</code></td><td>Where a point given in a node's frame is in the world, with every joint at rest.</td></tr>
</tbody>
</table>

## Worked out in Python
<table>
<thead><tr><th>What</th><th>By</th><th>How</th></tr></thead>
<tbody>
<tr><td><code>layout</code>, on the robot</td><td><code>placed</code></td><td>The derived field <code>frames.layout</code>: one entry for each node, a root before what hangs from it.</td></tr>
</tbody>
</table>
<!-- /schema -->
