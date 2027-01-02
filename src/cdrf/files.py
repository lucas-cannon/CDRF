"""Read `.cdrf` files (SPEC §2), check them, and keep the table of the files a space uses (§4.2)."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path, PurePosixPath
from typing import Iterable, Optional, Union

from . import hashing
from .core import HASH, Model
from .problems import NotFinished, Problem, ValidationError, loads, pointer, table, unusable
from .schemas import Reading, Schema, choose, file_schema
from .settings import Settings, Watch

VERSION = "5.0"
"""The version of the format that this package reads and writes."""
_META = {"description", "authors", "license", "url"}


def _json(source: Union[str, Path, dict], base: Optional[Path]) -> tuple[dict, Optional[Path]]:
    if isinstance(source, dict):
        return source, base
    if isinstance(source, Path) or not source.lstrip().startswith("{"):
        path = Path(source)
        source, base = path.read_bytes(), path.resolve().parent
    try:
        return loads(source), base
    except ValueError as e:
        raise ValidationError([Problem("", f"not JSON: {e}")]) from e


def _outer(data) -> None:
    """The file's own entries. What is inside the space and the robots is the core's to check."""
    if not isinstance(data, dict):
        raise ValidationError([Problem("", "expected an object")])
    if bad := unusable(data):
        raise ValidationError(bad)
    if data.get("cdrf") != VERSION:
        raise ValidationError([Problem("/cdrf", f"expected CDRF {VERSION}, got {data.get('cdrf')!r}")])
    problems = [Problem("", f"unknown entry '{k}'") for k in data if k not in ("cdrf", "meta", "schemas", "space", "robots")]
    for k in ("meta", "schemas", "space", "robots"):
        if k in data and not isinstance(data[k], dict):
            problems.append(Problem(pointer(k), "expected an object"))
        elif k == "meta":
            problems += [Problem("/meta", f"unknown entry '{m}'") for m in data.get(k, {}) if m not in _META]
    if not problems:
        for k in ("schemas", "files"):
            if not isinstance(data.get("space", {}).get(k, {}), dict):
                problems.append(Problem(pointer("space", k), "expected an object"))
    if "space" not in data and not data.get("robots"):
        problems.append(Problem("", "holds neither a space nor a robot"))
    if problems:
        raise ValidationError(problems)


def _table(space: dict, base: Optional[Path], watch: Optional[Watch] = None) -> tuple[dict[str, bytes], list[str]]:
    """The contents of a space's files, by path, each with the hash the table gives; and what could not be checked."""
    listed, out, problems = space.get("files", {}), {}, []
    for path, given in listed.items():
        at = "/space" + pointer("files", path)
        parts = PurePosixPath(path)
        if parts.is_absolute() or ".." in parts.parts or "\\" in path:
            problems.append(Problem(at, "a path is relative to the file, inside its folder, and written with '/'"))
        elif not isinstance(given, str) or not HASH.fullmatch(given):
            problems.append(Problem(at, "expected sha256: and 64 hex digits"))
        elif base is not None:
            try:
                out[path] = (base / path).read_bytes()
            except OSError as e:
                problems.append(Problem(at, f"cannot be read: {e.strerror}"))
                continue
            if (got := _sha(out[path])) != given:
                problems.append(Problem(at, f"hashes to {got}, not {given} (`cdrf files` updates the table)"))
            if watch is not None:
                try:
                    watch.check()
                except NotFinished as e:
                    raise NotFinished(e.stops, problems) from None
    if problems:
        raise ValidationError(problems)
    return out, ["the space's files were not checked: the JSON was given without a folder"] if listed and base is None else []


def _sha(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def _reading(space: dict, beside: dict, base, schemas, extra, watch: Optional[Watch] = None) -> Reading:
    contents, notes = _table(space, base, watch)
    reading = choose(space.get("schemas", {}), beside, schemas, extra, lambda path: file_schema(path, contents))
    reading.notes[:0] = notes
    reading.files = None if notes else contents
    return reading


def read(source: Union[str, Path, dict], schemas: Optional[Iterable[str]] = None, extra: Iterable[Schema] = (),
         base: Optional[Path] = None, settings: Optional[Settings] = None) -> Model:
    """Read a CDRF file and check everything in it that can be checked.

    - `source`: a path, JSON text, or parsed JSON.
    - `schemas`: the set to read it against, as names; every required schema of the file must be in it. `None` takes
      every schema there is a definition of.
    - `extra`: definitions besides the standard ones and those in the space's files table.
    - `base`: the folder the space's files are in, when `source` is not a path.
    - `settings`: its limits, and how it is read. `None` takes every default.

    Raises `ValidationError` with every problem found, and `NotFinished` when the space or any robot hit a limit or was
    cancelled. One robot that runs out does not stop the others; a cancel stops them all.
    """
    settings = settings or Settings()
    watch = Watch(settings.check_limits, settings.check_limits.seconds_to_load, "/space", on_step=settings.diagnostics.on_step)
    watch.enter(("file", "", "the space's files", ""))
    try:
        data, base = _json(source, base)
        _outer(data)
        watch.check()
        if "space" not in data:
            space, base = _space_elsewhere(data["robots"], base)
            data = {**data, "space": space}
        reading = _reading(data["space"], data.get("schemas", {}), base, schemas, tuple(extra), watch)
        return Model(data, reading, settings, watch)
    finally:
        watch.leave()


def _space_elsewhere(robots: dict, base: Optional[Path]) -> tuple[dict, Path]:
    """The space that the robots of a file without one name by path, and its folder."""
    paths = [table(table(g).get("space")).get("path") for g in robots.values()]
    path = paths[0]
    if not isinstance(path, str) or any(p != path for p in paths):
        raise ValidationError([Problem("/robots", "the file has no space, so every robot must name the same one by 'path'")])
    try:
        data, found = _json((base or Path.cwd()) / path, None)
    except OSError as e:
        raise ValidationError([Problem("/robots", f"the space at {path} cannot be read: {e.strerror}")]) from e
    _outer(data)
    if "space" not in data:
        raise ValidationError([Problem("/robots", f"{path} holds no space")])
    return data["space"], found


def check(source, **options) -> list[Problem]:
    """Every problem in a file; `[]` when it is valid. `options` are `read`'s. Raises `NotFinished`, as `read` does: there is
    no telling then whether that is all."""
    try:
        read(source, **options)
    except ValidationError as e:
        return e.problems
    return []


def space_hash(space: dict, extra: Iterable[Schema] = (), base: Optional[Path] = None) -> str:
    """The hash of a space given as JSON (§12), before any robot names it."""
    _outer({"cdrf": VERSION, "space": space})
    return hashing.space_hash(space, _reading(space, {}, base, None, tuple(extra)))


def partial_hash(space: dict, extra: Iterable[Schema] = (), base: Optional[Path] = None) -> Optional[hashing.PartialHash]:
    """The hash of the part of a space there are definitions for, when `space_hash` can't be worked out; else `None`."""
    _outer({"cdrf": VERSION, "space": space})
    return hashing.partial_hash(space, _reading(space, {}, base, None, tuple(extra)))


def update_files(path: Union[str, Path]) -> list[str]:
    """Write the present hash of every file in the table of the space at `path`; returns the paths whose hash changed.
    The rest of the text is left as it is."""
    path = Path(path)
    text = path.read_text(encoding="utf-8")
    listed = table(table(table(loads(text)).get("space")).get("files"))
    changed = []
    for name, given in listed.items():
        now = _sha((path.parent / name).read_bytes())
        if now != given:
            entry = re.compile(re.escape(json.dumps(name, ensure_ascii=False)) + r"(\s*:\s*)" + re.escape(json.dumps(given)))
            text, n = entry.subn(lambda m: json.dumps(name, ensure_ascii=False) + m[1] + json.dumps(now), text)
            if n != 1:
                raise ValueError(f"cannot find the entry of {name} in {path}")
            changed.append(name)
    if changed:
        path.write_text(text, encoding="utf-8")
    return changed


def write(data: dict) -> str:
    """A file's JSON as text: two-space indent, lists of plain values on one line."""
    return _dump(data, 0) + "\n"


def _dump(v, indent: int) -> str:
    if not v or not isinstance(v, (dict, list)) or (
            isinstance(v, list) and not any(isinstance(i, (dict, list)) for i in v)):
        return json.dumps(v, ensure_ascii=False)
    pad, inner = " " * indent, " " * (indent + 2)
    if isinstance(v, list):
        return "[\n" + ",\n".join(inner + _dump(i, indent + 2) for i in v) + "\n" + pad + "]"
    items = [f"{inner}{json.dumps(k, ensure_ascii=False)}: {_dump(i, indent + 2)}" for k, i in v.items()]
    return "{\n" + ",\n".join(items) + "\n" + pad + "}"
