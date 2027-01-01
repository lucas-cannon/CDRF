# Format 4.0, kept to read

`walker.cdrf` is the walker in format 4.0, which the wiki's pages on that format show and its tests read. The walker in the new
form is `examples/walker.cdrf`.

The files in `cdrf4/` ran in `src/cdrf` until the core was rebuilt around schemas. They are not installed, not imported and not
tested. They stay only until the build Action that rebuilds their subject has read them; it then deletes them. To run them,
check out commit `e4b2991`, the last one where they worked:

```bash
git worktree add ../CDRF-format4 e4b2991
```

| File in `cdrf4/` | What it holds | Read by |
|---|---|---|
| `program.py`, `graph_queries.star` | what Starlark could ask of a graph: joints and drives (now read by w83z5), and named measurements | none left |
| `resolve.py` | bodies, joints, drives, anchors, batches | none left (jxm1e and w83z5 have read it) |
| `validate.py`, `model.py` | the checks and the typed fields of each part | none left (jxm1e and w83z5 have read them) |
| `convert/` | the MJCF converter and its shared code | none left (t7sjp has read it) |
| `cdrf.schema.json` | the structure of format 4.0; the wiki still colours its examples with it | hef0q |
| `space.py`, `derive.py`, `edit.py` | imports, groups, tags, derived spaces, the editing helpers | none yet: the owner's to decide |

`frames.py` needs no change, so it is still in `src/cdrf`. So is `inertia.py`, without the rules by which a stated inertia
followed a scale (4.0's `scaling`). The tests that wait are listed in
`tests/waiting.py`.
