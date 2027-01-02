"""Give the sidebar the order of the pages, and leave out the page of each schema.

    python3 wiki/build_sidebar.py [--check]

Quartz sorts and filters its sidebar with functions that `quartz.config.yaml` may replace. This writes both there:

- `sortFn` first looks at `order` in a page's front matter (a number; 50 when there is none; a folder has that of its `index.md`);
  after that it does what Quartz does, folders first and then by title.
- `filterFn` leaves out each page with the region `schema`, since the map in `Schemas/index` opens those, and the tags, as Quartz does.
"""
from __future__ import annotations

import json
import re
import sys

import pages

CONFIG = pages.WIKI / "quartz.config.yaml"
SORT = """(a, b) => {{ const at = {at}; const place = (n) => at[n.data?.filePath] ?? {last};
 return place(a) - place(b) || b.isFolder - a.isFolder || a.displayName.localeCompare(b.displayName, undefined, {{ numeric: true, sensitivity: "base" }}) }}"""
KEEP = '(node) => node.slugSegment !== "tags" && !{hidden}.includes(node.data?.filePath)'


def _write(text: str, name: str, key: str, function: str) -> str:
    """The configuration with the line between the comments `# name: …` and `# /name` written anew."""
    line = f"{key}: {json.dumps(function, ensure_ascii=False)}"
    text, found = re.subn(rf"(?m)^( *)(# {name}: .*\n).*\n( *# /{name})$", lambda m: f"{m[1]}{m[2]}{m[1]}{line}\n{m[3]}", text)
    if found != 1:
        raise pages.WikiError(f"{pages.said(CONFIG)} needs the lines '# {name}: …' and '# /{name}' once, with one line between them")
    return text


def make(site: pages.Site) -> None:
    hidden = [p for p in site.pages() if pages.regions(site.read(p), "schema")]
    at = {p: site.front(p)["order"] for p in site.pages() if p not in hidden and "order" in site.front(p)}

    def said(p) -> str:
        return p.relative_to(pages.CONTENT).as_posix()
    sort = SORT.format(at=json.dumps({said(p): n for p, n in at.items()}, ensure_ascii=False), last=pages.LAST).replace("\n", "")
    keep = KEEP.format(hidden=json.dumps([said(p) for p in hidden], ensure_ascii=False))
    site.write(CONFIG, _write(_write(site.read(CONFIG), "order", "sortFn", sort), "hidden", "filterFn", keep))


if __name__ == "__main__":
    sys.exit(pages.main(make))
