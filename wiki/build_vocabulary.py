"""Write what the plugin `plugins/cdrf-json` knows of the format, from the schemas that come with `cdrf`.

    python3 wiki/build_vocabulary.py [--check]

`plugins/cdrf-json/vocabulary.json` says, for the core and for each schema, which entries there are (`fields`), which hold a map
whose keys are names somebody chose (`maps`), and which hold such a name (`refs`). A schema's entries are those of its fields and of
every class in them, its own or not. The core's are listed here, since no schema defines them. Needs the Python packages
`cdrf` needs.
"""
from __future__ import annotations

import json
import sys

import pages

sys.path.insert(0, str(pages.ROOT / "src"))

from cdrf import standard_schemas  # noqa: E402

FILE = pages.WIKI / "plugins" / "cdrf-json" / "vocabulary.json"
CORE = {
    "fields": ["cdrf", "meta", "schemas", "space", "robots", "name", "hash", "path", "version", "optional", "description", "authors", "license", "url",
               "files", "parameters", "constraints", "on", "expr", "features", "type", "min", "max", "default", "unit", "values"],
    "maps": ["schemas", "robots", "files", "parameters", "features"],  # and every section that a schema declares
    "refs": ["type"],
    "words": ["real", "integer", "bool", "enum", "string"],  # what `type` may also be, of a feature or a parameter
    "exprs": ["expr"],
}


def _of(s, schemas) -> dict[str, list[str]]:
    kinds: dict[str, set[str]] = {}

    def add(name: str, spec, inside: tuple) -> None:
        t, is_map = spec.type, False
        while True:
            is_map |= t.kind == "map"
            if t.of is not None:
                t = t.of
            elif t.kind == "value" and "is" in (held := schemas[t.owner].value_types[t.name]):
                t = held["is"].type
            else:
                break
        kinds.setdefault(name, set()).add("maps" if is_map else "refs" if t.kind in ("item", "ref", "select", "pick") or spec.raw.get("plain") else "fields")
        if t.kind == "value" and (t.owner, t.name) not in inside:
            for entry, e in schemas[t.owner].value_types[t.name]["class"].items():
                add(entry, e, (*inside, (t.owner, t.name)))
    for fields in s.on.values():
        for f, spec in fields.items():
            add(f, spec, ())
    if mixed := sorted(n for n, k in kinds.items() if len(k) > 1):
        raise pages.WikiError(f"schema '{s.name}': the plugin cdrf-json tells entries apart by name, and '{mixed[0]}' is of two sorts")
    return {"fields": sorted(kinds), **{k: sorted(n for n, of in kinds.items() if k in of) for k in ("maps", "refs")}}


def make(site: pages.Site) -> None:
    schemas = standard_schemas()
    sections = sorted({x for s in schemas.values() for x in s.sections})
    core = {**CORE, "fields": [*CORE["fields"], *sections], "maps": [*CORE["maps"], *sections]}
    lines = ",\n".join(f"    {json.dumps(n)}: {json.dumps(_of(s, schemas))}" for n, s in sorted(schemas.items()))
    site.write(FILE, f'{{\n  "generated": "by wiki/build_vocabulary.py, do not edit",\n  "core": {json.dumps(core)},\n  "schemas": {{\n{lines}\n  }}\n}}\n')


if __name__ == "__main__":
    sys.exit(pages.main(make))
