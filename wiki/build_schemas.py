"""Write a page for each schema that comes with `cdrf`, and the page of the named sets.

    python3 wiki/build_schemas.py [--check]

`Schemas/<name>.md` has the region `schema`, so a new schema gets its page by running this. What it says of the schema comes from
`describe` in `src/cdrf/schema_map.py`, which also fills the cards of the map on a page of its own; only the example is added
here. Anything written by hand above the region stays; with such a top, the region no longer repeats the schema's description,
nor its example when the top shows one.

The example is `examples/schemas/<name>.json` when there is one, and else the first use of the schema in
`examples/walker.cdrf`. Needs the Python packages `cdrf` needs.
"""
from __future__ import annotations

import json
import sys

import pages
from build_snippets import fenced, load
from pages import CONTENT, ROOT, WikiError, link, plain, slug, table

sys.path.insert(0, str(ROOT / "src"))

from cdrf import named_sets, standard_schemas  # noqa: E402
from cdrf.schema_map import describe, levels  # noqa: E402
from cdrf.schemas import STANDARD, Schema, version  # noqa: E402

FOLDER = CONTENT / "Schemas"
SETS = FOLDER / "Sets.md"
EXAMPLES = ROOT / "examples" / "schemas"
WALKER = ROOT / "examples" / "walker.cdrf"
SCHEMAS = standard_schemas()


def page(name: str):
    return FOLDER / f"{name}.md"


# --- the page ---------------------------------------------------------------------------------------------------------
def linked(s: Schema):
    """The links of a schema's page. They are HTML, as the text round them is; Quartz resolves them like any other."""
    def to(name: str, said: str, part: str) -> str:
        at = "" if part and name == s.name else (page(name) if name else SETS).relative_to(CONTENT).with_suffix("").as_posix()
        return f'<a href="{at}{"#" + slug(part) if part else ""}">{said}</a>'
    return to


def example(s: Schema) -> list[str]:
    """The schema's own example, or where the walker first says something with it."""
    own = EXAMPLES / f"{s.name}.json"
    if own.is_file():
        value, way = load(own), []
        while isinstance(value, dict) and len(value) == 1 and len(way) < 3:  # to the part of a type or an element it is about
            (key, value), = value.items()
            way.append(key)
        return [f"From `{pages.said(own)}`, which adds this to the walker" + (f" at `{'.'.join(way[:-1])}`" if len(way) > 1 else "") + ":",
                "", fenced(value, way[-1] if way else ""), ""]
    found = None

    def visit(value, way: tuple):
        nonlocal found
        if found or not isinstance(value, dict):
            return
        if value.get(s.name) and way[-1:] != (s.name,) and way[-1:] != ("schemas",):
            found = way, value[s.name]
            return
        for k, v in value.items():
            visit(v, (*way, k))
    data = load(WALKER)
    visit({k: v for k, v in data.items() if k in ("space", "robots")}, ())
    if not found:
        return []
    return [f"From `{pages.said(WALKER)}`, at `{'.'.join(found[0])}`:", "", fenced(found[1], s.name), ""]


def body(s: Schema, top: str) -> str:
    """What the region `schema` holds."""
    said, joined, *rest = describe(s, SCHEMAS, linked(s))
    files = EXAMPLES / f"{s.name}.json"
    shown_above = "<!-- snippet:" in top and (pages.said(files) in top or not files.is_file())
    out = [] if top.strip() else [*said.html, ""]
    out += [*joined.html, ""]
    if not shown_above and (shown := example(s)):
        out += ["## Example", *shown]
    for title, level, html in rest:
        out += [f"{'#' * (level + 1)} {title}", *html, ""]
    return "\n".join(out)


# What a schema's page explains besides the schema's own files: modules of the package made for it.
ALSO = {"frames": ["src/cdrf/frames.py"], "rigid_body": ["src/cdrf/inertia.py"]}


def _source(name: str) -> list[str]:
    return [pages.said(p) for p in (STANDARD / f"{name}{x}" for x in (".json", ".star", ".py")) if p.is_file()] + ALSO.get(name, [])


def make(site: pages.Site) -> None:
    for name, s in SCHEMAS.items():
        at = page(name)
        top = pages.by_hand(site.read(at), ["schema"]) if site.has(at) else ""
        front = {"title": name, "summary": s.raw["description"], "source": _source(name), "order": 1 + levels(SCHEMAS)[name]}
        pages.write_page(site, at, front, "schema", "build_schemas.py", body(s, top))
    for p in site.pages():
        if p.parent == FOLDER and p.stem not in SCHEMAS and pages.regions(site.read(p), "schema"):
            raise WikiError(f"{pages.said(p)} is about a schema that is no longer there: move what is written by hand, and delete it")

    sets = named_sets()
    about_sets = {n: json.loads((STANDARD / "sets" / f"{n}.json").read_text(encoding="utf-8"))["description"] for n in sets}
    columns = [(n, v) for n, versions in sets.items() for v in sorted(versions, key=version)]
    order = sorted(SCHEMAS, key=lambda n: (levels(SCHEMAS)[n], n))
    out = [*table(["Set", "What it is"], [[f"`{n}`", plain(d)] for n, d in about_sets.items()]), "", "## What each version holds",
           *table(["Schema", *(f"{n} {v}" for n, v in columns)], [[link(page(s), s), *(sets[n][v].get(s, "—") for n, v in columns)] for s in order])]
    front = {"title": "Sets", "summary": "A named set stands for a list of schemas, each in one version, so that a file can name them all at once.",
             "source": [pages.said(STANDARD / "sets" / f"{n}.json") for n in sets], "order": 0}
    pages.write_page(site, SETS, front, "sets", "build_schemas.py", "\n".join(out))


if __name__ == "__main__":
    sys.exit(pages.main(make))
