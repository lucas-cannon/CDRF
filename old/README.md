# Format 4.0 code, kept to read

These files ran in `src/cdrf` until the core was rebuilt around schemas. They are not installed, not imported and not
tested. They stay only until the build Action that rebuilds their subject has read them; it then deletes them. To run them,
check out commit `e4b2991`, the last one where they worked:

```bash
git worktree add ../CDRF-format4 e4b2991
```

| File in `cdrf4/` | What it holds | Read by |
|---|---|---|
| `layout.py`, `program.py` (rooted queries) | the rest pose, roots, trees | 3magb, frames |
| `resolve.py` | bodies, joints, drives, anchors, batches | 3magb, jxm1e, w83z5 |
| `validate.py`, `model.py` | the checks and the typed fields of each part | 3magb, jxm1e, w83z5 |
| `convert/` | the MJCF converter and its shared code | t7sjp |
| `cdrf.schema.json` | the structure of format 4.0; the wiki still colours its examples with it | hef0q |
| `space.py`, `derive.py`, `edit.py` | imports, groups, tags, derived spaces, the editing helpers | none yet: the owner's to decide |

`frames.py` and `inertia.py` need no change, so they are still in `src/cdrf`. The tests that wait are listed in
`tests/waiting.py`.
