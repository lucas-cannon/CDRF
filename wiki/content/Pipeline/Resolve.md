---
title: Resolve
tags: [leaf]
---
## Summary
Resolving turns a robot from a description into values. Every knee's `${length}` becomes 0.05, every default is filled
in, every part gets a mass. It happens as a file is read, so a program only ever sees values, and none has to
understand expressions or the schemas' defaults.

```python
file = cdrf.read("examples/walker.cdrf")
walker = file.robots["walker"]
walker.element("nodes", "l0").field("frames.ports")["out"]["xyz"]    # [0.05, 0.0, 0.0]
walker.element("nodes", "l0").field("rigid_body.inertial")["mass"]   # kg, from density × capsule volume
walker.element("edges", "e0").field("joint_limits.limits")           # {"hinge": [-1.5, 1.5]}
```

## Details
### Reading against a set of schemas
A file names its schemas, and a program reads it against the ones it has: by default every one it has a definition of,
or those it asks for.

1. **Choose.** Named sets such as `rigid_body_sim` are replaced by their schemas. A schema that the file requires and
   the reader lacks is a refusal. An *optional* one is left unread, with a note.
2. **Check the space.** Every value on its types at the features' defaults, then the schemas' rules. What depends on a
   robot waits.
3. **Check each robot.** Every value again, as each node, edge and hyperedge has it, then the rules and the
   [[Constraints]]. Nothing waits any more.

A space that is wrong stops the reader before the robots. Otherwise every problem is listed.

```python
file = cdrf.read("examples/walker.cdrf", schemas=["rigid_body_sim"])
file.notes   # ["schema 'components' 1.0 is optional and is not read: …"]
```

What needs an unread schema is unavailable, and asking for it says which schema is missing. All other values are what
they would have been.

### How a value is found
`element.field("schema.field")` gives a value after all of this:

1. what the robot sets, for a field its type leaves free or settable (see [[Feature values]]); else what the type
   writes; else the schema's default;
2. its [[Expressions]] worked out with this part's own features and the robot's [[Parameters]];
3. changes by other schemas: `joints` turns a join's ends by the joints' zero offsets, so nobody has to add them;
4. for a **derived** field, the schema's own Python instead: the layout, a body's inertia, a joint's limits.

Values are worked out when they are asked for, and kept.

### Many robots
A search reads and checks its space once, then gives it one candidate after another:

```python
robot = file.robot({"space": {…}, "nodes": {…}, "edges": {…}}, "candidate")   # checked; raises ValidationError
```

`cdrf.needs_robot(file, ["graph.ends"])` says which fields can't be known from the space alone. Format 4.0 had
`cdrf.resolve` as a step of its own, and `cdrf.resolve_many` for a batch. Neither is in the new form.

## Rules
- An invalid file gives no model: nothing is half read.

## Reference
- [[Specification/11 Schemas#14.6 Which schemas a file is read with|§14.6 Which schemas a file is read with]] ·
  [[Specification/11 Schemas#14.7 Before there is a robot|§14.7 Before there is a robot]]
- [[Specification/11 Schemas#14.4 Python: derived values and changes|§14.4 Derived values and changes]]

## Relates To
- [[Pipeline/index|Pipeline]]: parent
- [[Concepts/Graph/index|Graph]]: when a robot is valid
- [[Layout]]: the next step
- [[What is remembered]]: what is not worked out again for the next robot
- [[Python API]]: the calls
