---
title: Space hash
tags: [leaf]
---
## Summary
A space's hash is its identity: a SHA-256 of its contents in a canonical form, so the same space always gives
the same hash. A robot names its space by name *and* hash, so it can't be read against a space that has since
changed underneath it.

```python
cdrf.read("examples/walker.cdrf").space_hash   # "sha256:8227d5e8f476…"
```

## Details
There is one hash, of the whole space: `sha256:` and the hex SHA-256 of its **canonical form**, serialised by RFC 8785
(JSON Canonicalization). The canonical form is the `space` with:
- every named set of schemas replaced by the schemas it holds, and each schema reduced to its name and major version;
- every field that equals its schema's default left out, so writing one explicitly doesn't change the hash;
- the core's own `description`s, and every empty section, left out.

**What is not in it:** robots, `meta`, the schemas that only robots use, and the rules of the standard schemas.
**Files** enter through their own hashes, and so do the definitions of schemas that the space brings.

**A partial hash.** Defaults can only be left out by who knows them. A reader that lacks the definition of an
*optional* schema can't work the space hash out. It gives the hash of the part it knows, marked `partial:sha256:…`,
with the schemas it leaves out, and says that the hash a robot names was not checked. It is never taken for the space
hash. In Python it is `file.partial_hash`.

`cdrf hash F` prints the hash, and whether each robot in the file names it.

## Rules
- Two spaces with the same canonical form are the same space.
- A robot whose `space.hash` doesn't match is invalid.
- A schema's default never changes within a major version, since that would change what hashed files mean.

## Reference
- [[Specification/10 Hash and defaults#12. Space hash|§12 Space hash]]

## Relates To
- [[Pipeline/index|Pipeline]]: parent
- [[Concepts/Space/index|Space]]: what is hashed
- [[Assets]]: files, pinned by their hashes
- [[Command line]]: `cdrf hash`
