"""`cdrf`: check, hash, convert and summarise `.cdrf` files.

    cdrf check F      every problem, one per line; exit 1 if any, 3 if a robot was not finished
    cdrf hash F       the space hash, and whether each robot names it; a partial hash when a schema is not known here
    cdrf files F      write the present hash of every file the space uses into its table
    cdrf inspect F    a plain-text summary
    cdrf convert F --to mjcf [-o OUT] [--robot NAME] [--strict]
                      one robot as a simulator's file, with its meshes and its sidecar
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from importlib import import_module
from pathlib import Path

from .core import Model
from .files import partial_hash, read, space_hash, update_files
from .problems import Missing, NeedsRobot, NotFinished, Unavailable, ValidationError

EXTENSIONS = {"mjcf": ".xml"}  # target, a module of `cdrf.convert` → what its file is called
EXIT_CODES = {  # what `main` returns; the wiki's page lists them
    0: "it worked, and there is nothing wrong",
    1: "a problem in the file, a file that can't be read, or a robot that names another hash",
    2: "the command was not written right",
    3: "a robot, or the space, was not finished: it hit a limit",
}


def _check(args) -> int:
    notes, problems, stops = [], [], []
    try:
        notes = read(args.file).notes
    except ValidationError as e:
        problems = e.problems
    except NotFinished as e:
        problems, stops = e.problems, e.stops
    for p in [*problems, *stops]:
        print(p)
    for n in notes:
        print(f"note: {n}")
    return 3 if stops else int(bool(problems))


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


def _convert(args) -> int:
    m = read(args.file)
    if not m.robots:
        raise ValueError(f"{args.file} holds only a space; convert needs a robot")
    if args.robot is None and len(m.robots) > 1:
        raise ValueError(f"{args.file} holds {len(m.robots)} robots; name one with --robot ({', '.join(m.robots)})")
    if args.robot is not None and args.robot not in m.robots:
        raise ValueError(f"{args.file} holds no robot {args.robot!r} (there is {', '.join(m.robots)})")
    target = import_module(f"cdrf.convert.{args.to}")
    out = args.output or args.file.with_suffix(EXTENSIONS[args.to])
    made = target.convert(m.robots[args.robot or next(iter(m.robots))], strict=args.strict)
    inputs = [args.file, *(args.file.parent / p for p in m.raw["space"].get("files", {}))]
    for path in (out, Path(f"{out}.json")):
        if path.exists() and any(i.exists() and path.samefile(i) for i in inputs):
            raise ValueError(f"{path} is a file that the robot is read from; choose another output with -o")
    target.save(made, out)
    for n in m.notes:
        print(f"note: {n}")
    counts = Counter(e["action"] for e in made.sidecar["report"])
    print(f"{out} ({out}.json reports {', '.join(f'{n} {a}' for a, n in sorted(counts.items())) or 'nothing'})")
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


def parser() -> argparse.ArgumentParser:
    """The command line: each command, with what it takes."""
    top = argparse.ArgumentParser(prog="cdrf", description="Check, hash, convert and summarise CDRF files.")
    sub = top.add_subparsers(dest="command", required=True)
    for name, run, text in (("check", _check, "list every problem; exit 1 if any, 3 if a robot was not finished"),
                            ("hash", _hash, "print the space hash; exit 1 if a robot names another"),
                            ("files", _files, "update the hashes in the space's files table"),
                            ("inspect", _inspect, "print a summary"),
                            ("convert", _convert, "write one robot as a simulator's file, with its meshes and its sidecar")):
        p = sub.add_parser(name, help=text, description=text)
        p.add_argument("file", type=Path, help="a .cdrf file")
        p.set_defaults(run=run)
        if run is _convert:
            p.add_argument("--to", required=True, choices=list(EXTENSIONS), help="the simulator's format")
            p.add_argument("-o", "--output", type=Path, help="default: the input with the target's extension")
            p.add_argument("--robot", help="the robot to convert; default: the file's only one")
            p.add_argument("--strict", action="store_true", help="refuse to emulate or drop anything")
    return top


def main(argv=None) -> int:
    """Run one command and return its exit code: 1 for a problem, 2 for bad usage, 3 when a limit or a cancel left something unfinished.

    - `argv`: arguments without the program name; `None` reads `sys.argv`.
    """
    args = parser().parse_args(argv)
    try:
        return args.run(args)
    except NotFinished as e:
        print(f"cdrf: {e}", file=sys.stderr)
        return 3
    except (ValueError, OSError) as e:
        print(f"cdrf: error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
