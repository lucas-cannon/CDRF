---
title: Command line
tags: [leaf]
---
## Summary
The `cdrf` command checks, fingerprints, summarises and converts CDRF files without writing any Python. It comes with
the package: see [[Python API]] to install it.

```
cdrf check examples/walker.cdrf
cdrf inspect examples/walker.cdrf
cdrf convert examples/walker.cdrf --to mjcf -o out/walker.xml
```

## Details
| Command | Does |
|---|---|
| `cdrf check F` | full validation: prints one problem per line with its JSON Pointer, and a note for anything that could not be checked |
| `cdrf hash F` | prints the [[Space hash]], and whether the hash each robot names matches. Without a definition of a schema the space names, it prints a partial hash, marked `partial:`, with the schemas it leaves out, and each robot as "not checked" |
| `cdrf files F` | writes the present hash of every file the space uses into its table |
| `cdrf convert F --to mjcf [-o OUT] [--robot NAME] [--strict]` | writes one robot for a simulator, with its meshes and its [[Sidecar]]. `--robot` picks one when the file has several; `--strict` refuses what would be emulated or dropped |
| `cdrf inspect F` | a plain-text summary: the space's hash, schemas, parameters, every type with its features and fields, then each robot |

A problem line looks like
`/robots/walker/edges/e2/graph/ends/knee/port: there is no port 'tip' on 'l1' (there is in, out)`: the pointer says
exactly where in the file.

**Exit codes:** 0 for success; 1 for any problem or unreadable file, or when `hash` finds a mismatch; 2 for
bad usage; 3 when a robot or the space was not finished, because it hit a limit, even if there are problems too. `check`
still prints those, then a line such as `/robots/walker: not finished: out of time in rigid_body.inertial`. The commands use
the default limits: see [[Python API]].

`cdrf convert` writes MJCF only for now, and `cdrf import` is not on this branch: see
[[Pipeline/Converters/index|Converters]], Known gaps.

## Rules
- A space that isn't in the file is found by the `path` its robots give.
- `cdrf files` changes the space's hash when a file changed: every robot must then name the new one.

## Relates To
- [[Guides/index|Guides]]: parent
- [[Python API]]: the same steps as calls
- [[Pipeline/Converters/index|Converters]]: what `convert` runs
