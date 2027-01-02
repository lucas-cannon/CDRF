"""Write a page for each schema that comes with `cdrf`, and the page of the named sets.

    python3 wiki/build_schemas.py [--check]

`Schemas/<name>.md` has the region `schema`, made from the schema's definition and its docstrings, so a new schema gets its page
by running this. Anything written by hand above the region stays; with such a top, the region no longer repeats the schema's
description, nor its example when the top shows one.

The example is `examples/schemas/<name>.json` when there is one, and else the first use of the schema in
`examples/walker.cdrf`. Needs the Python packages `cdrf` needs.
"""
from __future__ import annotations

import json
import sys

import pages
from build_snippets import fenced, load
from pages import CONTENT, ROOT, WikiError, link, plain, table

sys.path.insert(0, str(ROOT / "src"))

from cdrf import named_sets, standard_schemas  # noqa: E402
from cdrf.schema_map import about, arrows, levels  # noqa: E402
from cdrf.schemas import STANDARD, FieldSpec, Schema, Type, version  # noqa: E402

FOLDER = CONTENT / "Schemas"
SETS = FOLDER / "Sets.md"
EXAMPLES = ROOT / "examples" / "schemas"
WALKER = ROOT / "examples" / "walker.cdrf"
SCHEMAS = standard_schemas()


def page(name: str):
    return FOLDER / f"{name}.md"


def words(name: str) -> str:
    return name.replace("_", " ")


# --- types, defaults and fields ---------------------------------------------------------------------------------------
def _thing(section: str) -> str:
    """One element of a section: a node of `nodes`, a node type of `node_types`."""
    for s in SCHEMAS.values():
        for kind, held in s.kinds.items():
            if section in (held["types"], held.get("instances")):
                return f"{words(kind)} type" if section == held["types"] else words(kind)
    return words(section)


def _article(noun: str) -> str:
    return f"{'an' if noun[0] in 'aeiou' else 'a'} {noun}"


def _owned(s: Schema, t: Type, noun: str) -> str:
    """A noun, linked to the schema it comes from when that is another."""
    return noun if t.owner == s.name else link(page(t.owner), noun)


def kind(s: Schema, t: Type, names: str = "", many: bool = False) -> str:
    """A type in words, `many` for what a list holds. `names`: what the keys of a map are the names of."""
    def named(noun: str) -> str:
        return f"{_owned(s, t, noun)} names" if many else f"name of {_owned(s, t, _article(noun))}"
    if t.kind == "enum":
        return " or ".join(f"`{v}`" for v in t.values) if len(t.values) < 3 else "one of " + ", ".join(f"`{v}`" for v in t.values)
    if t.kind == "list":
        return f"list of {kind(s, t.of, many=True)}"
    if t.kind == "array":
        return f"{t.size} × {kind(s, t.of, many=True)}"
    if t.kind == "map":
        key = words(names) if names else _owned(s, t.key, words(t.key.name)) if t.key and t.key.kind == "item" else "name"
        return f"{key} → {kind(s, t.of)}"
    if t.kind == "value":
        return f"[[#Value types|{t.name}]]" if t.owner == s.name else link(page(t.owner), f"{t.owner}.{t.name}", "Value types")
    if t.kind == "item":
        return named(words(t.name))
    if t.kind == "ref":
        return named(_thing(t.name))
    if t.kind in ("select", "pick"):
        return f"{_owned(s, t, (_thing if t.kind == 'select' else words)(t.name) + 's')}, by pattern"
    return f"{t.kind}s" if many and t.kind in ("string", "file") else t.kind


def _number(x) -> str:
    return json.dumps(x).replace("-", "−")


def limits(raw: dict) -> str:
    """The unit and the bounds of a value, as `, in m, ≥ 0`."""
    out = f", in {plain(raw['unit'])}" if "unit" in raw else ""
    if "min" in raw and "max" in raw:
        return f"{out}, {_number(raw['min'])} to {_number(raw['max'])}"
    return out + (f", ≥ {_number(raw['min'])}" if "min" in raw else "") + (f", ≤ {_number(raw['max'])}" if "max" in raw else "")


def default(f: FieldSpec) -> str:
    if f.derive:
        return "worked out"
    if f.has_default:
        return "empty" if f.default in ({}, []) else f"`{json.dumps(f.default, ensure_ascii=False)}`"
    return "optional" if f.optional else "**required**"


def _inside(s: Schema, t: Type) -> tuple[str, str]:
    """The class of the schema's own that a type holds, if any, and how many names or places lie on the way to it."""
    way = ""
    while t.of is not None:
        way, t = way + ".*", t.of
    return (t.name if t.kind == "value" and t.owner == s.name and "class" in s.value_types[t.name] else ""), way


def rows(s: Schema, name: str, f: FieldSpec, shown: dict[str, str], path: tuple = (), made: bool = False) -> list[list[str]]:
    """A field's line, then one for each entry of the class it holds, dotted. A class is laid out once on a page. `made`: the
    field is in one that is worked out, so nobody has to write it."""
    meaning = plain(f.raw.get("description", ""))
    held, way = _inside(s, f.type)
    if held and held in shown:
        meaning += f" (entries as for `{shown[held]}` above)"
    if f.settable:
        meaning += " · *a robot may set it*"
    extra = (", none twice" if f.raw.get("unique") else "") + (", no expressions" if f.raw.get("plain") else "")
    out = [[f"`{name}`", kind(s, f.type, f.names) + limits(f.raw) + extra, "always" if made and not f.optional else default(f), meaning]]
    if held and held not in shown and held not in path:
        shown[held] = name + way
        for entry, spec in s.value_types[held]["class"].items():
            out += rows(s, f"{name}{way}.{entry}", spec, shown, (*path, held), made or bool(f.derive))
    return out


# --- the page ---------------------------------------------------------------------------------------------------------
def diagram(s: Schema) -> list[str]:
    """What a schema builds on and what builds on it, leaving out what follows from the rest. Each arrow points at what is built on,
    which is on the left, as in the map."""
    near = [(a, b) for a, b in arrows(SCHEMAS) if s.name in (a, b)]
    if not near:
        return []
    below, above = [b for a, b in near if a == s.name], [a for a, b in near if b == s.name]
    out = ["```mermaid", "flowchart RL"]
    for group, title, names in (("below", "builds on", below), ("above", "needed by", above)):
        if names:
            out += [f'  subgraph {group}["{title}"]', *(f'    s_{n}["{n}"]' for n in names), "  end"]
    out += [f'  s_{s.name}(["<b>{s.name}</b>"])', *(f"  s_{a} --> s_{b}" for a, b in near), "```", ""]
    return out


def example(s: Schema) -> list[str]:
    """The schema's own example, or where the walker first says something with it."""
    own = EXAMPLES / f"{s.name}.json"
    if own.is_file():
        value, way = load(own), []
        while isinstance(value, dict) and len(value) == 1 and len(way) < 3:  # to the part of a type or an element it is about
            (key, value), = value.items()
            way.append(key)
        return [f"From `{pages.said(own)}`, which adds this to the walker" + (f" at `{'.'.join(way[:-1])}`" if len(way) > 1 else "") + ":",
                "", fenced(value, way[-1] if way else ""), ""]
    found = None

    def visit(value, way: tuple):
        nonlocal found
        if found or not isinstance(value, dict):
            return
        if value.get(s.name) and way[-1:] != (s.name,) and way[-1:] != ("schemas",):
            found = way, value[s.name]
            return
        for k, v in value.items():
            visit(v, (*way, k))
    data = load(WALKER)
    visit({k: v for k, v in data.items() if k in ("space", "robots")}, ())
    if not found:
        return []
    return [f"From `{pages.said(WALKER)}`, at `{'.'.join(found[0])}`:", "", fenced(found[1], s.name), ""]


def body(s: Schema, top: str) -> str:
    """What the region `schema` holds."""
    a, files = about(s, SCHEMAS), EXAMPLES / f"{s.name}.json"
    out = [] if top.strip() else [plain(s.raw["description"][:1].upper() + s.raw["description"][1:]), ""]
    sets: dict[str, list[str]] = {}
    for held in a.sets:
        name, _, v = held.rpartition(" ")
        sets.setdefault(name, []).append(v)
    out += table(["Version", "Builds on", "Needed by", "In the sets"],
                 [[s.raw["version"], *(", ".join(link(page(n), n) for n in names) or "nothing" for names in (s.builds_on, a.needed_by)),
                   ", ".join(link(SETS, f"{n} {', '.join(vs)}") for n, vs in sets.items()) or "none"]]) + [""]
    out += diagram(s)
    shown_above = "<!-- snippet:" in top and (pages.said(files) in top or not files.is_file())
    if not shown_above and (shown := example(s)):
        out += ["## Example", *shown]
    if s.kinds:
        out += ["## Kinds of element", *table(["Kind", "What it is", "Types in", "Instances in"],
                [[words(k), plain(d.get("description", "")), f"`{d['types']}`", f"`{d['instances']}`" if "instances" in d else "—"] for k, d in s.kinds.items()]), ""]
    shown: dict[str, str] = {}
    if any(s.on.values()):
        out += ["## Fields"]
        for target, fields in s.on.items():
            lines = [r for f, spec in fields.items() for r in rows(s, f, spec, shown)]
            out += [f"### On {'the ' if target in ('space', 'robot') else ''}{words(target)}", *table(["Field", "Type", "Default", "Meaning"], lines), ""]
    if s.value_types:
        lines = []
        for n, d in s.raw["value_types"].items():
            held = s.value_types[n]
            said = (", ".join(f"`{e}`" for e in held["class"]) if "class" in held else kind(s, held["is"].type)) + limits(d)
            lines.append([f"`{n}`", said, plain(d.get("description", ""))])
        out += ["## Value types", *table(["Type", "Holds", "What it is"], lines), ""]
        left = {n: d for n, d in s.value_types.items() if "class" in d and n not in shown}
        for n, d in left.items():  # a class that only other schemas use
            out += [f"### {n}", *table(["Entry", "Type", "Default", "Meaning"],
                                      [r for e, spec in d["class"].items() for r in rows(s, e, spec, shown, (n,))]), ""]
    rules: dict[str, list[str]] = {}
    for where, doc in [*((f"{words(t)}", doc) for t, _, doc in a.rules), *((f"every `{t}`", doc) for t, doc in a.checks)]:
        rules.setdefault(plain(doc), []).append(where)
    if rules:
        out += ["## Rules", *(f"- {doc} *({', '.join(on)})*" for doc, on in rules.items()), ""]
    if a.functions:
        out += ["## Functions", "For expressions and constraints:", "",
                *table(["Call", "Gives"], [[f"`{s.name}.{f}({args})`", plain(doc)] for f, args, doc in a.functions]), ""]
    worked = [[f"`{f}`, on {'the ' if t in ('space', 'robot') else ''}{words(t)}", spec.derive] for t, fs in s.on.items() for f, spec in fs.items() if spec.derive]
    worked += [[f"changes every {link(page(o), f'{o}.{t}', 'Value types')}", f] for (o, t), f in s.changes.items()]
    if worked:
        out += ["## Worked out in Python",
                *table(["What", "By", "How"], [[what, f"`{f}`", plain(getattr(s.code, f).__doc__.strip().partition("\n\n")[0])] for what, f in worked]), ""]
    return "\n".join(out)


# What a schema's page explains besides the schema's own files: modules of the package made for it.
ALSO = {"frames": ["src/cdrf/frames.py"], "rigid_body": ["src/cdrf/inertia.py"]}


def _source(name: str) -> list[str]:
    return [pages.said(p) for p in (STANDARD / f"{name}{x}" for x in (".json", ".star", ".py")) if p.is_file()] + ALSO.get(name, [])


def make(site: pages.Site) -> None:
    for name, s in SCHEMAS.items():
        at = page(name)
        top = pages.by_hand(site.read(at), ["schema"]) if site.has(at) else ""
        front = {"title": name, "summary": s.raw["description"], "source": _source(name), "order": 1 + levels(SCHEMAS)[name]}
        pages.write_page(site, at, front, "schema", "build_schemas.py", body(s, top))
    for p in site.pages():
        if p.parent == FOLDER and p.stem not in SCHEMAS and pages.regions(site.read(p), "schema"):
            raise WikiError(f"{pages.said(p)} is about a schema that is no longer there: move what is written by hand, and delete it")

    sets = named_sets()
    about_sets = {n: json.loads((STANDARD / "sets" / f"{n}.json").read_text(encoding="utf-8"))["description"] for n in sets}
    columns = [(n, v) for n, versions in sets.items() for v in sorted(versions, key=version)]
    order = sorted(SCHEMAS, key=lambda n: (levels(SCHEMAS)[n], n))
    out = [*table(["Set", "What it is"], [[f"`{n}`", plain(d)] for n, d in about_sets.items()]), "", "## What each version holds",
           *table(["Schema", *(f"{n} {v}" for n, v in columns)], [[link(page(s), s), *(sets[n][v].get(s, "—") for n, v in columns)] for s in order])]
    front = {"title": "Sets", "summary": "A named set stands for a list of schemas, each in one version, so that a file can name them all at once.",
             "source": [pages.said(STANDARD / "sets" / f"{n}.json") for n in sets], "order": 0}
    pages.write_page(site, SETS, front, "sets", "build_schemas.py", "\n".join(out))


if __name__ == "__main__":
    sys.exit(pages.main(make))
