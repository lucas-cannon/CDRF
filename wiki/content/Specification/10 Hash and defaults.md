---
title: "§12–13 Hash and defaults"
tags: [leaf]
---
<!-- wiki -->
## Summary
How a space's identity is computed, and format 4.0's defaults in one table.
Plain-words version: [[Space hash]].
<!-- /wiki -->
## 12. Space hash
<!-- wiki -->
What this is → [[Space hash]]
<!-- /wiki -->

`sha256:` and the lower-case hex SHA-256 of the space's **canonical form**, serialised by RFC 8785 (JSON
Canonicalization Scheme). There is one hash, of the space. The canonical form is the `space` object with:

- every named set replaced by the schemas it holds (§14.8);
- every schema's entry reduced to its name and major version;
- every field that equals its schema's default left out, at any depth;
- every `description` in the core's own data left out: of the space, a type, a feature, a parameter, a free field or a constraint;
- every empty `files`, `parameters`, `constraints`, `features` and section left out.

1. Two spaces with the same canonical form are the same space, so writing a default out changes nothing.
2. A schema's default therefore **must not** change within a major version.
3. A schema's own rules are not in the hash. A standard schema is fixed by its name and version; a schema the space
   brings is in `files`, so its content counts.
4. A file enters through its hash in `files`.
5. Numbers are compared as RFC 8785 writes them: `1` and `1.0` are the same. The order of a map's entries does not count; that
   of a list's does. So neither may change what a file means: §3.1 and §16 fix how numbers and maps read.
6. Nothing in a robot, in `meta`, or in the schemas named beside the space is in it.
7. Defaults can only be left out by who knows them. A reader with no definition of a schema the space names, which it may
   lack when the schema is optional, can't work the space hash out. It **may** give a **partial hash** instead: that of the
   canonical form without the unknown schemas' data, with their names left out of `schemas` and given, each with its major version,
   under `left_out`.
8. A partial hash is written `partial:sha256:…` and is given with the list of schemas it leaves out. It **must not** be given or
   accepted as a space hash. A reader that has only a partial hash **must** report the hash a robot names (§2.1) as not checked.
9. A schema that a reader knows but leaves out of the set it reads with (§14.6) still counts, and the hash is whole.

---

## 13. Defaults

> **Format 4.0.** This table is of the format before it was split into schemas. A schema's own defaults are
> now in its definition (§14.2).

| Field | Default |
|---|---|
| `mate`, any frame (port, site, shape, anchor) | identity |
| `joints` | `[]` (rigid) |
| `collide` | `false` |
| node type `root` | `false` (removed, not written out) |
| type `tags` | `[]` (removed, not written out); nonempty lists are sorted in canonical form |
| `zero_offset` on a drive or passive hinge | `0` (removed, not written out); a driven joint inherits when absent, so an explicit joint `0` remains significant |
| `scaling` | `none` |
| mesh `convex` | `hull` |
| drive `gear` | `1` |
| drive `time_constant` | `0` |
| drive `transmission` | `joint` |
| `dynamics` fields | `0` |
| sensor `noise` | `0` |
| coupling `offset` | `0` |
| hyperedge joint `index` | `0` |
| collision shape `group` | `default` |
| drive named by `parent` / `child` / `self` | `main` |
<!-- wiki -->

## Relates To
- [[Specification/index|Specification]]: parent
- [[Space hash]]: in plain words
- [[Decisions/index|Decisions]]: why `root: false` is dropped
<!-- /wiki -->
