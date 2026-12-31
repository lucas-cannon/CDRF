"""`cdrf`: check, hash and summarise `.cdrf` files.

    cdrf check F      every problem, one per line; exit 1 if any
    cdrf hash F       the space hash, and whether each robot names it; a partial hash when a schema is not known here
    cdrf files F      write the present hash of every file the space uses into its table
    cdrf inspect F    a plain-text summary
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .core import Model
from .files import partial_hash, read, space_hash, update_files
from .problems import Missing, NeedsRobot, Unavailable, ValidationError


def _check(args) -> int:
    try:
        notes, problems = read(args.file).notes, []
    except ValidationError as e:
        notes, problems = [], e.problems
    for p in problems:
        print(p)
    for n in notes:
        print(f"note: {n}")
    return int(bool(problems))


def _hash(args) -> int:
    raw = json.loads(args.file.read_text(encoding="utf-8"))
    if "space" not in raw:
        raise ValueError(f"{args.file} holds no space")
    base = args.file.resolve().parent
    if partial := partial_hash(raw["space"], base=base):
        print(partial)
        for name in raw.get("robots") or {}:
            print(f"robot {name}: not checked")
        return 0
    h = space_hash(raw["space"], base=base)
    print(h)
    bad = 0
    for name, g in (raw.get("robots") or {}).items():
        named = (g.get("space") or {}).get("hash")
        print(f"robot {name}: " + ("matches" if named == h else f"names {named}, which does not match"))
        bad |= named != h
    return int(bad)


def _files(args) -> int:
    changed = update_files(args.file)
    for path in changed:
        print(f"{path}: updated")
    print("the space's hash is now another: see `cdrf hash`" if changed else "every hash is up to date")
    return 0


def _inspect(args) -> int:
    m = read(args.file)
    print(f"space {m.space.id} {m.partial_hash or m.space_hash}")
    print("schemas: " + ", ".join(f"{s.name} {'.'.join(map(str, s.version))}" for s in m.schemas.values()))
    for n in m.notes:
        print(f"note: {n}")
    for p, d in m.space.raw.get("parameters", {}).items():
        print(f"parameter {p}: {_knob(d)}")
    for section in m.types:
        for t in m.space.elements(section):
            print(f"{section} {t.id}")
            for f, d in t.raw.get("features", {}).items():
                print(f"  {f}: {_knob(d)}")
            _values(m, t)
    for name, r in m.robots.items():
        print(f"robot {name}: " + ", ".join(f"{len(r.elements(s))} {s}" for s in m.types_of))
        _values(m, r)
        for section in m.types_of:
            for e in r.elements(section):
                knobs = ", ".join(f"{f}={e.feature(f)}" for f in e.type.raw.get("features", {}))
                print(f"{section} {e.id}: {e.type.id}" + (f" ({knobs})" if knobs else ""))
                _values(m, e)
    return 0


def _values(m: Model, e) -> None:
    for s in m.schemas.values():
        for f in s.on.get(e.section, {}):
            try:
                print(f"  {s.name}.{f} = {json.dumps(e.field(f'{s.name}.{f}'), ensure_ascii=False)}")
            except Missing:
                pass
            except (NeedsRobot, Unavailable) as why:
                print(f"  {s.name}.{f}: {why}")
        for f in e.raw.get(s.name, {}) if e.type else ():  # what an instance sets of its type's
            if f not in s.on.get(e.section, {}):
                print(f"  {s.name}.{f} = {json.dumps(e.field(f'{s.name}.{f}'), ensure_ascii=False)}")


def _knob(d: dict) -> str:
    """A feature or parameter in one phrase: type, range or values, default."""
    parts = [d["type"]]
    if "min" in d or "max" in d:
        parts.append(f"[{d.get('min', '-inf')}, {d.get('max', 'inf')}]")
    if "values" in d:
        parts.append("{" + ", ".join(map(str, d["values"])) + "}")
    return " ".join([*parts, f"default {d['default']}"])


def main(argv=None) -> int:
    """Run one command and return its exit code: 1 for a problem, 2 for bad usage.

    - `argv`: arguments without the program name; `None` reads `sys.argv`.
    """
    parser = argparse.ArgumentParser(prog="cdrf", description="Check, hash and summarise CDRF files.")
    sub = parser.add_subparsers(dest="command", required=True)
    for name, run, text in (("check", _check, "list every problem; exit 1 if any"),
                            ("hash", _hash, "print the space hash; exit 1 if a robot names another"),
                            ("files", _files, "update the hashes in the space's files table"),
                            ("inspect", _inspect, "print a summary")):
        p = sub.add_parser(name, help=text, description=text)
        p.add_argument("file", type=Path, help="a .cdrf file")
        p.set_defaults(run=run)
    args = parser.parse_args(argv)
    try:
        return args.run(args)
    except (ValueError, OSError) as e:
        print(f"cdrf: error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
