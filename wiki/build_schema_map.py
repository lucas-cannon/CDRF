"""Draw the map in the wiki page `Schemas/index.md` from the schemas that come with `cdrf`.

    python3 wiki/build_schema_map.py [--check]

Only the region `map` is generated (by `src/cdrf/schema_map.py`); the rest of the page is written by hand. A schema links to
its own page, which `build_schemas.py` makes. Needs the Python packages `cdrf` needs.
"""
from __future__ import annotations

import sys

import pages

sys.path.insert(0, str(pages.ROOT / "src"))

from cdrf import standard_schemas  # noqa: E402
from cdrf.schema_map import draw  # noqa: E402

PAGE = pages.CONTENT / "Schemas" / "index.md"


def make(site: pages.Site) -> None:
    drawn = draw(standard_schemas(), links={n: f"Schemas/{n}" for n in standard_schemas()})
    site.write(PAGE, pages.fill(site.read(PAGE), "map", lambda r: drawn))


if __name__ == "__main__":
    sys.exit(pages.main(make))
