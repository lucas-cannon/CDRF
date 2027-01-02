"""Write the glossary from the summaries of the pages.

    python3 wiki/build_glossary.py [--check]

Each page with a `summary` in its front matter is a term, by its title. Terms that have no page are in `wiki/glossary.json`, as
`{"term": "what it is"}`, or `{"term": {"is": "what it is", "at": "Schemas/index"}}` when a page tells more about it; one that gets a
page of that title has to leave the file.
"""
from __future__ import annotations

import json
import sys

import pages

PAGE = pages.CONTENT / "Glossary.md"
TERMS = pages.WIKI / "glossary.json"


def make(site: pages.Site) -> None:
    rows = {}
    for p in site.pages():
        if p != PAGE and (summary := site.front(p).get("summary")):
            rows[pages.title(site, p).casefold(), pages.said(p)] = [pages.link(p, pages.title(site, p)), pages.plain(summary)]
    for term, held in json.loads(site.read(TERMS)).items():
        text, at = (held["is"], held["at"]) if isinstance(held, dict) else (held, "")
        if any(name == term.casefold() for name, _ in rows):
            raise pages.WikiError(f"'{term}' has a page with a summary: take it out of {pages.said(TERMS)}")
        rows[term.casefold(), ""] = [pages.link(pages.CONTENT / f"{at}.md", term) if at else term, pages.plain(text)]
    front = {"title": "Glossary", "summary": "Every term in one line, linked to its page."}
    pages.write_page(site, PAGE, front, "glossary", "build_glossary.py",
                     "\n".join(pages.table(["Term", "In one line"], [rows[k] for k in sorted(rows)])))


if __name__ == "__main__":
    sys.exit(pages.main(make))
