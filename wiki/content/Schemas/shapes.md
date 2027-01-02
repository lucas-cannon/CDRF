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
| Version | Builds on | Needed by | In the sets |
|---|---|---|---|
| 1.0 | [[Schemas/graph\|graph]], [[Schemas/frames\|frames]] | [[Schemas/collision\|collision]], [[Schemas/contact\|contact]], [[Schemas/materials\|materials]], [[Schemas/rigid_body\|rigid_body]], [[Schemas/visual\|visual]] | [[Schemas/Sets\|rigid_body_sim 1.0]] |

```mermaid
flowchart RL
  subgraph below["builds on"]
    s_frames["frames"]
  end
  subgraph above["needed by"]
    s_collision["collision"]
    s_materials["materials"]
    s_visual["visual"]
  end
  s_shapes(["<b>shapes</b>"])
  s_collision --> s_shapes
  s_materials --> s_shapes
  s_shapes --> s_frames
  s_visual --> s_shapes
```

## Fields
### On node types
| Field | Type | Default | Meaning |
|---|---|---|---|
| `geometry` | shape → [[#Value types\|Shape]] | empty | shape name → the shape |
| `geometry.*.pose` | [[Schemas/frames#Value types\|frames.Pose]] | empty | the shape's frame in the node's |
| `geometry.*.box` | [[#Value types\|Box]] | optional | makes the shape a box |
| `geometry.*.box.size` | 3 × real, in m | **required** | full lengths along x, y and z |
| `geometry.*.sphere` | [[#Value types\|Sphere]] | optional | makes the shape a ball |
| `geometry.*.sphere.radius` | real, in m | **required** | from the centre to the surface |
| `geometry.*.cylinder` | [[#Value types\|Cylinder]] | optional | makes the shape a cylinder |
| `geometry.*.cylinder.radius` | real, in m | **required** | from the axis to the side |
| `geometry.*.cylinder.length` | real, in m | **required** | along z |
| `geometry.*.capsule` | [[#Value types\|Capsule]] | optional | makes the shape a cylinder with round caps |
| `geometry.*.capsule.radius` | real, in m | **required** | of the cylinder and of its caps |
| `geometry.*.capsule.length` | real, in m | **required** | along z, without the two round caps |
| `geometry.*.ellipsoid` | [[#Value types\|Ellipsoid]] | optional | makes the shape a stretched ball |
| `geometry.*.ellipsoid.radii` | 3 × real, in m | **required** | half lengths along x, y and z |
| `geometry.*.mesh` | [[#Value types\|Mesh]] | optional | makes the shape a mesh from a file |
| `geometry.*.mesh.file` | file | **required** | a triangle mesh, in metres |
| `geometry.*.mesh.scale` | 3 × real | `[1, 1, 1]` | along the mesh's own axes; a negative one mirrors it |

## Value types
| Type | Holds | What it is |
|---|---|---|
| `Box` | `size` | a box, centred on the shape's frame |
| `Sphere` | `radius` | a ball, centred on the shape's frame |
| `Cylinder` | `radius`, `length` | a cylinder along z, centred on the shape's frame |
| `Capsule` | `radius`, `length` | a cylinder along z with a round cap on each end, centred on the shape's frame |
| `Ellipsoid` | `radii` | a stretched ball, centred on the shape's frame |
| `Mesh` | `file`, `scale` | a surface of triangles, read from a file |
| `Shape` | `pose`, `box`, `sphere`, `cylinder`, `capsule`, `ellipsoid`, `mesh` | one piece of a part's geometry: exactly one kind of shape, and where it is |

## Rules
- A shape is exactly one kind, its sizes are more than 0, and a mesh's scale is not 0. *(every `Shape`)*
<!-- /schema -->
