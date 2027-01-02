---
title: "§3 Values"
tags: [leaf]
---
<!-- wiki -->
## Summary
How values are written: expressions, what a name in one reads, features, type patterns, and which values a robot may set.
Plain-words versions: [[Core/Values|Values]], [[Core/Expressions|Expressions]].
<!-- /wiki -->
## 3. Values

### 3.1 Expressions
<!-- wiki -->
What this is → [[Core/Expressions|Expressions]]
<!-- /wiki -->

A field on one of the space's **types** holds a literal or an expression. A string containing `${…}` is an expression:

- exactly one `${…}` and nothing else yields the expression's value;
- `${…}` inside a longer string is replaced by the value's text, yielding a string (e.g. a mesh path). A number
  is written as ECMAScript writes it (`3`, not `3.0`); a bool as `true` or `false`.

1. Data on the space itself, on a robot and on an instance is literal, and so is every default.
2. An expression takes the place of one number, string or bool, never of a whole list, map or class.
3. A pattern, a pointer, a map's key and a field its schema marks `plain` (§14.2), such as a port's type, are never expressions.

Expressions, constraints (§9.2) and schemas' rules (§14.5) are Starlark, run by `starlark-pyo3` 2026.1.3: standard Starlark
with floating-point numbers and the `struct` extension, plus the library below.

Use `True`/`False`, `and`/`or`/`not`, and `a if condition else b`. Exponentiation is `pow(a, b)`; `**`, `&&`, `||`, `!` and
`?:` are not supported. Integers remain integers and `/` performs floating-point division. A numeric field refuses a
bool. A `real` value always reads as a floating-point number and an `integer` as an integer, whether written `3` or `3.0`, and `-0.0` reads as `0.0`. Division by zero, math domain errors, results that are not finite, and type errors are failures.

The library is `pi`, the standard Starlark built-ins (`len`, `all`, `any`, `min`, `max`, `sorted` and others), and `sin`, `cos`,
`tan`, `asin`, `acos`, `atan`, `atan2`, `sqrt`, `floor`, `ceil`, `exp`, `log`, `pow`, `clamp`, `sum`, `distinct` and `average`.
`clamp(x, lo, hi)` requires `lo <= hi`. `sum([])` is zero; `all([])` is true and `any([])` false. `min` and `max` require
nonempty inputs. `average` accepts `default=…` for an empty one.

Starlark reaches nothing outside the file: no imports from the host, files, network, clocks or randomness.

A reader **may** limit the time and work that a robot, or the loading of a space, takes, and how deep calls nest, how large a
Starlark file is and how many there are, to stop runaways:

1. A robot or a space that goes over a limit, or that the caller cancels, is **not finished**. That is neither valid nor
   invalid: a reader **must** report it apart from both, and **must not** report the robot as having no problems.
2. One robot that is not finished says nothing about the others in the file.
3. The limits are the reader's. They are not part of the format, nor of the space hash (§12), and not a security boundary.

### 3.2 Scope
<!-- wiki -->
What this is → [[Core/Expressions|Expressions]]
<!-- /wiki -->

What a name reads in an expression on a type, or in a constraint:

| Written | Reads | In |
|---|---|---|
| `name` | the type's own feature, else a parameter (§5) | both |
| `schema.field` | another field of the same element, or of the robot for a constraint without `on` | both |
| `schema.function(…)` | one of the schema's functions (§14.5), asked about the same element | both |
| `end.name` | a feature of the node at that end | edge types |
| `end.schema.field` | a field of the node at that end | edge types |
| `role.name`, `role.schema.field` | the same, of the member with that role | hyperedge types |

1. On an instance every name reads the instance's own values: `length` is this knee's length.
2. `schema` is one the space names (§4). A schema named only beside the space is out of reach.
3. A class or map reads as a dictionary: `spots.tip['x']`.
4. A feature **must not** have the name of a parameter, of a schema the space names, or `pi`; nor may a parameter have one of
   the last two. An end or role **must not** have any of these names, or that of a feature of its own type.
5. Every value an expression names is worked out, even one only an untaken branch uses. An unknown name is refused.
6. What an end or a role reads is known only in a robot. Such an expression is checked in each robot (§14.7).
7. A value that depends on itself is refused.

### 3.3 Features
<!-- wiki -->
What this is → [[Core/Values|Values]]
<!-- /wiki -->

A feature is declared in a type's `features`; a parameter, in the space's `parameters` in the same form. An instance sets
features in its own `features`.

| Field | Value | Default | Meaning |
|---|---|---|---|
| `type` **req** | `real`, `integer`, `bool`, `enum`, `string` | — | the feature's type |
| `default` **req** | in the domain | — | the value when the instance sets none |
| `min`, `max` | numbers; `real` and `integer` only | unbounded | inclusive bounds |
| `values` | `real`/`integer`: allowed numbers; `enum`: allowed strings | — | the domain as a list; required for `enum`, optional for numbers, forbidden otherwise |
| `unit`, `description` | text | — | documentation; only `unit` counts in the space hash |

1. Every value **must** lie in the domain.
2. Feature values are literals, never expressions.
3. `values` **must not** be given with `min` or `max`, and lists each value once. `1` and `1.0` are the same number; no
   rounding tolerance applies.
4. CDRF gives a feature no meaning of its own. It matters when an expression, a rule or a program reads it.

```json
"length": {"type": "real", "values": [0.02, 0.05, 0.08], "default": 0.05, "unit": "m"},
"count": {"type": "integer", "min": 1, "max": 8, "default": 4}
```

### 3.4 Patterns
<!-- wiki -->
What this is → [[Core/Values|Values]]
<!-- /wiki -->

A field that selects types or items holds a list of patterns, and selects whatever any of them matches:

| Form | Matches |
|---|---|
| `"Name"` | the type (or port, or other item) of that name |
| `"re:<regex>"` | every one whose whole name matches `<regex>` |

1. `<regex>` uses only syntax shared by Python `re` and ECMAScript: literals, `.`, classes `[…]`, `\d \w \s`,
   anchors, `* + ? {m,n}`, alternation and non-capturing groups.
2. A pattern that matches nothing is refused.
3. A field that selects items of several types, such as ports, **must** match at least one on each of them.

### 3.5 Fixed, free and settable

A field on a type is one of three:

| Sort | On the type | On an instance |
|---|---|---|
| **fixed** | a value or an expression | nothing: the instance has the type's value |
| **free** | `{"$free": {…}}` | the value, or nothing for the default |
| **settable** | a value, an expression, or nothing | the value, or nothing for the type's; only a field its schema declares settable (§14.2) |

```json
"node_types": {"Knee": {"mass": {"total": {"$free": {"min": 0.01, "max": 0.2, "default": 0.05}}}}},
"nodes": {"l0": {"type": "Knee", "mass": {"total": 0.04}}}
```

1. `$free` holds `default` **req**, `min`, `max`, `values`, `unit` and `description`, with the rules of §3.3. The field's own bounds
   hold as well.
2. Only a single number, bool, string or enum can be left free, not an entry inside a list, map or class. To vary one of those,
   write it as an expression of a feature.
3. A feature and a free field differ in who gives them meaning: a schema defines the field; the author defines the feature.
<!-- wiki -->

## Relates To
- [[Specification/index|Specification]]: parent
- [[Core/Values|Values]] · [[Core/Expressions|Expressions]]: in plain words
<!-- /wiki -->
