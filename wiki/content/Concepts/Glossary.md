---
title: Glossary
tags: [leaf]
---
## Summary
Every CDRF term, one line each, linked to its page. A term marked *(4.0)* is not in format 5.0.

## Details
| Term | Lives in | Meaning |
|---|---|---|
| **Anchor** | space | how a node is held to the world: welded, on rails, or floating. See [[Anchors]] |
| **Asset** | space | a file (mesh, texture, schema) a space uses, listed with its hash. See [[Assets]] |
| **Base** | converter | the node a tree converter builds out from: the root, else the first anchored node. See [[Layout]] |
| **Body** | space | what a node type is made of: shapes, mass, or a deformable mesh. See [[Concepts/Space/Node types/Body/index\|Body]] |
| **Builds on** | schema | a schema builds on another when it uses that one's values, elements or functions. See [[Reference/11 Schemas\|§14 Schemas]] |
| **Component** | graph | a named group of parts on a robot, such as its left leg. See [[Reference/14 Components\|§17 Components]] |
| **Converter** | tool | a program that writes a graph as one simulator's robot file. See [[Pipeline/Converters/index\|Converters]] |
| **Coupling** | space | a hyperedge type that makes one joint (the follower) follow another (the leader) at a fixed ratio. See [[Couplings]] |
| **Drive** | space | an actuator on a node type. See [[Drives]] |
| **Driver** | space | which drive turns a joint: the parent's, the child's, or none. See [[Joints]] |
| **Edge** | graph | one join between two ports, on two nodes. See [[Edges]] |
| **Edge type** | space | a permitted join between two kinds of part. See [[Concepts/Space/Edge types/index\|Edge types]] |
| **End** | both | one of the two sides of an edge. The two have names, and neither is the parent. See [[Reference/08 Graph\|§10 Graph]] |
| **Expression** | space | a `${…}` value computed from features and parameters. See [[Expressions]] |
| **Feature** | both | a named, typed knob on a type, which each node, edge or hyperedge may set. See [[Features]] |
| **Field** | both | one named value a schema defines, on a type, an instance, a robot or the space. See [[Reference/11 Schemas\|§14 Schemas]] |
| **Graph** | graph | one robot drawn from a space. See [[Concepts/Graph/index\|Graph]] |
| **Hyperedge** | graph | one relation over several nodes or edges, such as a coupling or tendon. See [[Hyperedges]] |
| **Hyperedge type** | space | a kind of relation over several nodes or edges. See [[Concepts/Space/Hyperedge types/index\|Hyperedge types]] |
| **Importer** | converter | reads an existing robot file once into a starting `.cdrf`. See [[Importers]] |
| **Material** | space | density, friction and contact properties. See [[Materials]] |
| **Member** | graph | the node or edge that fills one role of a hyperedge. See [[Reference/08 Graph\|§10 Graph]] |
| **Namespace** *(4.0)* | both | a named region within a collection; references use full dot paths. See [[Reference/03 Space and parameters\|§4 Space]] |
| **Node** | graph | one part in a robot. See [[Nodes]] |
| **Node type** | space | a kind of part. See [[Concepts/Space/Node types/index\|Node types]] |
| **Parameter** | both | a feature of the whole space, like an overall scale; a graph sets the free ones. See [[Parameters]] |
| **Pattern** | space | a way to name many types at once. See [[Patterns]] |
| **Port** | space | a named place on a node type where an edge attaches. See [[Ports]] |
| **Pose** | converter | where each part sits relative to the base with every joint at 0. See [[Layout]] |
| **Relation** | both | what a hyperedge is: something that holds between several nodes or edges, each with a role. See [[Hyperedges]] |
| **Role** | space | a named place in a hyperedge type, which one member fills in each hyperedge. See [[Reference/08 Graph\|§10 Graph]] |
| **Schema** | both | a definition of one sort of data: its fields, their types, and the rules they keep. See [[Reference/11 Schemas\|§14 Schemas]] |
| **Set** | tool | the schemas one reading of a file uses. See [[Reference/11 Schemas\|§14 Schemas]] |
| **Sidecar** | converter | a JSON file next to a converter's output, reporting what the target couldn't hold. See [[Sidecar]] |
| **Site** | space | a frame on a node type for sensors, tendons and thrust. See [[Sites]] |
| **Slider-crank** *(4.0)* | space | a hyperedge type whose drive pushes a pin along a rail, and a rod passes the push to a crank. See [[Slider cranks]] |
| **Settings** | space | simulator settings for the whole space: a default material, MuJoCo's integrator and joint limits. See [[Settings]] |
| **Space** | space | the catalogue of parts and the rules for joining them. See [[Concepts/Space/index\|Space]] |
| **Space hash** | space | the space's identity: a SHA-256 of its canonical form. See [[Space hash]] |
| **Stage** | converter | a tiny-mass link a converter puts between two joints in series. See [[Output names]] |
| **Tag** *(4.0)* | space | an author-defined classification on a type, inherited by its graph elements and selected with `#tag`. See [[Patterns]] |
| **Tendon** | space | a hyperedge type that moves joints through a length: a cord's (spatial), or a weighted sum of joint positions (fixed). See [[Tendons]] |
| **Root** | both | the part a robot is built out from. See [[Root]] |

## Relates To
- [[Concepts/index|Concepts]]: parent
- [[Reference/01 Terms and files|§1–2 Terms and files]]: the normative term list
