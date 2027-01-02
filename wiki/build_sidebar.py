"""Give the sidebar the order of the pages.

    python3 wiki/build_sidebar.py [--check]

Quartz sorts its sidebar by title, folders first, with a function that `quartz.config.yaml` may replace. This writes one there
that first looks at `order` in a page's front matter (a number; 50 when there is none; a folder has that of its `index.md`).
"""
from __future__ import annotations

import json
import re
import sys

import pages

CONFIG = pages.WIKI / "quartz.config.yaml"
SORT = """(a, b) => {{ const at = {at}; const place = (n) => at[n.data?.filePath] ?? {last};
 return place(a) - place(b) || b.isFolder - a.isFolder || a.displayName.localeCompare(b.displayName, undefined, {{ numeric: true, sensitivity: "base" }}) }}"""


def make(site: pages.Site) -> None:
    at = {p.relative_to(pages.CONTENT).as_posix(): site.front(p)["order"] for p in site.pages() if "order" in site.front(p)}
    sort = SORT.format(at=json.dumps(at, ensure_ascii=False), last=pages.LAST).replace("\n", "")
    text, found = re.subn(r"(?m)^( *)(# order: .*\n).*\n( *# /order)$", lambda m: f"{m[1]}{m[2]}{m[1]}sortFn: {json.dumps(sort, ensure_ascii=False)}\n{m[3]}",
                          site.read(CONFIG))
    if found != 1:
        raise pages.WikiError(f"{pages.said(CONFIG)} needs the lines '# order: …' and '# /order' once, with one line between them")
    site.write(CONFIG, text)


if __name__ == "__main__":
    sys.exit(pages.main(make))
