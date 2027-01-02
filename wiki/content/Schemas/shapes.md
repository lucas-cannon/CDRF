---
title: shapes
summary: "The geometry of a part: named shapes, each stated once, that other schemas draw, collide, or give a material by name."
source:
  - src/cdrf/standard/shapes.json
  - src/cdrf/standard/shapes.star
order: 3
---

A shape is a piece of geometry with a name, and nothing more. Other schemas use the name to say what the shape is for:

```mermaid
flowchart LR
    S(["The knee's shape<br/><b>link</b>, a capsule"]) --> V["<b>visual</b><br/>it is drawn, in red"]
    S --> C["<b>collision</b><br/>it can touch things"]
    S --> M["<b>materials</b><br/>it is plastic"]
    M --> R["<b>rigid_body</b><br/>its volume and density<br/>give a mass"]
```

<!-- snippet: examples/walker.cdrf | space.node_types.Knee | keep shapes, visual, collision, materials -->
```json
"Knee": {
  "shapes": {
    "geometry": {
      "link": {
        "pose": {"xyz": ["${length/2}", 0, 0], "rpy": [0, "${pi/2}", 0]},
        "capsule": {"radius": "${knee_radius}", "length": "${length}"}
      }
    }
  },
  "visual": {"shapes": {"link": {"color": [0.8, 0.3, 0.2, 1]}}},
  "collision": {"shapes": {"link": {}}},
  "materials": {"shapes": {"link": {"material": "plastic"}}},
  …
}
```
<!-- /snippet -->

When a part should look different from what collides, give it two shapes.

## The kinds
<!-- drawing: shapes -->
<svg viewBox="-90 -52 560 278" role="img" aria-label="The kinds of shape and their sizes: box, sphere, cylinder, capsule, ellipsoid, mesh" style="display:block;width:100%;max-width:600px;margin:1rem auto;font-family:var(--bodyFont);font-size:13px" fill="currentColor">
<g transform="translate(0 0)"><path d="M-36 -12H20V28H-36ZM-36 -12L-20 -28H36L20 -12ZM20 -12L36 -28V12L20 28Z" fill="#cc4d33" fill-opacity="0.35" stroke="#cc4d33"/><text x="-8" y="42" text-anchor="middle" font-size="11">x</text><text x="33" y="28" font-size="11">y</text><text x="-44" y="12" text-anchor="end" font-size="11">z</text><text x="0" y="62" text-anchor="middle" font-weight="600">box</text><text x="0" y="77" text-anchor="middle" font-size="11">size</text></g>
<g transform="translate(190 0)"><circle r="30" fill="#cc4d33" fill-opacity="0.35" stroke="#cc4d33"/><circle cx="0" cy="0" r="2"/><line x1="0" y1="0" x2="30" y2="0" stroke="currentColor" stroke-width="1.2"/><text x="36" y="4" font-size="11">radius</text><text x="0" y="62" text-anchor="middle" font-weight="600">sphere</text><text x="0" y="77" text-anchor="middle" font-size="11">radius</text></g>
<g transform="translate(380 0)"><path d="M-20 -24V24A20 6 0 0 0 20 24V-24" fill="#cc4d33" fill-opacity="0.35" stroke="#cc4d33"/><ellipse cy="-24" rx="20" ry="6" fill="#cc4d33" fill-opacity="0.35" stroke="#cc4d33"/><line x1="0" y1="38" x2="0" y2="-38" stroke="#3d85c6" stroke-width="0.9" stroke-dasharray="4 3"/><text x="4" y="-38" font-size="11" fill="#3d85c6">z</text><line x1="0" y1="-24" x2="20" y2="-24" stroke="currentColor" stroke-width="1.2"/><text x="25" y="-24" font-size="11">radius</text><line x1="-32" y1="-24" x2="-32" y2="24" stroke="currentColor" stroke-width="1.2"/><line x1="-35" y1="-24" x2="-29" y2="-24" stroke="currentColor" stroke-width="1.2"/><line x1="-35" y1="24" x2="-29" y2="24" stroke="currentColor" stroke-width="1.2"/><text x="-38" y="4" text-anchor="end" font-size="11">length</text><text x="0" y="62" text-anchor="middle" font-weight="600">cylinder</text><text x="0" y="77" text-anchor="middle" font-size="11">radius, length</text></g>
<g transform="translate(0 142)"><rect x="-16" y="-36" width="32" height="72" rx="16" fill="#cc4d33" fill-opacity="0.35" stroke="#cc4d33"/><line x1="0" y1="44" x2="0" y2="-44" stroke="#3d85c6" stroke-width="0.9" stroke-dasharray="4 3"/><text x="4" y="-44" font-size="11" fill="#3d85c6">z</text><line x1="0" y1="-20" x2="16" y2="-20" stroke="currentColor" stroke-width="1.2"/><text x="22" y="-18" font-size="11">radius</text><line x1="-28" y1="-20" x2="-28" y2="20" stroke="currentColor" stroke-width="1.2"/><line x1="-31" y1="-20" x2="-25" y2="-20" stroke="currentColor" stroke-width="1.2"/><line x1="-31" y1="20" x2="-25" y2="20" stroke="currentColor" stroke-width="1.2"/><text x="-34" y="4" text-anchor="end" font-size="11">length</text><text x="0" y="62" text-anchor="middle" font-weight="600">capsule</text><text x="0" y="77" text-anchor="middle" font-size="11">radius, length</text></g>
<g transform="translate(190 142)"><ellipse rx="40" ry="24" fill="#cc4d33" fill-opacity="0.35" stroke="#cc4d33"/><circle cx="0" cy="0" r="2"/><line x1="0" y1="0" x2="40" y2="0" stroke="currentColor" stroke-width="1.2"/><line x1="0" y1="0" x2="0" y2="-24" stroke="currentColor" stroke-width="1.2"/><text x="46" y="4" font-size="11">radii</text><text x="0" y="62" text-anchor="middle" font-weight="600">ellipsoid</text><text x="0" y="77" text-anchor="middle" font-size="11">radii</text></g>
<g transform="translate(380 142)"><path d="M-34 14L-22 -22L8 -32L36 -8L26 22L-6 30Z" fill="#cc4d33" fill-opacity="0.35" stroke="#cc4d33"/><path d="M-34 14L-4 -2L-22 -22M8 -32L-4 -2L36 -8M26 22L-4 -2L-6 30" fill="none" stroke="#cc4d33"/><text x="0" y="62" text-anchor="middle" font-weight="600">mesh</text><text x="0" y="77" text-anchor="middle" font-size="11">file, scale</text></g>
</svg>
<!-- /drawing -->

Each sits on its own frame, which `pose` places on the part. A box's `size` is its full lengths, and an ellipsoid's `radii` are
half lengths.

A **mesh** brings geometry only. Its colour, its material and its mass are stated in the CDRF file like those of any other shape.

<!-- schema: generated by wiki/build_schemas.py, do not edit -->
<table>
<thead><tr><th>Version</th><th>Builds on</th><th>Needed by</th><th>In the sets</th></tr></thead>
<tbody>
<tr><td>1.0</td><td><a href="Schemas/frames">frames</a>, <a href="Schemas/graph">graph</a></td><td><a href="Schemas/collision">collision</a>, <a href="Schemas/contact">contact</a>, <a href="Schemas/materials">materials</a>, <a href="Schemas/rigid_body">rigid_body</a>, <a href="Schemas/visual">visual</a></td><td><a href="Schemas/index#set-rigid_body_sim-1-0">rigid_body_sim 1.0</a></td></tr>
</tbody>
</table>
<div class="sm-single"><div class="sm-scroll">
<svg class="sm-links" data-fields="shapes" viewBox="0 0 654 256" width="654" style="min-width:620px" role="group" aria-label="The fields of shapes, and those they are joined to">
<g class="sm-fields needs"><rect x="8" y="106" width="120" height="44" rx="6" fill="none" stroke="currentColor"/>
<g class="sm-name" data-pick="frames" role="button" tabindex="0" aria-label="frames"><rect x="8" y="106" width="120" height="22" rx="6" fill="none"/><text x="18" y="117" dominant-baseline="central" fill="currentColor">frames</text></g>
<g><title>Pose</title><text x="18" y="139" dominant-baseline="central" fill="currentColor">Pose<tspan class="sm-where" dx="8">value type</tspan></text></g>
</g>
<g class="sm-fields picked"><rect x="218" y="106" width="169" height="44" rx="6" fill="none" stroke="currentColor"/>
<g class="sm-name"><rect x="218" y="106" width="169" height="22" rx="6" fill="none"/><text x="228" y="117" dominant-baseline="central" fill="currentColor">shapes</text></g>
<g><title>shape name → the shape</title><text x="228" y="139" dominant-baseline="central" fill="currentColor">geometry<tspan class="sm-where" dx="8">on node types</tspan></text></g>
</g>
<g class="sm-fields needed"><rect x="477" y="8" width="169" height="44" rx="6" fill="none" stroke="currentColor"/>
<g class="sm-name" data-pick="collision" role="button" tabindex="0" aria-label="collision"><rect x="477" y="8" width="169" height="22" rx="6" fill="none"/><text x="487" y="19" dominant-baseline="central" fill="currentColor">collision</text></g>
<g><title>the shapes that collide</title><text x="487" y="41" dominant-baseline="central" fill="currentColor">shapes<tspan class="sm-where" dx="8">on node types</tspan></text></g>
</g>
<g class="sm-fields needed"><rect x="477" y="66" width="169" height="66" rx="6" fill="none" stroke="currentColor"/>
<g class="sm-name" data-pick="contact" role="button" tabindex="0" aria-label="contact"><rect x="477" y="66" width="169" height="22" rx="6" fill="none"/><text x="487" y="77" dominant-baseline="central" fill="currentColor">contact</text></g>
<g><title>what one shape has instead of its material&#x27;s</title><text x="487" y="99" dominant-baseline="central" fill="currentColor">shapes<tspan class="sm-where" dx="8">on node types</tspan></text></g>
<g><title>how each shape touches, its material&#x27;s surface included</title><text x="487" y="121" dominant-baseline="central" fill="currentColor">surfaces<tspan class="sm-where" dx="8">on node types</tspan></text></g>
</g>
<g class="sm-fields needed"><rect x="477" y="146" width="169" height="44" rx="6" fill="none" stroke="currentColor"/>
<g class="sm-name" data-pick="materials" role="button" tabindex="0" aria-label="materials"><rect x="477" y="146" width="169" height="22" rx="6" fill="none"/><text x="487" y="157" dominant-baseline="central" fill="currentColor">materials</text></g>
<g><title>the material of each shape</title><text x="487" y="179" dominant-baseline="central" fill="currentColor">shapes<tspan class="sm-where" dx="8">on node types</tspan></text></g>
</g>
<g class="sm-fields needed"><rect x="477" y="204" width="169" height="44" rx="6" fill="none" stroke="currentColor"/>
<g class="sm-name" data-pick="visual" role="button" tabindex="0" aria-label="visual"><rect x="477" y="204" width="169" height="22" rx="6" fill="none"/><text x="487" y="215" dominant-baseline="central" fill="currentColor">visual</text></g>
<g><title>the shapes that are drawn</title><text x="487" y="237" dominant-baseline="central" fill="currentColor">shapes<tspan class="sm-where" dx="8">on node types</tspan></text></g>
</g>
<path class="sm-link needs" fill="none" stroke="currentColor" d="M218 139C173 139 173 139 128 139M135 135L128 139L135 143"/>
<path class="sm-link needed" fill="none" stroke="currentColor" d="M477 41C432 41 432 139 387 139M394 135L387 139L394 143"/>
<path class="sm-link needed" fill="none" stroke="currentColor" d="M477 99C432 99 432 139 387 139M394 135L387 139L394 143"/>
<path class="sm-link needed" fill="none" stroke="currentColor" d="M477 121C432 121 432 139 387 139M394 135L387 139L394 143"/>
<path class="sm-link needed" fill="none" stroke="currentColor" d="M477 179C432 179 432 139 387 139M394 135L387 139L394 143"/>
<path class="sm-link needed" fill="none" stroke="currentColor" d="M477 237C432 237 432 139 387 139M394 135L387 139L394 143"/>
</svg>
</div>
<p>The small text says where in the file a field is written.</p>
<p>These build on it, and no field of theirs points at it: <a href="Schemas/rigid_body">rigid_body</a></p>
</div>

## Fields

### On node types
<table>
<thead><tr><th>Field</th><th>Type</th><th>Default</th><th>Meaning</th></tr></thead>
<tbody>
<tr><td><code>geometry</code></td><td>shape → <a href="#value-types">Shape</a></td><td>empty</td><td>shape name → the shape</td></tr>
<tr><td><code>geometry.*.pose</code></td><td><a href="Schemas/frames#value-types">frames.Pose</a></td><td>empty</td><td>the shape's frame in the node's</td></tr>
<tr><td><code>geometry.*.box</code></td><td><a href="#value-types">Box</a></td><td>optional</td><td>makes the shape a box</td></tr>
<tr><td><code>geometry.*.box.size</code></td><td>3 × real, in m</td><td><strong>required</strong></td><td>full lengths along x, y and z</td></tr>
<tr><td><code>geometry.*.sphere</code></td><td><a href="#value-types">Sphere</a></td><td>optional</td><td>makes the shape a ball</td></tr>
<tr><td><code>geometry.*.sphere.radius</code></td><td>real, in m</td><td><strong>required</strong></td><td>from the centre to the surface</td></tr>
<tr><td><code>geometry.*.cylinder</code></td><td><a href="#value-types">Cylinder</a></td><td>optional</td><td>makes the shape a cylinder</td></tr>
<tr><td><code>geometry.*.cylinder.radius</code></td><td>real, in m</td><td><strong>required</strong></td><td>from the axis to the side</td></tr>
<tr><td><code>geometry.*.cylinder.length</code></td><td>real, in m</td><td><strong>required</strong></td><td>along z</td></tr>
<tr><td><code>geometry.*.capsule</code></td><td><a href="#value-types">Capsule</a></td><td>optional</td><td>makes the shape a cylinder with round caps</td></tr>
<tr><td><code>geometry.*.capsule.radius</code></td><td>real, in m</td><td><strong>required</strong></td><td>of the cylinder and of its caps</td></tr>
<tr><td><code>geometry.*.capsule.length</code></td><td>real, in m</td><td><strong>required</strong></td><td>along z, without the two round caps</td></tr>
<tr><td><code>geometry.*.ellipsoid</code></td><td><a href="#value-types">Ellipsoid</a></td><td>optional</td><td>makes the shape a stretched ball</td></tr>
<tr><td><code>geometry.*.ellipsoid.radii</code></td><td>3 × real, in m</td><td><strong>required</strong></td><td>half lengths along x, y and z</td></tr>
<tr><td><code>geometry.*.mesh</code></td><td><a href="#value-types">Mesh</a></td><td>optional</td><td>makes the shape a mesh from a file</td></tr>
<tr><td><code>geometry.*.mesh.file</code></td><td>file</td><td><strong>required</strong></td><td>a triangle mesh, in metres</td></tr>
<tr><td><code>geometry.*.mesh.scale</code></td><td>3 × real</td><td><code>[1, 1, 1]</code></td><td>along the mesh's own axes; a negative one mirrors it</td></tr>
</tbody>
</table>

## Value types
<table>
<thead><tr><th>Type</th><th>Holds</th><th>What it is</th></tr></thead>
<tbody>
<tr><td><code>Box</code></td><td><code>size</code></td><td>a box, centred on the shape's frame</td></tr>
<tr><td><code>Sphere</code></td><td><code>radius</code></td><td>a ball, centred on the shape's frame</td></tr>
<tr><td><code>Cylinder</code></td><td><code>radius</code>, <code>length</code></td><td>a cylinder along z, centred on the shape's frame</td></tr>
<tr><td><code>Capsule</code></td><td><code>radius</code>, <code>length</code></td><td>a cylinder along z with a round cap on each end, centred on the shape's frame</td></tr>
<tr><td><code>Ellipsoid</code></td><td><code>radii</code></td><td>a stretched ball, centred on the shape's frame</td></tr>
<tr><td><code>Mesh</code></td><td><code>file</code>, <code>scale</code></td><td>a surface of triangles, read from a file</td></tr>
<tr><td><code>Shape</code></td><td><code>pose</code>, <code>box</code>, <code>sphere</code>, <code>cylinder</code>, <code>capsule</code>, <code>ellipsoid</code>, <code>mesh</code></td><td>one piece of a part's geometry: exactly one kind of shape, and where it is</td></tr>
</tbody>
</table>

## Rules
<table>
<thead><tr><th>Rule</th><th>On</th><th>By</th></tr></thead>
<tbody>
<tr><td>A shape is exactly one kind, its sizes are more than 0, and a mesh's scale is not 0.</td><td>every <code>Shape</code></td><td><code>one_solid</code></td></tr>
</tbody>
</table>
<!-- /schema -->
