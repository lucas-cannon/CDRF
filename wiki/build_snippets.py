"""Show part of a JSON file of the repository, or a Starlark file, in a page, without typing it in.

    python3 wiki/build_snippets.py [--check]

A page holds a region whose first marker names the file, and the part of it by a dotted path (none for the whole file):

    <!-- snippet: examples/walker.cdrf | space.node_types.Knee | keep features, graph.ports | hide frames -->
    <!-- /snippet -->

- `keep` shows only these entries of the part; `…` stands for what is left out beside them.
- `hide` shows these entries as `{…}`, `[…]` or `…`.

Both are paths from the part itself, and a number in a path is a place in a list. A path that isn't in the file is an error,
so a page can't go on showing what the file no longer holds. A whole file is shown as it is written, and a `.star`
file only whole. Numbers are shown as the file writes them. A plain fenced block is never touched: a deliberately wrong example is
simply typed in.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pages
from pages import WikiError

WIDTH = 72  # of a line, as far as it can be broken: what fits beside the sidebars
MORE = "…"


class _As:
    """Something written as it is: a number with the file's own digits, or a mark for what is left out."""

    def __init__(self, text: str):
        self.text = text


def load(path: Path):
    """A JSON file, its numbers as they are written."""
    return json.loads(path.read_text(encoding="utf-8"), parse_int=_As, parse_float=_As)


def _step(value, key: str):
    if isinstance(value, dict) and key in value:
        return value[key]
    if isinstance(value, list) and key.isdecimal() and int(key) < len(value):
        return value[int(key)]
    raise WikiError(f"there is no '{key}'")


def part(value, path: str):
    """What is at a dotted path."""
    for key in filter(None, path.split(".")):
        try:
            value = _step(value, key)
        except WikiError as e:
            raise WikiError(f"{e} on the way to '{path}'") from None
    return value


def keep(value, paths: list[str]):
    """Only what is at the paths, in the file's order, with a mark where something is left out."""
    if "" in paths:
        return value
    below: dict[str, list[str]] = {}
    for p in paths:
        key, _, rest = p.partition(".")
        _step(value, key)
        below.setdefault(key, []).append(rest)
    if isinstance(value, list):
        return [keep(v, below[str(i)]) if str(i) in below else _As(MORE) for i, v in enumerate(value)]
    kept = {k: keep(v, below[k]) for k, v in value.items() if k in below}
    return kept if len(kept) == len(value) else {**kept, MORE: None}


def hide(value, path: str):
    """The value with what is at the path folded away."""
    key, _, rest = path.partition(".")
    inside = _step(value, key)
    new = hide(inside, rest) if rest else _As("{…}" if isinstance(inside, dict) else "[…]" if isinstance(inside, list) else MORE)
    return {**value, key: new} if isinstance(value, dict) else [new if i == int(key) else v for i, v in enumerate(value)]


def _line(value) -> str:
    if isinstance(value, _As):
        return value.text
    if isinstance(value, dict):
        return "{" + ", ".join(MORE if k == MORE else f"{_line(k)}: {_line(v)}" for k, v in value.items()) + "}"
    if isinstance(value, list):
        return "[" + ", ".join(map(_line, value)) + "]"
    return json.dumps(value, ensure_ascii=False)


def text(value, name: str = "", indent: str = "") -> str:
    """JSON as the examples are written: on one line what fits there. With a name, `"name": …`."""
    before = f"{_line(name)}: " if name else ""
    whole = before + _line(value)
    if not isinstance(value, (dict, list)) or not value or len(indent + whole) <= WIDTH:
        return whole
    inner = indent + "  "
    if isinstance(value, dict):
        inside, ends = [MORE if k == MORE else text(v, k, inner) for k, v in value.items()], "{}"
    else:
        inside, ends = [text(v, "", inner) for v in value], "[]"
    return f"{before}{ends[0]}\n" + ",\n".join(inner + line for line in inside) + f"\n{indent}{ends[1]}"


def fenced(value, name: str = "") -> str:
    return f"```json\n{text(value, name)}\n```"


def snippet(args: str) -> str:
    """The block for what a marker asks for."""
    file, *rest = (a.strip() for a in args.split("|"))
    path = (pages.ROOT / file).resolve()
    if pages.ROOT not in path.parents or not path.is_file():
        raise WikiError(f"there is no file {file!r} in the repository")
    if path.suffix == ".star" and rest:
        raise WikiError(f"{file} is shown whole: a path, 'keep' and 'hide' are for JSON")
    if not rest:
        return f"```{'python' if path.suffix == '.star' else 'json'}\n{path.read_text(encoding='utf-8').strip()}\n```"
    where = rest.pop(0) if rest and not re.match(r"(keep|hide) ", rest[0]) else ""
    value = part(load(path), where)
    for r in rest:
        word, _, paths = r.partition(" ")
        names = [p.strip() for p in paths.split(",") if p.strip()]
        if word not in ("keep", "hide") or not names:
            raise WikiError(f"expected 'keep …' or 'hide …', not {r!r}")
        if word == "keep":
            value = keep(value, names)
        else:
            for p in names:
                value = hide(value, p)
    name = where.rpartition(".")[2]
    return fenced(value, "" if name.isdecimal() else name)


def make(site: pages.Site) -> None:
    for page in site.pages():
        old = site.read(page)
        try:
            new = pages.fill(old, "snippet", lambda r: snippet(r.args))
        except WikiError as e:
            raise WikiError(f"{pages.said(page)}: {e}") from None
        if new != old:
            site.write(page, new)


if __name__ == "__main__":
    sys.exit(pages.main(make))
