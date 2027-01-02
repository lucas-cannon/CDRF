"""List the pages of a folder, with their summaries, in its `index.md`.

    python3 wiki/build_children.py [--check]

A folder's `index.md` that holds the region `children` gets one line for each page in the folder, and for each folder in it
that has an `index.md`. The order is `order` in their front matter (a number; 50 when there is none), then the title.
"""
from __future__ import annotations

import sys

import pages


def make(site: pages.Site) -> None:
    every = site.pages()
    for index in every:
        if not pages.regions(site.read(index), "children"):
            continue
        if index.name != "index.md":
            raise pages.WikiError(f"{pages.said(index)}: only a folder's index.md has a region 'children'")
        inside = [p for p in every if p != index and (p.parent == index.parent or p.name == "index.md" and p.parent.parent == index.parent)]
        lines = []
        for p in sorted(inside, key=lambda p: pages.place(site, p)):
            summary = site.front(p).get("summary")
            lines.append(f"- {pages.link(p, pages.title(site, p))}" + (f": {pages.plain(summary)}" if summary else ""))
        site.write(index, pages.fill(site.read(index), "children", lambda r: "\n".join(lines)))


if __name__ == "__main__":
    sys.exit(pages.main(make))
