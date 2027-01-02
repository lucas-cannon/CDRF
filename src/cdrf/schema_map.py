"""A picture of how schemas fit together, drawn from their definitions alone: a new schema needs nothing added here.

    python -m cdrf.schema_map [FILE …] [-o map.html]

writes a page that stands alone, with the schemas that come with `cdrf` and those of each FILE: a `.cdrf` file, or a
schema's own JSON file. `wiki/build_schema_map.py` puts the same picture in the wiki.

`schema_map.js` lights up what a click is about, and `schema_map.css` has the colours; without the first all of it is still
there to read, but for the pictures of single fields, which a tick box shows.
"""
from __future__ import annotations

import argparse
import ast
import sys
from dataclasses import dataclass
from html import escape
from pathlib import Path
from typing import Iterable, Mapping

from .problems import loads
from .schemas import Schema, SchemaError, Type, choose, named_sets, schema_from_file, standard_schemas

HERE = Path(__file__).parent
HEIGHT, GAP, BETWEEN, EDGE = 32, 14, 46, 8  # of a box; between boxes of a column; between columns; round the picture
LETTER, SMALL = 7.6, 6.2  # the width to allow for a letter in a box, and for one of the small text beside a field
ROW, ACROSS = 22, 90  # of a picture of fields: the height of a field, and the room for the arrows


# --- what builds on what ---------------------------------------------------------------------------------------------
def _needs(schemas: Mapping[str, Schema]) -> dict[str, set]:
    """All that each schema builds on, directly or not."""
    out: dict[str, set] = {}

    def visit(n: str, path: tuple) -> set:
        if n in path:
            raise SchemaError("schemas build on each other: " + " -> ".join((*path, n)))
        if n not in out:
            if left := sorted(set(schemas[n].builds_on) - set(schemas)):
                raise SchemaError(f"schema '{n}' builds on '{left[0]}', which was not given")
            below = [visit(b, (*path, n)) for b in schemas[n].builds_on]
            out[n] = set(schemas[n].builds_on).union(*below)
        return out[n]
    for n in sorted(schemas):
        visit(n, ())
    return out


def arrows(schemas: Mapping[str, Schema]) -> list[tuple[str, str]]:
    """`(a, b)` where `a` builds on `b`, without those that follow from others: `joints` names `graph` too, but it also
    builds on `frames`, which does."""
    needs = _needs(schemas)
    return [(a, b) for a in sorted(schemas) for b in sorted(needs[a]) if not any(b in needs[c] for c in needs[a])]


def levels(schemas: Mapping[str, Schema]) -> dict[str, int]:
    """How far each schema is from the ground: the longest way down to one that builds on nothing."""
    needs, out = _needs(schemas), {}
    for n in sorted(schemas, key=lambda n: (len(needs[n]), n)):
        out[n] = 1 + max((out[b] for b in needs[n]), default=-1)
    return out


def arrange(schemas: Mapping[str, Schema]) -> tuple[dict, dict]:
    """Where each box goes, and the points each arrow passes through on its way, as `(column, y)`.

    A schema's column is its level (`levels`). An arrow over several columns gets a place of
    its own in each between, so that it goes round the boxes there.
    """
    drawn, column = arrows(schemas), levels(schemas)
    columns: list[list] = [[] for _ in range(max(column.values(), default=-1) + 1)]
    for n in sorted(schemas):
        columns[column[n]].append(n)
    beside: dict = {n: ([], []) for n in schemas}  # its neighbours in the column before, and in the one after
    way = {}
    for a, b in drawn:
        way[a, b] = [(a, b, c) for c in range(column[b] + 1, column[a])]
        for p in way[a, b]:
            columns[p[2]].append(p)
            beside[p] = ([], [])
        steps = [b, *way[a, b], a]
        for lower, upper in zip(steps, steps[1:]):
            beside[lower][1].append(upper)
            beside[upper][0].append(lower)

    def crossings() -> int:
        at = {n: i for c in columns for i, n in enumerate(c)}
        ends = [[(at[n], at[u]) for n in c for u in beside[n][1]] for c in columns]
        return sum((a[0] - b[0]) * (a[1] - b[1]) < 0 for e in ends for i, a in enumerate(e) for b in e[:i])

    best = (crossings(), [list(c) for c in columns])
    for turn in range(12):  # order each column by where its neighbours are, from one side and then the other
        side = turn % 2
        for c in columns if side == 0 else reversed(columns):
            at = {n: i for c2 in columns for i, n in enumerate(c2)}
            c.sort(key=lambda n: sum(at[m] for m in beside[n][side]) / len(beside[n][side]) if beside[n][side] else at[n])
        best = min(best, (crossings(), [list(c) for c in columns]), key=lambda b: b[0])
    columns = best[1]

    step = HEIGHT + GAP
    y = {n: (i - (len(c) - 1) / 2) * step for c in columns for i, n in enumerate(c)}
    for _ in range(40):  # pull each box towards its neighbours, in that order and no closer than a step
        for c in columns:
            want = [sum(y[m] for m in near) / len(near) if (near := beside[n][0] + beside[n][1]) else y[n] for n in c]
            got: list[float] = []
            for w in want:
                got.append(max(w, got[-1] + step) if got else w)
            off = sum(w - g for w, g in zip(want, got)) / len(c)
            y.update((n, g + off) for n, g in zip(c, got))
    top = min(y.values(), default=0)
    spot = {n: (i, round(y[n] - top) + EDGE + HEIGHT // 2) for i, c in enumerate(columns) for n in c}
    return {n: spot[n] for n in sorted(schemas)}, {e: [spot[p] for p in reversed(ps)] for e, ps in way.items()}


# --- the picture -----------------------------------------------------------------------------------------------------
def _picture(schemas: Mapping[str, Schema], own: Iterable[str]) -> list[str]:
    needs, (at, bends) = _needs(schemas), arrange(schemas)
    width = round(max(map(len, schemas), default=0) * LETTER) + 20
    wide = max((x for x, _ in at.values()), default=0) * (width + BETWEEN) + width + 2 * EDGE
    high = max((y for _, y in at.values()), default=0) + HEIGHT // 2 + EDGE

    def left(column: int) -> int:
        return EDGE + column * (width + BETWEEN)

    out = [f'<svg class="sm-picture" viewBox="0 0 {wide} {high}" width="{wide}" role="group" aria-label="The schemas, and what each builds on">']
    for (a, b), points in bends.items():
        x, y = left(at[a][0]), at[a][1]
        d = f"M{x} {y}"
        for column, py in [*points, at[b]]:
            right = left(column) + width
            d += f"C{x - BETWEEN // 2} {y} {right + BETWEEN // 2} {py} {right} {py}"
            x, y = left(column), py
            if (column, py) != at[b]:
                d += f"H{x}"
        x = left(at[b][0]) + width
        out.append(f'<path class="sm-arrow" data-from="{a}" data-to="{b}" fill="none" stroke="currentColor" d="{d}M{x + 7} {y - 4}L{x} {y}L{x + 7} {y + 4}"/>')
    for n, (column, y) in at.items():
        out.append(f'<g class="sm-box{" own" if n in own else ""}" data-schema="{n}" data-needs="{" ".join(sorted(needs[n]))}" '
                   f'role="button" tabindex="0" aria-pressed="false" aria-label="{n}">'
                   f'<title>{escape(schemas[n].raw.get("description", n))}</title>'
                   f'<rect x="{left(column)}" y="{y - HEIGHT // 2}" width="{width}" height="{HEIGHT}" rx="6" fill="none" stroke="currentColor"/>'
                   f'<text x="{left(column) + width // 2}" y="{y}" text-anchor="middle" dominant-baseline="central" fill="currentColor">{n}</text></g>')
    return [*out, "</svg>"]


# --- single fields ---------------------------------------------------------------------------------------------------
def points_at(s: Schema) -> dict[tuple[str, str], list[tuple[str, str, str]]]:
    """Each field, as `(section, field)` → what its type names in other schemas, as `(what, schema, name)`.

    `what` is "value" (a value type), "item" (a named part, such as a joint) or "section" (a part of the file). A value type
    of the schema's own is looked into: a drive is a class, and its entry `joint` names an item of `joints`.
    """
    def named(t: Type, inside: tuple):
        for inner in (t.of, t.key):
            if inner:
                yield from named(inner, inside)
        if t.kind == "value" and t.owner == s.name:
            if t.name not in inside:
                held = s.value_types[t.name]
                for spec in held["class"].values() if "class" in held else (held["is"],):
                    yield from named(spec.type, (*inside, t.name))
        elif t.owner and t.owner != s.name:
            yield {"value": "value", "item": "item", "pick": "item"}.get(t.kind, "section"), t.owner, t.name
    return {(sec, f): sorted(set(named(spec.type, ()))) for sec, fs in s.on.items() for f, spec in fs.items()}


def _rows(s: Schema) -> dict[tuple[str, str], tuple[str, str, list]]:
    """A line for each field, `(field, where it sits)` → what it is, the items it names, and what it points at. One that is
    the same on several parts of the file (`stops`, on edge types and on node types) is one line."""
    same: dict = {}
    for (sec, f), to in points_at(s).items():
        spec = s.on[sec][f]
        same.setdefault((f, spec.raw["type"], spec.names, *to), []).append(sec)
    return {(f, "on " + ", ".join(map(_said, secs))): (s.on[secs[0]][f].raw.get("description", ""), names, to)
            for (f, _, names, *to), secs in same.items()}


def _joined(a: Schema, b: Schema) -> list[tuple]:
    """Each line of `a` with the line of `b` it points at. An item is the field that names it, and the rest, which no field
    of `b` stands for, gets a line of its own."""
    out = []
    for line, (_, _, to) in _rows(a).items():
        for what, owner, name in to:
            if owner == b.name:
                if what == "item":
                    ends = [o for o, (_, names, _) in _rows(b).items() if names == name] or [(name, "item")]
                else:
                    ends = [(name, "value type") if what == "value" else (_said(name), "part of the file")]
                out += [(line, end) for end in ends]
    return out


def _fields(s: Schema, schemas: Mapping[str, Schema]) -> list[str]:
    """The fields of one schema, with what they point at in others on the left and what points at them on the right."""
    down = {n: pairs for n in sorted(schemas) if n != s.name and (pairs := _joined(s, schemas[n]))}
    up = {n: pairs for n in sorted(schemas) if n != s.name and (pairs := _joined(schemas[n], s))}
    lines = list(_rows(s))
    lines += sorted({end for pairs in up.values() for _, end in pairs} - set(lines), key=lambda e: (e[1], e[0]))

    def side(groups: Mapping[str, list], far: int) -> list[tuple[str, list]]:
        """The boxes of one side, each level with what it is joined to as far as can be, and their lines in the same way."""
        out = []
        for n, pairs in groups.items():
            near: dict = {}
            for pair in pairs:
                near.setdefault(pair[far], []).append(lines.index(pair[1 - far]))
            out.append((sum(map(sum, near.values())) / len(pairs), n, sorted(near, key=lambda e: (sum(near[e]) / len(near[e]), e))))
        return [(n, held) for _, n, held in sorted(out)]

    columns = [c for c in (("needs", side(down, 1)), ("picked", [(s.name, lines)]), ("needed", side(up, 0))) if c[1]]
    tall = {k: sum((len(held) + 1) * ROW + GAP for _, held in boxes) - GAP for k, boxes in columns}
    high, x, out, spot = max(tall.values()) + 2 * EDGE, EDGE, [], {}
    for k, boxes in columns:
        width = round(max(len(n) * LETTER for n, _ in boxes) + 20)
        width = max([width, *(round(len(f) * LETTER + len(at) * SMALL) + 28 for _, held in boxes for f, at in held)])
        y = (high - tall[k]) // 2
        for n, held in boxes:
            pick = f' data-pick="{n}" role="button" tabindex="0" aria-label="{n}"' if k != "picked" else ""
            out += [f'<g class="sm-fields {k}"><rect x="{x}" y="{y}" width="{width}" height="{(len(held) + 1) * ROW}" rx="6" fill="none" stroke="currentColor"/>',
                    f'<g class="sm-name"{pick}><rect x="{x}" y="{y}" width="{width}" height="{ROW}" rx="6" fill="none"/>'
                    f'<text x="{x + 10}" y="{y + ROW // 2}" dominant-baseline="central" fill="currentColor">{n}</text></g>']
            spoken = {line: said for line, (said, _, _) in _rows(schemas[n]).items()}
            for f, at in held:
                y += ROW
                spot[k, n, (f, at)] = x, x + width, y + ROW // 2
                out.append(f'<g><title>{escape(spoken.get((f, at)) or f)}</title><text x="{x + 10}" y="{y + ROW // 2}" dominant-baseline="central" '
                           f'fill="currentColor">{escape(f)}<tspan class="sm-where" dx="8">{escape(at)}</tspan></text></g>')
            y += ROW + GAP
            out.append("</g>")
        x += width + ACROSS
    ends = [("needs", ("picked", s.name, a), ("needs", n, b)) for n, pairs in down.items() for a, b in pairs]
    ends += [("needed", ("needed", n, a), ("picked", s.name, b)) for n, pairs in up.items() for a, b in pairs]
    for k, a, b in ends:
        (x1, _, y1), (_, x2, y2) = spot[a], spot[b]
        out.append(f'<path class="sm-link {k}" fill="none" stroke="currentColor" d="M{x1} {y1}C{x1 - ACROSS // 2} {y1} {x2 + ACROSS // 2} {y2} {x2} {y2}'
                   f'M{x2 + 7} {y2 - 4}L{x2} {y2}L{x2 + 7} {y2 + 4}"/>')
    wide = x - ACROSS + EDGE

    def sits(a: Schema, b: Schema) -> bool:
        return any(a.owner_of.get(sec) == b.name for sec in a.on)
    said = []
    for text, names in (
            ("It builds on these, and no field of its own points at them:", [n for n in s.builds_on if n not in down and not sits(s, schemas[n])]),
            ("These put fields on its parts of the file:", [n for n, o in schemas.items() if n != s.name and sits(o, s)]),
            ("These build on it, and no field of theirs points at it:", [n for n, o in schemas.items() if s.name in o.builds_on and n not in up and not sits(o, s)])):
        if names:
            said.append(f"<p>{text} {_picks(names)}</p>")
    return ['<div class="sm-single"><div class="sm-scroll">',
            f'<svg class="sm-links" data-fields="{s.name}" viewBox="0 0 {wide} {high}" width="{wide}" style="min-width:{min(wide, 620)}px" role="group" aria-label="The fields of {s.name}, and those they are joined to">',
            *out, "</svg>", "</div>", "<p>The small text says where in the file a field is written.</p>", *said, "</div>"]


# --- the words -------------------------------------------------------------------------------------------------------
def _said(section: str) -> str:
    return section.replace("_", " ")


@dataclass(frozen=True)
class About:
    """What a schema's definition says beside its fields, and what others say of it."""
    needed_by: list[str]  # the schemas that name it in `builds_on`
    sets: list[str]  # the named sets that hold it, each with its version
    rules: list[tuple[str, str, str]]  # the part of the file, the function, and what that says of itself
    functions: list[tuple[str, str, str]]  # what expressions may call: the name, its parameters, and what it says of itself
    checks: list[tuple[str, str]]  # a value type with a `check`, and what that says of itself


def _sets(schemas: Mapping[str, Schema]) -> dict[str, Iterable[str]]:
    """Each named set of which all schemas are here, by name and version."""
    return {f"{n} {v}": held for n, vs in named_sets().items() for v, held in vs.items() if set(held) <= set(schemas)}


def about(s: Schema, schemas: Mapping[str, Schema]) -> About:
    """What to say of a schema, for its card and for its page in the wiki."""
    defined = {f.name: f for f in ast.parse(s.source.source if s.source else b"").body if isinstance(f, ast.FunctionDef)}
    docs = {n: ast.get_docstring(f) or "" for n, f in defined.items()}

    def called(f: str) -> str:
        first, comma, rest = ast.unparse(defined[f].args).partition(", ")  # the first is the element it is called on
        return rest if comma else ""
    return About([n for n, o in schemas.items() if s.name in o.builds_on], [n for n, held in _sets(schemas).items() if s.name in held],
                 [(t, f, docs[f]) for t, f, _ in s.rules], [(f, called(f), docs[f]) for f in s.functions],
                 [(t, docs[d["check"]]) for t, d in s.value_types.items() if "check" in d])


def _targets(schemas: Mapping[str, Schema]) -> list[str]:
    """The parts of a file that a schema here puts a field on: the space, each kind's types and instances, the robot."""
    sections = [s for n in sorted(schemas) for s in schemas[n].sections]
    return [t for t in ("space", *sections, "robot") if any(s.on.get(t) for s in schemas.values())]


def _about(spec: dict) -> str:
    """A field in one phrase."""
    out = f"<code>{escape(spec['type'])}</code>"
    if "unit" in spec:
        out += f" in {escape(spec['unit'])}"
    if "derive" in spec:
        out += ", worked out"
    return f"({out})" + (f": {escape(spec['description'])}" if "description" in spec else "")


def _first(doc: str) -> str:
    """The first line of what a function says of itself, after a colon."""
    line = doc.partition("\n")[0]
    return f": {escape(line)}" if line else ""


def _items(title: str, items: Iterable[str]) -> list[str]:
    items = list(items)
    return [f"<dt>{title}</dt>", *(f"<dd>{i}</dd>" for i in items)] if items else []


def _picks(names: Iterable[str]) -> str:
    return " ".join(f'<button type="button" data-pick="{n}">{n}</button>' for n in sorted(names))


def _card(s: Schema, schemas: Mapping[str, Schema], link: str) -> list[str]:
    a = about(s, schemas)
    types = []
    for n, d in s.raw.get("value_types", {}).items():
        holds = ", ".join(f"<code>{escape(e)}</code>" for e in d["class"]) if "class" in d else f"<code>{escape(d['is'])}</code>"
        types.append(f"<code>{escape(n)}</code> ({holds})" + (f": {escape(d['description'])}" if "description" in d else ""))
    return [
        f'<section class="sm-card" data-card="{s.name}">',
        f'<p><strong>{s.name}</strong> {s.raw["version"]}' + (f' · <a href="{escape(link)}">its page</a>' if link else "")
        + f'<br>{escape(s.raw.get("description", ""))}</p>',
        *_fields(s, schemas),
        "<dl>",
        *_items("Builds on", [_picks(s.builds_on)] if s.builds_on else []),
        *_items("Needed by", [_picks(a.needed_by)] if a.needed_by else []),
        *_items("In the sets", [", ".join(a.sets)] if a.sets else []),
        *_items("Declares", [f"{_said(k)}: " + " and ".join(_said(v[w]) for w in ("types", "instances") if w in v) for k, v in s.kinds.items()]),
        *(line for t, fs in s.on.items() for line in _items(f"On {_said(t)}", [f"<code>{escape(f)}</code> {_about(spec.raw)}" for f, spec in fs.items()])),
        *_items("Value types", types),
        *_items("Changes", [f"every <code>{escape(t)}</code>" for t in s.raw.get("changes", {})]),
        *_items("Rules", [f"on {_said(t)}, <code>{escape(f)}</code>{_first(doc)}" for t, f, doc in a.rules]),
        *_items("Functions", [f"<code>{s.name}.{escape(f)}</code>{_first(doc)}" for f, _, doc in a.functions]),
        "</dl>", "</section>"]


def _table(schemas: Mapping[str, Schema], order: Iterable[str]) -> list[str]:
    targets = _targets(schemas)
    out = ['<div class="sm-scroll"><table>', "<thead><tr><th>Schema</th>" + "".join(f"<th>{_said(t)}</th>" for t in targets) + "</tr></thead>", "<tbody>"]
    for n in order:
        cells = (", ".join(f'<code title="{escape(spec.raw.get("description", ""))}">{escape(f)}</code>'
                           for f, spec in schemas[n].on.get(t, {}).items()) for t in targets)
        out.append(f'<tr data-row="{n}"><th>{n}</th>' + "".join(f"<td>{c}</td>" for c in cells) + "</tr>")
    return [*out, "</tbody>", "</table></div>"]


def draw(schemas: Mapping[str, Schema], groups: Mapping[str, Iterable[str]] = {}, links: Mapping[str, str] = {},
         own: Iterable[str] = ()) -> str:
    """The map as HTML: buttons, the picture, a card for each schema, and a table of what each adds to what.

    - `schemas`: by name, with all that they build on.
    - `groups`: more buttons, each with the schemas it lights up. The named sets have one each when all they hold is here.
    - `links`: a schema's name → the address of a page about it.
    - `own`: those to mark as not coming with `cdrf`.
    """
    sets = _sets(schemas)
    adds = {_said(t): [n for n, s in schemas.items() if s.on.get(t)] for t in _targets(schemas)}
    at, _ = arrange(schemas)
    order = sorted(schemas, key=lambda n: at[n])
    out = ['<div class="schema-map">']
    for title, buttons in (("Show", groups), ("Set", sets), ("Adds fields to", adds)):
        if buttons:
            out.append(f'<p class="sm-buttons">{title}: ' + " ".join(
                f'<button type="button" data-show="{" ".join(sorted(held))}" aria-pressed="false">{escape(name)}</button>' for name, held in buttons.items()) + "</p>")
    out += ['<div class="sm-scroll">', *_picture(schemas, set(own)), "</div>",
            '<p class="sm-key"><em>Click a schema to see what it needs and what needs it.</em> <span class="needs">what it needs</span> <span class="picked">picked</span> <span class="needed">what needs it</span>'
            ' <button type="button" class="sm-tick" role="checkbox" aria-checked="false">Show fields</button>'
            + (' <span class="own">not part of cdrf</span>' if own else "") + "</p>"]
    for n in order:
        out += _card(schemas[n], schemas, links.get(n, ""))
    return "\n".join([*out, *_table(schemas, order), "</div>"])


# --- a page of its own -----------------------------------------------------------------------------------------------
def page(title: str, body: str) -> str:
    """A whole HTML page that needs no other file."""
    css, js = ((HERE / f"schema_map.{x}").read_text(encoding="utf-8") for x in ("css", "js"))
    return ('<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width">\n'
            f"<title>{escape(title)}</title>\n<style>\n{css}</style>\n</head>\n<body class=\"schema-map-page\">\n<h1>{escape(title)}</h1>\n"
            "<p>An arrow points at what a schema builds on. Click a schema to see what it needs and what needs it; click it again "
            f"to see all of them.</p>\n{body}\n<script>\n{js}</script>\n</body>\n</html>\n")


def _brought(path: Path) -> tuple[dict[str, Schema], list[str]]:
    """The schemas a file holds or names, and those it uses when it is a `.cdrf` file."""
    data = loads(path.read_bytes())
    if not isinstance(data, dict):
        raise ValueError(f"{path}: expected an object")
    if "space" not in data and "robots" not in data:
        s = schema_from_file(path)
        if s.name in standard_schemas():
            raise SchemaError(f"{path}: a schema called '{s.name}' comes with cdrf")
        return {s.name: s}, []
    space = data.get("space")
    if not isinstance(space, dict):
        raise ValueError(f"{path} holds no space, and its schemas are named there")
    reading = choose(space.get("schemas", {}), data.get("schemas", {}), None, (), lambda p: schema_from_file(path.parent / p))
    return reading.known, list(reading.used)


def main(argv=None) -> int:
    """Write the page and return the exit code: 1 for a file that can't be drawn.

    - `argv`: arguments without the program name; `None` reads `sys.argv`.
    """
    parser = argparse.ArgumentParser(prog="python -m cdrf.schema_map", description="Draw how schemas fit together, as an HTML page.")
    parser.add_argument("files", nargs="*", type=Path, metavar="FILE", help="a .cdrf file, or a schema's JSON file, to draw beside the schemas of cdrf")
    parser.add_argument("-o", "--output", type=Path, default=Path("schema_map.html"), help="default: schema_map.html")
    args = parser.parse_args(argv)
    try:
        schemas, groups = dict(standard_schemas()), {}
        for path in args.files:
            brought, used = _brought(path)
            for n, s in brought.items():
                if n in schemas and schemas[n].raw != s.raw:
                    raise SchemaError(f"{path}: there is another schema called '{n}'")
                schemas[n] = s
            if used:
                groups[path.name] = used
        body = draw(schemas, groups, own=set(schemas) - set(standard_schemas()))
        args.output.write_text(page("Schema map", body), encoding="utf-8")
    except (ValueError, OSError) as e:
        print(f"schema_map: error: {e}", file=sys.stderr)
        return 1
    print(args.output)
    return 0


if __name__ == "__main__":
    sys.exit(main())
