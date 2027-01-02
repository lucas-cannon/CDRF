---
title: Glossary
tags: [leaf]
---
## Summary
Every CDRF term, one line each, linked to its page. A term marked *(4.0)* is not in format 5.0.

## Details
| Term | Lives in | Meaning |
|---|---|---|
| **Anchor** | both | where a node is held to the world; without joints of its own it is held still. See [[Anchors]] |
| **Asset** | space | a file a space uses (a mesh, a texture or a schema of its own), listed with its hash. See [[Core/A file\|Assets]] |
| **At rest** | graph | with every joint at zero: how a robot is laid out. See [[Layout]] |
| **Base** *(4.0)* | converter | the node a converter of format 4.0 builds out from; in format 5.0, each piece's [[Root]]. See [[Pipeline/Converters/index\|Converters]] |
| **Body** | space | what a part is physically made of: its shapes, and its mass. See [[Concepts/Space/Node types/Body/index\|Body]] |
| **Builds on** | schema | a schema builds on another when it uses that one's values, elements or functions. See [[Specification/11 Schemas\|§14 Schemas]] |
| **Collision group** | space | a name for shapes that collide only with the groups it lists. See [[Concepts/Space/Collision\|Collision]] |
| **Compliance** *(4.0)* | space | a spring and damper on the directions a join is supposed to hold. See [[Not yet ported from format 4.0\|compliance]] |
| **Component** | graph | a named group of parts on a robot, such as its left leg. See [[Specification/14 Components\|§17 Components]] |
| **Configured type** | both | a type with one robot's settings filled in, such as a knee 0.05 m long; which node or edge has it does not matter. See [[Core/What is remembered\|What is remembered]] |
| **Constraint** | space | a rule a robot must keep that a range alone can't say. See [[Core/How a schema works\|Constraints]] |
| **Converter** | tool | a program that writes one robot as one simulator's file, reading it through its schemas. See [[Pipeline/Converters/index\|Converters]] |
| **Coupling** *(4.0)* | space | a hyperedge type that makes one joint (the follower) follow another (the leader) at a fixed ratio. See [[Not yet ported from format 4.0\|couplings]] |
| **Deformable body** *(4.0)* | space | a part that bends and squashes instead of staying rigid. See [[Not yet ported from format 4.0\|deformable bodies]] |
| **Direction** | both | three numbers of length 1, such as an axis. See [[Specification/15 Frames\|§18 Frames]] |
| **Drive** | space | what drives a joint, such as a motor; it points at its joint. See [[Concepts/Space/Node types/Drives\|Drives]] |
| **Driver** *(4.0)* | space | which drive turns a joint: the parent's, the child's, or none. In format 5.0 a [[Concepts/Space/Node types/Drives\|drive]] points at its joint instead. See [[Not yet ported from format 4.0\|what 4.0 had]] |
| **Edge** | graph | one join between two ports, on two nodes. See [[Edges]] |
| **Edge type** | space | a permitted join between two kinds of port. See [[Concepts/Space/Edge types/index\|Edge types]] |
| **End** | both | one of the two sides of an edge. The two have names, and neither is the parent. See [[Concepts/Space/Edge types/index\|Edge types]] |
| **Expression** | space | a `${…}` value worked out from features and parameters. See [[Core/Expressions\|Expressions]] |
| **Feature** | both | a named, typed knob on a type, which each node, edge or hyperedge may set. See [[Core/Values\|Features]] |
| **Field** | both | one named value a schema defines, on a type, an instance, a robot or the space. See [[Specification/11 Schemas\|§14 Schemas]] |
| **Frame** | both | a place and an orientation, to give positions in: a node's, a join's or the world's. See [[Frames and units]] |
| **Graph** | graph | the parts of a robot and how they are joined: its nodes, edges and hyperedges; in format 4.0, the word for a robot. See [[Concepts/Graph/index\|Graph]] |
| **Hyperedge** | graph | one relation in a robot over several nodes or edges, each with a role in it. See [[Hyperedges]] |
| **Hyperedge type** | space | a kind of relation over several nodes or edges, each playing a role. See [[Concepts/Space/Hyperedge types/index\|Hyperedge types]] |
| **Import** *(4.0)* | space | one space using another's parts. See [[Not yet ported from format 4.0\|imports]] |
| **Importer** *(4.0)* | converter | reads an existing robot file once into a starting `.cdrf`. See [[Not yet ported from format 4.0\|importers]] |
| **Join** | graph | an edge with the nodes at its ends, or a hyperedge with its members, taken together. Which port is at which end is part of it. See [[Core/What is remembered\|What is remembered]] |
| **Join frame** | space | an edge's own frame, in which the ports at its two ends sit. See [[Concepts/Space/Edge types/index\|Edge types]] |
| **Joint** | space | one way two joined parts, or a part and the world, can move against each other: a turn or a slide. See [[Concepts/Space/Edge types/Joints\|Joints]] |
| **Layout** | graph | where every node of a robot is in the world, at rest. See [[Layout]] |
| **Material** | space | what a shape is made of: its density, and how it touches. See [[Concepts/Space/Materials\|Materials]] |
| **Member** | graph | the node or edge that fills one role of a hyperedge. See [[Hyperedges]] |
| **Named set** | both | a name for several schemas, such as `rigid_body_sim`, which a file writes instead of each of them. See [[Specification/11 Schemas\|§14 Schemas]] |
| **Namespace** *(4.0)* | both | a named region within a collection; references use full dot paths. See [[Specification/03 Space and parameters\|§4 Space]] |
| **Node** | graph | one part in a robot. See [[Nodes]] |
| **Node type** | space | a kind of part. See [[Concepts/Space/Node types/index\|Node types]] |
| **Not finished** | tool | what a reader says of a robot or a space that hit a limit or was cancelled: neither valid nor invalid. See [[Specification/02 Values\|§3 Values]] |
| **Parameter** | both | a feature of the whole space, like an overall scale; a robot sets the free ones. See [[Core/Values\|Parameters]] |
| **Partial hash** | space | the hash of the part of a space a reader knows, when it lacks an optional schema; never the space hash. See [[Core/Space hash\|Space hash]] |
| **Pattern** | space | a way to name one or many types at once. See [[Core/Values\|Patterns]] |
| **Point** | both | a position: three numbers, in metres. See [[Specification/15 Frames\|§18 Frames]] |
| **Port** | space | a named place on a part where another part plugs in. See [[Ports]] |
| **Port type** | space | what sort of port it is, in plain text: each end of an edge type lists the port types it takes. See [[Ports]] |
| **Pose** | both | a frame given in another: an origin and a rotation. See [[Frames and units]] |
| **Range** | both | the values a joint may take, as it reads; an edge of a robot may set its own. See [[Concepts/Space/Edge types/Joints\|Joints]] |
| **Relation** | both | what a hyperedge is: something that holds between several nodes or edges, each with a role. See [[Hyperedges]] |
| **Resolve** | tool | turn a robot from a description into values. See [[Core/Reading a robot\|Reading a robot]] |
| **Rigid body** | space | a part that moves as one piece and has a mass, stated or worked out from its shapes. See [[Mass and inertia]] |
| **Rigid merging** | both | a simulator making one body of parts that can't move against each other. See [[Specification/31 Rigid merging\|§34 Rigid merging]] |
| **Robot** | graph | one robot drawn from a space, held by name in a file's `robots`. See [[Specification/01 Terms and files\|§1–2 Terms and files]] |
| **Role** | space | a named place in a hyperedge type, which one member fills in each hyperedge. See [[Concepts/Space/Hyperedge types/index\|Hyperedge types]] |
| **Root** | graph | the node a piece of a robot is laid out from: each separate piece marks exactly one. See [[Root]] |
| **Schema** | both | a definition of one sort of data: its fields, their types, and the rules they keep. See [[Specification/11 Schemas\|§14 Schemas]] |
| **Sensor** | space | what a part senses, and where on it. See [[Concepts/Space/Node types/Sensors\|Sensors]] |
| **Set** | tool | the schemas one reading of a file uses. See [[Core/Reading a robot\|Reading a robot]] |
| **Settings** *(4.0)* | space | simulator settings for the whole space: a default material, MuJoCo's integrator and joint limits. Format 5.0 has the [[Specification/32 Solver\|solver]] schema for some. See [[Not yet ported from format 4.0\|settings]] |
| **Shape** | space | a named piece of a part's geometry, such as a box or a mesh. See [[Concepts/Space/Node types/Body/Shapes\|Shapes]] |
| **Sidecar** | converter | a JSON file next to a converter's output, reporting what the target couldn't hold. See [[Sidecar]] |
| **Site** *(4.0)* | space | a marked spot on a part, for sensors, tendons and thrust. See [[Not yet ported from format 4.0\|sites]] |
| **Slider-crank** *(4.0)* | space | a hyperedge type whose drive pushes a pin along a rail, and a rod passes the push to a crank. See [[Not yet ported from format 4.0\|slider cranks]] |
| **Solver** | space | how a simulator should step the robots: time step, integrator, iterations. See [[Specification/32 Solver\|§35 Solver]] |
| **Space** | space | the catalogue of parts and the rules for joining them. See [[Core/A file\|Space]] |
| **Space hash** | space | the space's identity: a SHA-256 of its canonical form. See [[Core/Space hash\|Space hash]] |
| **Spring** | space | pulls a joint towards a value. See [[Specification/26 Springs\|§29 Springs]] |
| **Stage** | converter | a tiny-mass body a converter puts between two joints in series. See [[Pipeline/Converters/index\|Converters]] |
| **Stops** | space | where a joint's parts hit something; a zero offset doesn't move them. See [[Concepts/Space/Edge types/Joints\|Joints]] |
| **Surface** | space | how a material or a shape touches others: friction, bounce, softness. See [[Concepts/Space/Materials\|Materials]] |
| **Symmetry** | space | a turn that leaves a part the same, so that two ways of attaching it make one robot. See [[Specification/30 Symmetries\|§33 Symmetries]] |
| **Symmetry group** | space | every motion that a part's symmetries make together. See [[Specification/30 Symmetries\|§33 Symmetries]] |
| **Tag** *(4.0)* | space | an author-defined classification on a type, inherited by its graph elements and selected with `#tag`. See [[Core/Values\|Patterns]] |
| **Tendon** *(4.0)* | space | a hyperedge type that moves joints through a length: a cord's (spatial), or a weighted sum of joint positions (fixed). See [[Not yet ported from format 4.0\|tendons]] |
| **Where** *(4.0)* | space | a condition on an edge type, on the features of the parts it joins. See [[Not yet ported from format 4.0\|where]] |
| **Zero offset** | space | how far a joint has moved from the pose its ends are written in when it reads 0. See [[Specification/23 Joints\|§26 Joints]] |

## Relates To
- [[Core/index|Core]]: parent
- [[Specification/01 Terms and files|§1–2 Terms and files]]: the normative term list
