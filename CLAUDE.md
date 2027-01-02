## Wiki

`wiki/` helps a person understand what this repo does: short, visual, skimmable, laid out like the repo. The full detail is in the
code and the schema files, the source of truth. Before a task, read its pages: `wiki/content/Code map.md` says which explain a file.

### Where things go

One page per thing, in `wiki/content/`; other pages link to it.

| Section | Holds |
|---|---|
| `Core/` | how a file is read, checked and identified |
| `Schemas/` | a map; and a generated page per standard schema, with an optional top written by hand, read under the map (link to it as to any page) |
| `Converters/` | a page per converter; the known gaps are a table in `index.md` |
| `Guides/` | how to do a task |
| `Decisions/` | a choice in the format: "**The choice.**", `## Why`, `## What it costs` |
| `Not yet ported from format 4.0.md` | the one page about format 4.0; others only link to it |
| `Specification/` | the exact rules, and the only pages with `§` numbers; `SPEC.md` is made from them |

### A page

```markdown
---
title: Values
summary: "One line, for the glossary and the lists of pages."
source:
  - src/cdrf/core.py
order: 2
---
Two plain sentences on what it is.

<a small picture: Mermaid, or a drawing made by a script>

## A short section
<a snippet or a small table, and a line or two>

**Code:** `src/cdrf/core.py`

**Exact rules:** [[Specification/02 Values|Specification: Values]]
```

- Show, then say. Aim for under 300 words of prose, and under 120 without a break (`python3 wiki/check_length.py`).
- Cut snippets of files from `examples/` with a `<!-- snippet: … -->` marker. A wrong example is typed in, and said to be refused.
- Put a diagram's words in its boxes, at most four across.
- Link by whole path: `[[Schemas/joints|joints]]`, `[[Core/index|Core]]` for a folder; in a table write `\|`.
- `wiki/README.md` has the syntax of snippets, drawings and child lists, and what each script writes.

### Generated text

`SPEC.md`, `Glossary.md`, `Code map.md`, and all between a `<!-- name … -->` and its `<!-- /name -->` are generated: change their source.
After changing a schema, docstring, example, front matter or Specification page, run this from the repo's root and commit what it
writes. `python3` is that of a virtual environment with `pip install -e . --group dev` (pip 25.1 or later):

```bash
PYTHONPATH=src python3 wiki/build.py
```

### When you add something

- **A standard schema**, `src/cdrf/standard/<name>.json` with its `.star` and `.py` if any. Describe every field and value type, and
  give every function it names a docstring. `build.py` makes its page; a top by hand comes after that, and then `build.py` again.
  By hand:
  1. Its name in `test_the_standard_schemas_are_sound` (`tests/test_schemas.py`), and tests of its rules in the test file of its topic.
  2. `examples/schemas/<name>.json`, a merge patch on `examples/walker.cdrf`, if the walker doesn't use it.
  3. Its Specification chapter, shaped like `26 Springs.md`: the next file number, and the next `§`, which is another number. Name it
     in `Specification/index.md` and in the list of schemas in `11 Schemas.md`.
  4. The converter, which refuses a file that requires a schema it doesn't know. Written: `READS` in `src/cdrf/convert/mjcf.py`,
     `Converters/MJCF.md` and §11.6. Of no use to a simulator: `SILENT` in `_common.py` and `Converters/index.md`. Neither: a known gap.
  5. `git grep -i <name>` for text it makes untrue, such as its row in `Not yet ported…` and the list in `README.md`.
  6. Ask before putting it in a named set (`src/cdrf/standard/sets/`): the set needs a new version.
- **A field or rule, of a schema or the core**: update its Specification chapter and the pages that explain it.
- **A file in `src/cdrf/`**: a docstring, tests, and its path in the `source` of the page that explains it (`wiki/unclaimed.json`
  stays `[]`). What is public goes in `__all__` in `src/cdrf/__init__.py`, and so into `Guides/Python API.md`.
- **A term with no page**: `wiki/glossary.json`.

### Check

`PYTHONPATH=src python3 -m pytest -q` finds stale text and files without a page. Then build the site (`./setup.sh` once first) from a
shell without `ulimit -v`. Stop a `quartz build --serve` of this folder first and restart it after: a build empties `public/`.

```bash
cd wiki && systemd-run --user --scope -p MemoryMax=4G npx quartz build && python3 check_links.py
```

### Permission and commits

- Ask before adding a topic page or a decision, or a big change to a page, and show the draft. A schema you were asked for brings
  its page and chapter with it. Small edits (a line, a link, a fix) go ahead; list them in your final message.
- Commit wiki changes yourself, in small commits apart from code. First the code, then the pages written by hand, each with what
  `build.py` writes for it.
- Push, or delete a page, only when asked.
