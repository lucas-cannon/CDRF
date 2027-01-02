"""Write all that is generated in the wiki, and SPEC.md.

    python3 wiki/build.py            write what changed
    python3 wiki/build.py --check    write nothing; exit 1 and say which files are stale, if any is

Run it after changing a schema, a docstring, the command line, an example, or a page's front matter. Each script named here does
its own part alone, in the same way. Needs the Python packages `cdrf` needs.
"""
from __future__ import annotations

import sys

import build_api
import build_children
import build_code_map
import build_commands
import build_drawings
import build_glossary
import build_schema_map
import build_schemas
import build_sidebar
import build_snippets
import build_spec
import build_vocabulary
import pages

# In this order: the later ones read the front matter and the text that the earlier ones write.
GENERATORS = (build_schemas, build_schema_map, build_commands, build_api, build_snippets, build_drawings, build_code_map, build_children,
              build_glossary, build_sidebar, build_vocabulary, build_spec)

if __name__ == "__main__":
    sys.exit(pages.main(*(g.make for g in GENERATORS)))
