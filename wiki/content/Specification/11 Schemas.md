---
title: "§14 Schemas"
tags: [leaf]
---
<!-- wiki -->
## Summary
How a schema is defined, what it may do, and which schemas a file is read with. Everything a file says of a part or a join
comes from one.
<!-- /wiki -->
## 14. Schemas

A **schema** defines one sort of data: which fields it puts on which elements, their types, and the rules they keep. The
format has a small core (values, expressions, features, parameters, files, the hash, and this mechanism) and schemas
for everything else. The core gives no schema special treatment, `graph` included.

A schema has up to three pieces:

| Piece | Holds | May say a file is wrong |
|---|---|---|
| a JSON file **req** | fields, their types and defaults, and everything a tool needs to know without running code | yes, by its types and bounds |
| a Starlark file | rules, and functions that expressions call | yes |
| installed Python | derived values, and changes to other schemas' values | no: it only computes |

Schemas that come with `cdrf`: `graph` (§10), `components` (§17), `frames` (§18), `shapes` (§19), `visual` (§20), `collision` (§21),
`mass` (§22), `materials` (§23), `contact` (§24), `rigid_body` (§25), `joints` (§26), `joint_limits` (§27), `joint_dynamics` (§28),
`springs` (§29), `drives` (§30), `sensors` (§31), `limit_sweep` (§32), `symmetries` (§33), `rigid_merging` (§34) and `solver` (§35). A file can
name several at once by a named set (§14.8).

### 14.1 The definition

<!-- snippet: examples/wiring/wiring.json -->
```json
{
  "schema": "wiring",
  "version": "1.0",
  "description": "Cables through the joins of a robot.",
  "builds_on": {"graph": "1.0"},
  "starlark": "wiring.star",
  "on": {
    "graph.node_types": {"sockets": {"type": "integer", "min": 0, "default": 2}},
    "graph.edge_types": {"cables": {"type": "integer", "min": 0, "default": 1}}
  },
  "rules": [{"on": "graph.nodes", "check": "enough_sockets"}],
  "functions": ["cables"]
}
```
<!-- /snippet -->

| Field | Value | Default | Meaning |
|---|---|---|---|
| `schema` **req** | identifier (§2.3) | — | its name, and the key its data sits under |
| `version` **req** | `"major.minor"` | — | below |
| `description` | text | — | documentation |
| `builds_on` | schema → lowest version | `{}` | the schemas it uses |
| `kinds` | kind → `{types, instances, description}` | `{}` | the kinds of element it declares: the section of types and, optionally, that of instances |
| `value_types` | name → value type (§14.3) | `{}` | types of its own, for its fields and for schemas that build on it |
| `on` | target → field name → field (§14.2) | `{}` | the fields it puts on elements |
| `starlark` | file name | none | its Starlark file, beside this one |
| `rules` | list of `{on, check, always}` | `[]` | a target, the function that checks it, and whether it runs on elements without the schema's data (§14.5) |
| `functions` | list of names | `[]` | the functions expressions may call (§14.5) |
| `changes` | value type → Python function | `{}` | the values of other schemas it changes (§14.4) |

1. A **target** is a section (`graph.node_types`), `robot` or `space`.
2. Another schema's section or value type is written `schema.name`, and that schema **must** be in `builds_on`.
3. A schema **must not** have a name the core uses. A section **must not** have a schema's name, and no two schemas in a
   file may declare the same section or kind.
4. **Versions.** A new minor version only adds. Anything that would change the meaning of a file that was valid, a
   default included, is a new major version.

### 14.2 Fields

A field is a type (§14.3) written as a string, or an object:

| Field | Value | Default | Meaning |
|---|---|---|---|
| `type` **req** | a type (§14.3) | — | what it holds |
| `default` | a value of the type | — | the value when it is left out |
| `optional` | bool | `false` | may be left out, and then has no value |
| `min`, `max` | numbers | unbounded | bounds of every number in it |
| `unique` | bool | `false` | no entry twice in any list in it |
| `plain` | bool | `false` | no number, string or bool in it may be an expression |
| `unit`, `description` | text | — | documentation |
| `settable` | bool | `false` | on a type: an instance may set it (§3.5) |
| `names` | a word | — | the field is a map whose keys name items of this sort, such as `port`, that pointers can point at; one field a sort on each kind. The names are known before the values, which may wait for a robot (§14.7) |
| `reads` | bool | `false` | on an instance: a map from an item of the type to a class with a pointer in it; expressions on the type read other elements by its keys (§3.2) |
| `derive` | Python function | — | worked out, never written in a file (§14.4) |

1. A field without `default` or `optional` is required wherever the schema's data is written.
2. An element has a schema's data when the schema's name is in it, `{}` being enough to take every default. Without it the
   element has none, and its defaults don't apply. The schema that declares a kind always applies to its elements.
3. A field has one type. A choice between forms, or a short form beside a long one, is not possible.

### 14.3 Types

| Written | Holds |
|---|---|
| `real`, `integer`, `bool`, `string` | one value |
| `enum<a\|b>` | one of these strings |
| `file` | the path of a file in the space's files table (§4.2) |
| `list<T>`, `T[3]` | a list of any length, or of exactly 3 |
| `map<T>` | name → `T`; names as in §2.3 |
| `map<K,T>` | the same, with keys of type `K`, such as `item<end>` |
| `ref<nodes>` | a pointer: the id of one element of a section |
| `select<node_types>` | patterns (§3.4) over the types of a section |
| `item<port>`, `item<port@node>` | the name of one item, of this element or of the one that the entry `node` beside it points at |
| `select<port@node>` | patterns over the items of all the types that the entry `node` beside it selects |
| `Port`, `graph.Port` | a value type |

A **value type** is an entry in `value_types`:

- `{"class": {"x": "real", "y": {"type": "real", "default": 0}}}`: an object with these entries, each declared as a field
  is, with `type`, `default`, `optional`, `min`, `max`, `unique`, `plain`, `unit` and `description`;
- `{"is": "real", "min": 0}`: another type under a name of its own, optionally with bounds.

Either form **may** also have `check`: a function in the schema's Starlark file that gets a value of the type and returns a
list of messages, empty when all is well.

1. A value type **must not** hold itself by a required entry or a default, since its values would never end.
2. Give a value type a name when other schemas should be able to use it or change it.
3. A pointer **must** be an entry with a key that says what it points at, such as `{"node": "l0"}`, not a bare id.
   Entries can then be added beside it later.
4. A `check` runs on every value of the type, wherever a schema uses it, as the value is read, and again after a change (§14.4).
   It gets the value alone, in the form of §16: a class as a dictionary, with `None` for an optional entry left out. A check that needs more is a rule (§14.5).

### 14.4 Python: derived values and changes

A schema's Python is installed as a package. Its entry point in the group `cdrf.schemas`, under the schema's name, is a
module with the functions the definition names. That of a schema that comes with `cdrf` comes with it. A file never says which
code to run.

| Named by | Called as | Gives |
|---|---|---|
| `derive` | `f(x)` | the field's value, or `None` for none |
| `changes` | `f(value, x, at)` | the value to use instead, or `None` to leave it; `at` is its place in the file |

`x` has the members of §16, with `x.type`, `x.robot` and `x.space` as attributes, and the same limit: a schema reads
only what it builds on. It also has `x.file(path)`: the contents of a file in the space's files table. A value that needs them is
unavailable when the JSON was read without its folder.

1. **Changes are named by value type.** `"changes": {"frames.Pose": "scale"}` runs `scale` on every value of that type,
   wherever a schema uses it, before anybody reads it. Expressions, rules and programs all see the changed value.
2. A schema changes only types of schemas it builds on, never its own.
3. Two schemas that change the same value on the same element is an error. No order between them is implied. They may change
   different parts of a value when the parts are value types of their own.
4. The result **must** be a value of the type, where `None` for an optional entry leaves it out. It is not changed again. Nor is
   a derived value, or anything in it: it is worked out from values already changed.
5. A schema that changes values is always required (§14.6): without it, the others' values would be wrong.
6. Python computes. To refuse a file, use a rule. A failure in it is a fault in the schema, not in the file. What it is given
   is a copy.
7. It **must** give the same result for the same input: what it reads through `x`, and the `value` and `at` of a change. A
   clock, a random number, or a file read in any other way than `x.file` is no input. A reader **may** use a result again wherever
   the input is the same.

### 14.5 Starlark: rules and functions

The Starlark file for the definition above:

<!-- snippet: examples/wiring/wiring.star -->
```python
def enough_sockets(x):
    """Every cable of the joins at a part has a socket there."""
    used = 0
    for edge in x.robot().elements("edges"):
        if x.id in [end["node"] for end in edge.field("graph.ends").values()]:
            used += edge.field("wiring.cables", default=0)
    sockets = x.field("wiring.sockets")
    return [] if used <= sockets else ["%d cables, but %d sockets" % (used, sockets)]

def cables(x):
    """The cables in the whole robot."""
    return sum([edge.field("wiring.cables", default=0) for edge in x.robot().elements("edges")])
```
<!-- /snippet -->

1. **A rule** gets one element (§16) and returns a list of messages: empty when all is well. It runs on every element of
   its target that has the schema's data, itself or through its type, or on all of them with `"always": true`. A rule on `robot` or
   `space` always runs.
2. Rules run once every value has been checked against its type, so they can rely on that.
3. A rule on a type runs on it in the space, and in each robot on the type as each instance has it.
4. **A function** in `functions` is called in expressions as `wiring.cables()`. The core passes the element the expression is
   about as the first argument, and the caller's after it.
5. `load("graph", "neighbors")` loads a function of a schema it builds on, and `load("cdrf", …)` the library of §3.1.

### 14.6 Which schemas a file is read with

A space names its schemas in `space.schemas`. The file names those only its robots use in its own `schemas`:

```json
{"cdrf": "5.0",
 "schemas": {"components": {"version": "1.0", "optional": true}},
 "space": {"schemas": {"graph": {"version": "1.0"}, "wiring": {"version": "1.0", "file": "schemas/wiring.json"}}, …}}
```

| Field | Value | Default | Meaning |
|---|---|---|---|
| `version` **req** | `"major.minor"` | — | the version the data is written for |
| `optional` | bool | `false` | a reader without this schema may read the rest |
| `file` | path in the files table (§4.2) | none | the definition, when the space brings its own; its Starlark file is listed too |

1. Data under a name that is not listed is refused, and so is a list that lacks what a listed schema builds on.
2. A definition reads a file written for the same major version and the same or a lower minor version. One file **must not** need
   two major versions of a schema.
3. A schema in the space **must not** build on one named only beside it. A schema beside the space **must not** put data on
   types or the space, nor declare kinds: that data would change the space without changing its hash.
4. A space **must not** define again a schema that comes with `cdrf`.
5. A schema that declares kinds or changes values **must not** be optional.
6. **The set.** A program reads a file against a set of schemas, by default all it has a definition of. Every required schema
   **must** be in the set, or the file is refused.
7. **What is missing is tracked per value.** An optional schema outside the set, and any that builds on it, is left unread. A
   value that depends on it is unavailable, and asking for one is an error that names the schema. All other values are
   what they would be with it. A rule or constraint that depends on it is not checked, and the reader **must** say so.
8. A schema's definition in the space's files decides what a space means, so it counts in the hash (§12).

### 14.7 Before there is a robot

A space is checked before any robot exists: every value on its types at the features' defaults, and the rules on them.
What depends on a robot (an end's or role's features, `x.robot()`) can't be known then. It waits, and is checked in each robot.
In a robot nothing waits any more: a value, rule or constraint that still needs one, because it reads the space's own types
(`x.space()`), is refused.

A program that builds robots and needs some fields beforehand **may** ask which of them wait. A strict one refuses to
start unless there are none; a lenient one builds, and drops a robot that then fails.
<!-- wiki -->

In Python this is `cdrf.needs_robot(model, ["graph.ends"])`.
<!-- /wiki -->

### 14.8 Named sets

A **named set** is a name for several schemas that come with `cdrf`, each at a version. A file writes it among its schemas and need not
name them one by one:

```json
"schemas": {"rigid_body_sim": {"version": "1.0"}, "symmetries": {"version": "1.0", "optional": true}}
```

| Set | Version | Holds |
|---|---|---|
| `kinematics` | 1.0 | `graph`, `frames`, `joints`, `joint_limits` |
| `rigid_body_sim` | 1.0 | those, and `shapes`, `visual`, `collision`, `mass`, `materials`, `contact`, `rigid_body`, `joint_dynamics`, `springs`, `drives`, `sensors`, `rigid_merging`, `solver` |

1. A named set means exactly what naming each of its schemas means. The space hash (§12) is the same either way.
2. Its entry has a `version` and nothing else. All its schemas are required. To make one optional, or to ask for a later minor version, name
   that schema too: its own entry counts.
3. Where two named sets hold the same schema, the later minor version counts. Two major versions are refused.
4. What a version of a named set holds never changes, since that would change the hash of files that name it. A set that gains a schema gets a
   new version, and the old one stays.
5. A named set holds all that its schemas build on. A schema **must not** have the name of a named set.
6. The set of §14.6 may be given by such a name too, and is then that named set in its latest version.
<!-- wiki -->

In Python, `cdrf.named_sets()` gives what each holds, and `cdrf.read(path, schemas=["kinematics"])` reads a file against one.

## Relates To
- [[Specification/index|Specification]]: parent
- [[Specification/13 What Starlark reads|§16 What Starlark reads]]: the element a rule or function gets
- [[Specification/08 Graph|§10 Graph]] · [[Specification/15 Frames|§18 Frames]] · [[Specification/14 Components|§17 Components]] · [[Specification/23 Joints|§26 Joints]] · [[Specification/30 Symmetries|§33 Symmetries]] · [[Specification/31 Rigid merging|§34 Rigid merging]] · [[Specification/32 Solver|§35 Solver]]: some of the schemas there are
- [[Schemas/index|Schema map]]: a picture of how those that come with `cdrf` fit together
- [[Expressions are Starlark, not Python]]: why Starlark
<!-- /wiki -->
