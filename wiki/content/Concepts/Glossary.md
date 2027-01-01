---
title: Glossary
tags: [leaf]
---
## Summary
Every CDRF term, one line each, linked to its page. A term marked *(4.0)* is not in format 5.0.

## Details
| Term | Lives in | Meaning |
|---|---|---|
| **Anchor** | both | where a node is held to the world; without joints of its own it is held still. See [[Reference/15 Frames\|§18 Frames]], and [[Anchors]] for format 4.0 |
| **Asset** | space | a file (mesh, texture, schema) a space uses, listed with its hash. See [[Assets]] |
| **At rest** | graph | with every joint at zero: how a robot is laid out. See [[Reference/15 Frames\|§18 Frames]] |
| **Base** | converter | the node a tree converter builds out from: the [[Root]] of the piece. See [[Layout]] |
| **Body** | space | what a node type is made of: shapes, mass, or a deformable mesh. See [[Concepts/Space/Node types/Body/index\|Body]] |
| **Builds on** | schema | a schema builds on another when it uses that one's values, elements or functions. See [[Reference/11 Schemas\|§14 Schemas]] |
| **Collision group** | space | a name for shapes that collide only with the groups it lists. See [[Reference/18 Collision\|§21 Collision]] |
| **Component** | graph | a named group of parts on a robot, such as its left leg. See [[Reference/14 Components\|§17 Components]] |
| **Converter** | tool | a program that writes one robot as one simulator's file, reading it through its schemas. See [[Pipeline/Converters/index\|Converters]] |
| **Coupling** | space | a hyperedge type that makes one joint (the follower) follow another (the leader) at a fixed ratio. See [[Couplings]] |
| **Direction** | both | three numbers of length 1, such as an axis. See [[Reference/15 Frames\|§18 Frames]] |
| **Drive** | space | what drives a joint, such as a motor; it points at its joint. See [[Reference/27 Drives\|§30 Drives]], and [[Drives]] for format 4.0 |
| **Driver** *(4.0)* | space | which drive turns a joint: the parent's, the child's, or none. See [[Joints]] |
| **Edge** | graph | one join between two ports, on two nodes. See [[Edges]] |
| **Edge type** | space | a permitted join between two kinds of part. See [[Concepts/Space/Edge types/index\|Edge types]] |
| **End** | both | one of the two sides of an edge. The two have names, and neither is the parent. See [[Reference/08 Graph\|§10 Graph]] |
| **Expression** | space | a `${…}` value computed from features and parameters. See [[Expressions]] |
| **Feature** | both | a named, typed knob on a type, which each node, edge or hyperedge may set. See [[Features]] |
| **Field** | both | one named value a schema defines, on a type, an instance, a robot or the space. See [[Reference/11 Schemas\|§14 Schemas]] |
| **Frame** | both | a place and an orientation, to give positions in: a node's, a join's or the world's. See [[Reference/15 Frames\|§18 Frames]] |
| **Graph** | graph | a robot's nodes, edges and hyperedges; in format 4.0, the word for a robot. See [[Reference/08 Graph\|§10 Graph]], and [[Concepts/Graph/index\|Graph]] for format 4.0 |
| **Hyperedge** | graph | one relation over several nodes or edges, such as a coupling or tendon. See [[Hyperedges]] |
| **Hyperedge type** | space | a kind of relation over several nodes or edges. See [[Concepts/Space/Hyperedge types/index\|Hyperedge types]] |
| **Importer** | converter | reads an existing robot file once into a starting `.cdrf`. See [[Importers]] |
| **Joint** | space | one way two joined parts, or a part and the world, can move against each other: a turn or a slide. See [[Reference/23 Joints\|§26 Joints]], and [[Joints]] for format 4.0 |
| **Join frame** | space | an edge's own frame, in which the ports at its two ends sit. See [[Reference/15 Frames\|§18 Frames]] |
| **Layout** | graph | where every node of a robot is in the world, at rest. See [[Reference/15 Frames\|§18 Frames]] |
| **Material** | space | what a shape is made of: its density, and how it touches. See [[Reference/20 Materials\|§23 Materials]], and [[Materials]] for format 4.0 |
| **Member** | graph | the node or edge that fills one role of a hyperedge. See [[Reference/08 Graph\|§10 Graph]] |
| **Named set** | both | a name for several schemas, such as `rigid_body_sim`, which a file writes instead of each of them. See [[Reference/11 Schemas\|§14 Schemas]] |
| **Namespace** *(4.0)* | both | a named region within a collection; references use full dot paths. See [[Reference/03 Space and parameters\|§4 Space]] |
| **Node** | graph | one part in a robot. See [[Nodes]] |
| **Node type** | space | a kind of part. See [[Concepts/Space/Node types/index\|Node types]] |
| **Parameter** | both | a feature of the whole space, like an overall scale; a graph sets the free ones. See [[Parameters]] |
| **Partial hash** | space | the hash of the part of a space a reader knows, when it lacks an optional schema; never the space hash. See [[Reference/10 Hash and defaults\|§12 Space hash]] |
| **Pattern** | space | a way to name many types at once. See [[Patterns]] |
| **Point** | both | a position: three numbers, in metres. See [[Reference/15 Frames\|§18 Frames]] |
| **Port** | space | a named place on a node type where an edge attaches. See [[Ports]] |
| **Port type** | space | what sort of port it is, in plain text: each end of an edge type lists the port types it takes. See [[Reference/08 Graph\|§10 Graph]] |
| **Pose** | both | a frame given in another: an origin and a rotation. See [[Reference/15 Frames\|§18 Frames]] |
| **Range** | both | the values a joint may take, as it reads; a robot may set its own. See [[Reference/24 Joint limits\|§27 Joint limits]] |
| **Relation** | both | what a hyperedge is: something that holds between several nodes or edges, each with a role. See [[Hyperedges]] |
| **Rigid body** | space | a part that moves as one piece and has a mass, stated or worked out from its shapes. See [[Reference/22 Rigid body\|§25 Rigid body]] |
| **Rigid merging** | both | a simulator making one body of parts that can't move against each other. See [[Reference/31 Rigid merging\|§34 Rigid merging]] |
| **Robot** | graph | one robot drawn from a space, held by name in a file's `robots`. See [[Reference/01 Terms and files\|§1–2 Terms and files]] |
| **Role** | space | a named place in a hyperedge type, which one member fills in each hyperedge. See [[Reference/08 Graph\|§10 Graph]] |
| **Schema** | both | a definition of one sort of data: its fields, their types, and the rules they keep. See [[Reference/11 Schemas\|§14 Schemas]] |
| **Sensor** | space | what a part senses, and where on it. See [[Reference/28 Sensors\|§31 Sensors]], and [[Sensors]] for format 4.0 |
| **Set** | tool | the schemas one reading of a file uses. See [[Reference/11 Schemas\|§14 Schemas]] |
| **Shape** | space | a named piece of a part's geometry, such as a box or a mesh. See [[Reference/16 Shapes\|§19 Shapes]] |
| **Sidecar** | converter | a JSON file next to a converter's output, reporting what the target couldn't hold. See [[Sidecar]] |
| **Site** | space | a frame on a node type for sensors, tendons and thrust. See [[Sites]] |
| **Slider-crank** *(4.0)* | space | a hyperedge type whose drive pushes a pin along a rail, and a rod passes the push to a crank. See [[Slider cranks]] |
| **Settings** | space | simulator settings for the whole space: a default material, MuJoCo's integrator and joint limits. See [[Settings]] |
| **Solver** | space | how a simulator should step the robots: time step, integrator, iterations. See [[Reference/32 Solver\|§35 Solver]] |
| **Space** | space | the catalogue of parts and the rules for joining them. See [[Concepts/Space/index\|Space]] |
| **Space hash** | space | the space's identity: a SHA-256 of its canonical form. See [[Space hash]] |
| **Spring** | space | pulls a joint towards a value. See [[Reference/26 Springs\|§29 Springs]] |
| **Stage** | converter | a tiny-mass body a converter puts between two joints in series. See [[Output names]] |
| **Stops** | space | where a joint's parts hit something; a zero offset doesn't move them. See [[Reference/24 Joint limits\|§27 Joint limits]] |
| **Surface** | space | how a material or a shape touches others: friction, bounce, softness. See [[Reference/21 Contact\|§24 Contact]] |
| **Symmetry** | space | a turn that leaves a part the same, so that two ways of attaching it make one robot. See [[Reference/30 Symmetries\|§33 Symmetries]] |
| **Symmetry group** | space | every motion that a part's symmetries make together. See [[Reference/30 Symmetries\|§33 Symmetries]] |
| **Tag** *(4.0)* | space | an author-defined classification on a type, inherited by its graph elements and selected with `#tag`. See [[Patterns]] |
| **Tendon** | space | a hyperedge type that moves joints through a length: a cord's (spatial), or a weighted sum of joint positions (fixed). See [[Tendons]] |
| **Zero offset** | space | how far a joint has moved from the pose its ends are written in when it reads 0. See [[Reference/23 Joints\|§26 Joints]] |
| **Root** | graph | the node a piece of a robot is laid out from: each separate piece marks exactly one. See [[Reference/15 Frames\|§18 Frames]], and [[Root]] for format 4.0 |

## Relates To
- [[Concepts/index|Concepts]]: parent
- [[Reference/01 Terms and files|§1–2 Terms and files]]: the normative term list
