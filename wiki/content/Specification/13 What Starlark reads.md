---
title: "§16 What Starlark reads"
tags: [leaf]
---
<!-- wiki -->
## Summary
What a schema's Starlark code can see of a robot: one small object, the same for a part, a type, the robot and the
space. Every rule and function of every schema is written against it.
<!-- /wiki -->
## 16. What Starlark reads

A schema's rules and functions (§14.5) are Starlark functions. Each gets one argument from the core, called `x` here:
the element, robot or space it is about. `x` has the same members whatever it stands for.

| Member | Gives |
|---|---|
| `x.id` | the element's id; the type's name; the robot's name; the space's name |
| `x.section` | the section it is in, such as `"nodes"` or `"node_types"`; `"robot"` or `"space"` for those two |
| `x.type()` | the type of an instance, **as this instance has it**: its fields are worked out with the instance's own features and values. `None` for anything but an instance |
| `x.robot()` | the robot `x` is in; a robot gives itself |
| `x.space()` | the space |
| `x.feature(name)` | the value of a feature (§3.3) |
| `x.parameter(name)` | the value of a parameter (§5) in this robot, or its default outside one |
| `x.field("schema.field")` | the value of a schema's field (below) |
| `x.elements(section)` | a robot's instances or a space's types in one section, as a list of `x`: instances in file order, types by name. `x.elements(section, types=[…])` keeps those whose type matches a pattern (§3.4) |
| `x.element(section, id)` | one of them. On any element: the one that a pointer in its data means (rule 2) |

1. **Values read as written, worked out.** A number, string or bool is itself; an expression is its result; a list is a
   list; a class or a map is a dictionary, a map's entries in order of name, with `None` for an optional entry of a class that was left out.
2. **A pointer reads as the id it holds.** `x.robot().element("nodes", end["node"])` follows it, and so does
   `x.element("nodes", end["node"])`. In a robot, either gives a type of a kind without instances, such as a material, with that robot's
   parameters. Through `x.space()` it has their defaults.
3. `x.field` on an instance reads the instance's own field, else the field of its type, as `x.type().field` would. Where
   a schema gives both a field of that name, `x.type()` reaches the type's.
4. **A missing value fails**, unless a fallback is given: `x.field("mass.com", default=[0, 0, 0])`. A value is missing when
   the element has no data for that schema, or leaves out an optional field. `x.feature` takes `default` in the same way.
5. **What needs a robot waits for one.** Outside a robot, `x.robot()`, and any value that depends on it, is not known
   yet. A rule or expression that asks for it is not checked on the type; it is checked in each robot. One that still can't be
   worked out there is refused (§14.7).
6. **A schema reads what it builds on.** In a schema's Starlark file, the first argument of `field`, `elements` and `element`
   **must** be written out as a string, and **must** name a field or section of that schema or of one in its `builds_on`. So
   that this can be checked, `getattr` is refused, and those three are always called where they are named. The same holds for
   `load("schema", "function")`, which loads another schema's function; `load("cdrf", …)` is always allowed.
7. Everything is read-only, and values are worked out when they are asked for. A value that depends on itself is refused.

```python
def port_once(x):
    """No port takes two edges."""
    problems, used = [], {}
    for edge in x.elements("edges"):
        for end in edge.field("graph.ends").values():
            port = end["node"] + "." + end["port"]
            if port in used:
                problems.append("port " + port + " is used by two edges: " + used[port] + " and " + edge.id)
            used[port] = edge.id
    return problems
```

**Stability.** This page is what every schema's code relies on. A later version **may** add a member or an optional
argument. It **must not** remove one or change what one gives without a new major version of the format.
<!-- wiki -->

## Relates To
- [[Specification/index|Specification]]: parent
- [[Specification/11 Schemas|§14 Schemas]]: where rules and functions are declared
- [[Expressions are Starlark, not Python]]: why the language is Starlark
<!-- /wiki -->
