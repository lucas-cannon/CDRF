"""Write the page that says which page explains which file of the package.

    python3 wiki/build_code_map.py [--check]

A page claims files with `source` in its front matter, a list of paths from the top of the repository. Every file of
`src/cdrf/` has to be claimed, or named in `wiki/unclaimed.json`, the files that still wait for a page. A test
(`tests/test_wiki.py`) fails when a file is neither, and when one is both, so that list can only shrink.
"""
from __future__ import annotations

import ast
import json
import sys
from pathlib import Path

import pages
from pages import ROOT, link, plain, table

PAGE = pages.CONTENT / "Code map.md"
WAITING = pages.WIKI / "unclaimed.json"
CODE = ROOT / "src" / "cdrf"
GROUPS = (("Core", ""), ("Schemas", "standard"), ("Sets", "standard/sets"), ("Converters", "convert"))  # and the folder of each


def files() -> list[str]:
    """Every file of the package, from the top of the repository."""
    return sorted(pages.said(p) for p in CODE.rglob("*") if p.is_file() and "__pycache__" not in p.parts)


def claims(site: pages.Site) -> dict[str, list[Path]]:
    """The pages that claim each file."""
    found: dict[str, list[Path]] = {}
    for p in site.pages():
        named = site.front(p).get("source") or []
        for f in [named] if isinstance(named, str) else named:
            if not (ROOT / f).is_file():
                raise pages.WikiError(f"{pages.said(p)}: 'source' names {f}, and there is no such file")
            found.setdefault(f, []).append(p)
    return found


def about(path: Path) -> str:
    """What a file says of itself, in a sentence."""
    text = path.read_text(encoding="utf-8")
    if path.suffix == ".json":
        return json.loads(text).get("description", "")
    if path.suffix in (".py", ".star"):
        first = text.lstrip().partition("\n")[0]
        return pages.sentence(ast.get_docstring(ast.parse(text)) or (first.lstrip("# ") if first.startswith("#") else ""))
    return pages.sentence(text.partition("\n")[0].strip("/* "))  # a comment, in CSS or JavaScript


def make(site: pages.Site) -> None:
    claimed, out = claims(site), []
    for title, folder in GROUPS:
        here = [f for f in files() if Path(f).parent == (CODE / folder).relative_to(ROOT)]
        rows: dict[str, list[str]] = {}  # the files of one schema share a line
        for f in here:
            name = Path(f).stem if folder == "standard" and (CODE / folder / f"{Path(f).stem}.json").is_file() else Path(f).name
            rows.setdefault(name, []).append(f)
        lines = []
        for name, held in rows.items():
            held.sort(key=lambda f: not f.endswith(".json"))  # the definition says what the schema is
            by = sorted({p for f in held for p in claimed.get(f, [])})
            lines.append([", ".join(f"`{Path(f).name}`" for f in held), plain(about(ROOT / held[0])),
                          ", ".join(link(p, pages.title(site, p)) for p in by) or "*no page yet*"])
        where = pages.said(CODE / folder)
        out += [f"## {title}", f"In `{where}/`:", "", *table(["File", "What it is", "Page"], lines), ""]
    front = {"title": "Code map", "summary": "Which page explains which file of the package."}
    pages.write_page(site, PAGE, front, "code-map", "build_code_map.py", "\n".join(out))


if __name__ == "__main__":
    sys.exit(pages.main(make))
