"""Build `SPEC.md` from the wiki's Specification pages, which are the normative spec.

    python3 wiki/build_spec.py            write ../SPEC.md
    python3 wiki/build_spec.py --check    exit 1 if ../SPEC.md is stale

A page's text between `<!-- wiki -->` and `<!-- /wiki -->` is wiki-only (summaries, links back, Relates To) and is
left out. Wiki links outside code become their text. Pages join in file-name order after the Specification index, separated by `---`.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pages

PAGES = pages.CONTENT / "Specification"
SPEC = pages.ROOT / "SPEC.md"
_FRONT = re.compile(r"\A---\n(.*?)\n---\n", re.S)
_WIKI = re.compile(r"<!-- wiki -->.*?<!-- /wiki -->\n?", re.S)
_SNIPPET = re.compile(r"^[ \t]*<!-- /?snippet\b.*-->\n", re.M)
_CODE = re.compile(r"(^```.*?^```|`[^`\n]*`)", re.S | re.M)
_LINK = re.compile(r"\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|([^\]]+))?\]\]")


def _body(text: str) -> tuple[dict, str]:
    """A page's frontmatter (flat `key: value`) and its spec text."""
    m = _FRONT.match(text)
    meta = dict(line.split(": ", 1) for line in m.group(1).splitlines() if ": " in line) if m else {}
    body = _SNIPPET.sub("", _WIKI.sub("", text[m.end():] if m else text))
    parts = _CODE.split(body)  # code is at the odd places, and its `[[` are JSON, not links
    parts[::2] = [_LINK.sub(lambda l: l.group(2) or l.group(1).rsplit("/", 1)[-1], x) for x in parts[::2]]
    body = "".join(parts)
    return meta, body.strip()


def build(site: pages.Site) -> str:
    """SPEC.md's text."""
    meta, preamble = _body(site.read(PAGES / "index.md"))
    parts = [f"# {meta['spec_title']}\n\n<!-- Generated from wiki/content/Specification by wiki/build_spec.py: edit those "
             f"pages, not this file. -->\n\n{preamble}"]
    parts += [_body(site.read(p))[1] for p in sorted(PAGES.glob("[0-9]*.md"))]
    return re.sub(r"\n{3,}", "\n\n", "\n\n---\n\n".join(parts)) + "\n"


def make(site: pages.Site) -> None:
    site.write(SPEC, build(site))


if __name__ == "__main__":
    sys.exit(pages.main(make))
