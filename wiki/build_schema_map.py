"""Draw the map in the wiki page `Reference/Schema map.md` from the schemas that come with `cdrf`.

    python3 wiki/build_schema_map.py            write the page
    python3 wiki/build_schema_map.py --check    exit 1 if the page is stale

Only what is between `<!-- map: … -->` and `<!-- /map -->` is generated (by `src/cdrf/schema_map.py`); the rest of the page is
written by hand. A schema links to the Reference page of its name, when there is one. Needs the Python packages `cdrf` needs.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PAGE = HERE / "content" / "Reference" / "Schema map.md"
sys.path.insert(0, str(HERE.parent / "src"))

from cdrf import standard_schemas  # noqa: E402
from cdrf.schema_map import draw  # noqa: E402


def links() -> dict[str, str]:
    """The Reference page of each schema, found by its name: `joint_limits` is in `24 Joint limits.md`."""
    pages = {p.stem.split(" ", 1)[1].lower().replace(" ", "_"): p.stem for p in PAGE.parent.glob("[0-9]* *.md")}
    return {n: pages[n].replace(" ", "-") for n in standard_schemas() if n in pages}


def build() -> str:
    """The page's text."""
    return re.sub(r"(<!-- map: [^\n]*-->\n).*(<!-- /map -->)", lambda m: f"{m[1]}{draw(standard_schemas(), links=links())}\n{m[2]}",
                  PAGE.read_text(encoding="utf-8"), flags=re.S)


def main() -> int:
    text = build()
    if "--check" in sys.argv:
        if PAGE.read_text(encoding="utf-8") != text:
            print(f"{PAGE} is stale: run python3 wiki/build_schema_map.py", file=sys.stderr)
            return 1
        return 0
    PAGE.write_text(text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
