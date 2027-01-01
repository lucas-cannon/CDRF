"""Schemas (SPEC §14): their definitions, their field types, and which of them a file is read with.

A schema is a JSON data file, with optional Starlark beside it (rules and functions) and optional installed Python
(derived values and changes). This module knows nothing about what any schema means.
"""
from __future__ import annotations

import ast
import functools
import hashlib
import importlib
import importlib.metadata
import json
import re
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Any, Iterable, Optional

from .problems import Problem, ValidationError, loads, unusable
from .starlark_runtime import ModuleSource

STANDARD = Path(__file__).parent / "standard"
SCALARS = ("real", "integer", "bool", "string", "file")
WHOLE = ("robot", "space")  # the two targets the core has itself; every other target is a section a schema declares
NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
# What the core itself owns on a file, space, robot or element, and in an expression: no schema may take these names.
RESERVED = {"cdrf", "meta", "schemas", "space", "robots", "name", "description", "files", "parameters", "constraints",
            "type", "features", "robot", "pi"}
_KEYS = {"schema", "version", "description", "builds_on", "starlark", "kinds", "value_types", "on", "rules", "functions",
         "changes"}
_FIELD_KEYS = {"type", "default", "optional", "min", "max", "unique", "unit", "description", "settable", "names", "reads",
               "derive", "plain"}


class SchemaError(ValueError):
    """A schema's own definition is wrong."""


def version(text) -> tuple[int, int]:
    """`"1.2"` as `(1, 2)`."""
    m = re.fullmatch(r"(\d+)\.(\d+)", text) if isinstance(text, str) else None
    if m is None:
        raise SchemaError(f"a version is written major.minor, not {text!r}")
    return int(m[1]), int(m[2])


# --- field types -------------------------------------------------------------------------------------------------
@dataclass(frozen=True)
class Type:
    """A parsed field type.

    - `kind`: a scalar, `enum`, `list`, `array`, `map`, `value` (a schema's own value type), `ref` (one element),
      `select` (types, by pattern), `item` (a named part of an element) or `pick` (named parts, by pattern).
    - `of`: the type inside a list, array or map; `key`: a map's key type.
    - `owner`, `name`: the schema and the name behind `value`, `ref`, `select`, `item` and `pick`.
    - `beside`: for `item` and `pick`, the entry of the same class that says whose part it is.
    """
    kind: str
    of: Optional["Type"] = None
    key: Optional["Type"] = None
    owner: str = ""
    name: str = ""
    beside: str = ""
    values: tuple = ()
    size: int = 0


@dataclass(frozen=True)
class FieldSpec:
    """One declared field, or one entry of a class."""
    type: Type
    raw: dict
    default: Any = None
    optional: bool = False
    settable: bool = False
    names: str = ""
    reads: bool = False
    derive: str = ""

    @property
    def has_default(self) -> bool:
        return "default" in self.raw


class Schema:
    """One schema's definition.

    - `raw`: its parsed JSON.
    - `source`: its Starlark, when it has any.
    - `code`: its installed Python (a module or any object with the named functions); found by entry point when absent.
    """

    def __init__(self, raw: dict, source: Optional[ModuleSource] = None, code: Any = None):
        if not isinstance(raw, dict) or not isinstance(raw.get("schema"), str) or not NAME.fullmatch(raw["schema"]):
            raise SchemaError("a schema needs a name: 'schema', letters, digits and '_'")
        self.name, self.raw, self.source, self._code = raw["schema"], raw, source, code
        self._keys(raw, _KEYS, "")
        if bad := unusable(raw):
            raise self.error(bad[0])
        for k, shape in (("builds_on", dict), ("kinds", dict), ("value_types", dict), ("on", dict), ("rules", list),
                         ("functions", list), ("changes", dict), ("starlark", str), ("description", str)):
            if k in raw and not isinstance(raw[k], shape):
                raise self.error(f"'{k}' must be {_SHAPES[shape]}")
        if self.name in RESERVED:
            raise SchemaError(f"schema '{self.name}': the name is the core's own")
        self.version = version(raw.get("version"))
        self.builds_on = {k: version(v) for k, v in raw.get("builds_on", {}).items()}
        self.kinds: dict[str, dict] = raw.get("kinds", {})
        for kind, sections in self.kinds.items():
            self._keys(sections, {"types", "instances", "description"}, f"kinds.{kind}")
            if "types" not in sections or not all(isinstance(v, str) for v in sections.values()):
                raise self.error(f"kind '{kind}' needs a section of types, and its entries are text")
        self.value_types: dict[str, dict] = {}
        self.on: dict[str, dict[str, FieldSpec]] = {}
        for name, d in raw.get("value_types", {}).items():
            self._keys(d, {"class", "is", "min", "max", "check", "description", "unit"}, f"value_types.{name}")
            if ("class" in d) == ("is" in d):
                raise self.error(f"value type '{name}' needs either 'class' or 'is'")
            if not isinstance(d.get("class", {}), dict):
                raise self.error(f"value_types.{name}.class must be an object")
            if not isinstance(d.get("check", ""), str):
                raise self.error(f"value_types.{name}.check must be text")
            self.value_types[name] = ({"class": {f: self._spec(x, f"{name}.{f}") for f, x in d["class"].items()}}
                                      if "class" in d else {"is": self._spec({"type": d["is"], **_bounds(d)}, name)})
            if "check" in d:
                self.value_types[name]["check"] = d["check"]
        self._no_endless_types()
        self.owner_of: dict[str, str] = {}
        for target, fields in raw.get("on", {}).items():
            owner, section = ("", target) if target in WHOLE else self.split(target)
            if not isinstance(fields, dict):
                raise self.error(f"on.{target} must be an object")
            self.owner_of[section] = owner
            self.on[section] = {f: self._spec(x, f"on.{target}.{f}") for f, x in fields.items()}
        for r in raw.get("rules", []):
            self._keys(r, {"on", "check", "always"}, "rules")
            if not isinstance(r.get("on"), str) or not isinstance(r.get("check"), str):
                raise self.error("a rule needs 'on' and 'check', both text")
            if not isinstance(r.get("always", False), bool):
                raise self.error("rules: 'always' must be true or false")
        if not all(isinstance(f, str) for f in (*raw.get("functions", []), *raw.get("changes", {}).values())):
            raise self.error("a function is given by its name")
        self.rules = [(r["on"] if r["on"] in WHOLE else self.split(r["on"])[1], r["check"], r["on"] in WHOLE or r.get("always", False))
                      for r in raw.get("rules", [])]
        self.functions: list[str] = raw.get("functions", [])
        self.changes = {self.split(t): f for t, f in raw.get("changes", {}).items()}
        for owner, t in self.changes:
            if owner == self.name:
                raise self.error(f"changes '{t}', which is its own")
        self._check_starlark()

    def error(self, message: str) -> SchemaError:
        return SchemaError(f"schema '{self.name}': {message}")

    def _keys(self, raw, allowed, where):
        if not isinstance(raw, dict):
            raise self.error(f"{where} must be an object")
        for k in raw:
            if k not in allowed:
                raise self.error(f"unknown entry '{k}'" + (f" in {where}" if where else ""))

    def split(self, name: str) -> tuple[str, str]:
        """`"frames.Pose"` as `("frames", "Pose")`; a bare name is this schema's own."""
        owner, _, rest = name.rpartition(".")
        if owner and owner != self.name and owner not in self.builds_on:
            raise self.error(f"uses '{name}' but does not build on '{owner}'")
        return owner or self.name, rest

    def _spec(self, x, where: str) -> FieldSpec:
        raw = {"type": x} if isinstance(x, str) else x
        self._keys(raw, _FIELD_KEYS, where)
        if "type" not in raw:
            raise self.error(f"{where} needs a type")
        for k, shape in (("type", str), ("optional", bool), ("unique", bool), ("settable", bool), ("reads", bool), ("plain", bool),
                         ("names", str), ("derive", str), ("unit", str), ("description", str)):
            if k in raw and not isinstance(raw[k], shape):
                raise self.error(f"{where}: '{k}' must be {_SHAPES[shape]}")
        for k in ("min", "max"):
            if k in raw and (isinstance(raw[k], bool) or not isinstance(raw[k], (int, float))):
                raise self.error(f"{where}: '{k}' must be a number")
        if "default" in raw and raw.get("optional"):
            raise self.error(f"{where} has a default, so it is not also optional")
        return FieldSpec(self._type(raw["type"], where), raw, raw.get("default"), raw.get("optional", False),
                         raw.get("settable", False), raw.get("names", ""), raw.get("reads", False), raw.get("derive", ""))

    def _type(self, text: str, where: str) -> Type:
        text = text.strip()
        if text in SCALARS:
            return Type(text)
        if m := re.fullmatch(r"(enum|ref|select|item|list|map)<(.*)>", text):
            kind, inside = m[1], m[2]
            if kind == "enum":
                return Type("enum", values=tuple(inside.split("|")))
            if kind == "list":
                return Type("list", of=self._type(inside, where))
            if kind == "map":
                depth = 0
                for i, c in enumerate(inside):
                    depth += (c == "<") - (c == ">")
                    if c == "," and not depth:
                        return Type("map", key=self._type(inside[:i], where), of=self._type(inside[i + 1:], where))
                return Type("map", of=self._type(inside, where))
            inside, _, beside = inside.partition("@")
            owner, name = self.split(inside)
            return Type("pick" if kind == "select" and beside else kind, owner=owner, name=name, beside=beside)
        if m := re.fullmatch(r"(.+)\[(\d+)\]", text):
            return Type("array", of=self._type(m[1], where), size=int(m[2]))
        if not re.fullmatch(r"[A-Za-z0-9_.]+", text):
            raise self.error(f"{where}: cannot read the type '{text}'")
        owner, name = self.split(text)
        return Type("value", owner=owner, name=name)

    def _no_endless_types(self) -> None:
        """No value type holds itself by a required entry or a default: its values would never end."""
        def inside(t: Type, deep: bool):
            if t.kind == "value" and t.owner == self.name:
                yield t.name
            elif t.of is not None and (deep or t.kind == "array"):
                yield from inside(t.of, deep)

        def visit(name, path):
            if name in path:
                raise self.error("value types hold each other without end: " + " -> ".join((*path, name)))
            d = self.value_types.get(name, {})
            for spec in d.get("class", {"": d.get("is")}).values():
                if spec is not None and not spec.optional:
                    for n in inside(spec.type, spec.has_default):
                        visit(n, (*path, name))
        for name in self.value_types:
            visit(name, ())

    # --- Starlark and Python -------------------------------------------------------------------------------------
    def _check_starlark(self) -> None:
        """The functions the definition names exist, and the source reads only what the schema builds on (§16)."""
        wanted = [c for _, c, _ in self.rules] + self.functions + [d["check"] for d in self.value_types.values() if "check" in d]
        self.sections_read: dict[str, str] = {}  # section → the first line of its Starlark that reads it
        if self.source is None:
            if wanted:
                raise self.error(f"names the function '{wanted[0]}' but has no 'starlark' file")
            return
        try:
            tree = ast.parse(self.source.source.decode("utf-8"))
        except (SyntaxError, UnicodeDecodeError) as e:
            raise self.error(f"{self.source.filename}: {e}") from e
        defined = {n.name for n in tree.body if isinstance(n, ast.FunctionDef)}
        for w in wanted:
            if w.startswith("_"):
                raise self.error(f"'{w}' is private to {self.source.filename}: a name the definition uses starts with a letter")
            if w not in defined:
                raise self.error(f"{self.source.filename} has no function '{w}'")
        allowed = {self.name, *self.builds_on}
        reads = ("field", "elements", "element")
        called = {id(n.func) for n in ast.walk(tree) if isinstance(n, ast.Call)}
        for n in ast.walk(tree):
            if isinstance(n, ast.Name) and n.id == "getattr" or isinstance(n, ast.Attribute) and n.attr in reads and id(n) not in called:
                raise self.error(f"{self.source.filename}:{n.lineno}: write out what is read, as in x.field(\"schema.field\")")
            if not isinstance(n, ast.Call):
                continue
            first = n.args[0].value if n.args and isinstance(n.args[0], ast.Constant) else None
            at = f"{self.source.filename}:{n.lineno}"
            if isinstance(n.func, ast.Name) and n.func.id == "load" and first not in allowed | {"cdrf"}:
                raise self.error(f"{at} loads '{first}', which it does not build on")
            if isinstance(n.func, ast.Attribute) and n.func.attr in reads:
                if not isinstance(first, str):
                    raise self.error(f"{at}: the first argument of '{n.func.attr}' must be written out as a string")
                if n.func.attr == "field" and first.partition(".")[0] not in allowed:
                    raise self.error(f"{at} reads '{first}', which it does not build on")
                if n.func.attr != "field":
                    self.sections_read.setdefault(first, at)

    @property
    def sections(self) -> list[str]:
        return [s for k in self.kinds.values() for s in (k["types"], k.get("instances")) if s]

    @property
    def computes(self) -> set[str]:
        """The Python functions the definition names."""
        return {f.derive for fs in self.on.values() for f in fs.values() if f.derive} | set(self.changes.values())

    @functools.cached_property
    def code(self):
        """Its installed Python, or `None` when that isn't installed: the entry point of the schema's name in the group
        `cdrf.schemas`. A file never says which module to import."""
        code = self._code
        if code is None and self.computes:
            code = next((e.load() for e in importlib.metadata.entry_points(group="cdrf.schemas") if e.name == self.name), None)
        for f in sorted(self.computes) if code is not None else ():
            if not callable(getattr(code, f, None)):
                raise self.error(f"its Python has no function '{f}'")
        return code

    def __repr__(self):
        return f"Schema({self.name} {'.'.join(map(str, self.version))})"


_SHAPES = {dict: "an object", list: "a list", str: "text", bool: "true or false"}


def _bounds(d: dict) -> dict:
    return {k: d[k] for k in ("min", "max") if k in d}


def _module(path: Path, data: bytes) -> ModuleSource:
    return ModuleSource(data, "sha256:" + hashlib.sha256(data).hexdigest(), str(path.name))


def schema_from_file(path, code: Any = None) -> Schema:
    """A schema from its JSON file and the Starlark file it names beside it."""
    path = Path(path)
    raw = loads(path.read_bytes())
    star = raw.get("starlark") if isinstance(raw, dict) else None
    return Schema(raw, _module(path.parent / star, (path.parent / star).read_bytes()) if star else None, code)


@functools.lru_cache(maxsize=1)
def standard_schemas() -> dict[str, Schema]:
    """The schemas that ship with `cdrf`."""
    found = {}
    for path in sorted(STANDARD.glob("*.json")):
        code = importlib.import_module(f".standard.{path.stem}", __package__) if path.with_suffix(".py").exists() else None
        found[path.stem] = schema_from_file(path, code)
    return found


@functools.lru_cache(maxsize=1)
def named_sets() -> dict[str, dict]:
    """The named sets that ship with `cdrf` (SPEC §14.8): name → version → schema → version.

    What a version of a set holds never changes, since the space hash covers it: a set that gains a schema gets a new
    version, and keeps the old one.
    """
    return {path.stem: loads(path.read_bytes())["versions"] for path in sorted((STANDARD / "sets").glob("*.json"))}


def newest(name: str) -> dict[str, str]:
    """The schemas of a named set in its latest version."""
    versions = named_sets()[name]
    return versions[max(versions, key=version)]


def _spelled_out(entries: dict, where: str, have: dict, problems: list) -> list[tuple[str, Any, str]]:
    """The `schemas` entries as `(name, entry, place in the file)`, with each named set replaced by what it holds. A schema's
    own entry comes before a set's, and of two sets' the later minor version."""
    out = {n: (e, f"{where}/{n}") for n, e in entries.items() if n not in named_sets()}
    from_sets: dict[str, tuple] = {}
    for n in entries:
        if n not in named_sets():
            continue
        at, e, versions = f"{where}/{n}", entries[n], named_sets()[n]
        if n in have:
            problems.append(Problem(at, f"a schema cannot be called '{n}': that is the name of a set"))
        elif not isinstance(e, dict) or set(e) != {"version"}:
            problems.append(Problem(at, f"'{n}' is a set of schemas: its entry has a version and nothing else"))
        elif not isinstance(e["version"], str) or e["version"] not in versions:
            problems.append(Problem(at, f"there is no version {e['version']!r} of the set '{n}' here (there is {', '.join(versions)})"))
        else:
            for s, v in versions[e["version"]].items():
                if s in out:
                    continue
                if s in from_sets and version(v)[0] != version(from_sets[s][0]["version"])[0]:
                    problems.append(Problem(at, f"two major versions of schema '{s}' in one file: from the sets named here"))
                if s not in from_sets or version(v) > version(from_sets[s][0]["version"]):
                    from_sets[s] = ({"version": v}, at)
    return [(n, e, at) for n, (e, at) in {**out, **from_sets}.items()]


# --- which schemas a file is read with ---------------------------------------------------------------------------
@dataclass
class Reading:
    """The schemas a file names, sorted out.

    - `used`: those in the set, each after what it builds on.
    - `known`: every definition found, in the set or not: the space hash needs them.
    - `left_out`: the optional ones that are not in the set.
    - `optional`: every one the file marks as optional, read or not.
    - `in_space`: the names the space gives, with their `(major, minor)`.
    - `files`: the contents of the space's files by path, or `None` when there was no folder to read them from.
    """
    used: dict[str, Schema] = field(default_factory=dict)
    known: dict[str, Schema] = field(default_factory=dict)
    left_out: set = field(default_factory=set)
    optional: set = field(default_factory=set)
    in_space: dict[str, tuple] = field(default_factory=dict)
    notes: list = field(default_factory=list)
    files: Optional[dict[str, bytes]] = None


def choose(space: dict, beside: dict, wanted: Optional[Iterable[str]], extra: Iterable[Schema], load_file) -> Reading:
    """Sort out the schemas a file names.

    - `space`, `beside`: the `schemas` entries in the space and beside it.
    - `wanted`: the names of the set the file is read against, named sets among them; `None` for every schema there is.
    - `extra`: definitions the caller supplies, besides the standard ones and the space's own.
    - `load_file`: path in the space's files table → `Schema`.

    Raises `ValidationError`.
    """
    problems: list[Problem] = []
    out = Reading()
    have = {**standard_schemas(), **{s.name: s for s in extra}}
    wanted = None if wanted is None else {s for n in wanted for s in (newest(n) if n in named_sets() else [n])}
    named: dict[str, tuple] = {}
    for where, entries in (("/space/schemas", space), ("/schemas", beside)):
        for n, e, at in _spelled_out(entries, where, have, problems):
            if not isinstance(e, dict) or set(e) - {"version", "optional", "file"}:
                problems.append(Problem(at, "expected {version, optional, file}"))
                continue
            if not isinstance(e.get("optional", False), bool) or not isinstance(e.get("file", ""), str):
                problems.append(Problem(at, "'optional' is true or false, and 'file' a path"))
                continue
            try:
                v = version(e.get("version"))
            except SchemaError as err:
                problems.append(Problem(at, str(err)))
                continue
            if n in named:
                two = f"two major versions of schema '{n}' in one file" if v[0] != named[n][0][0] else f"schema '{n}' is named twice"
                problems.append(Problem(at, f"{two}: in the space and beside it"))
                continue
            named[n] = (v, e.get("optional", False), at, where == "/space/schemas")
            if "file" in e:
                try:
                    s = load_file(e["file"])
                    if s.name != n:
                        problems.append(Problem(at, f"{e['file']} defines schema '{s.name}'"))
                    elif n in have:
                        problems.append(Problem(at, f"{e['file']} defines '{n}' again: that name is taken"))
                    else:
                        have[n] = s
                except (OSError, ValueError) as err:
                    problems.append(Problem(at, str(err)))
    if problems:
        raise ValidationError(problems)
    out.in_space = {n: e[0] for n, e in named.items() if e[3]}
    out.optional = {n for n, e in named.items() if e[1]}
    done: set[str] = set()

    def text(v):
        return ".".join(map(str, v))

    def visit(n: str, path: tuple) -> None:
        if n in path:
            problems.append(Problem(named[n][2], "schemas build on each other in a loop: " + " -> ".join(path[path.index(n):] + (n,))))
            return
        if n in done:
            return
        v, optional, at, in_space = named[n]

        def leave(why):
            done.add(n)
            out.left_out.add(n)
            if not optional:
                problems.append(Problem(at, f"schema '{n}' {text(v)} is required, but {why}"))
            else:
                out.notes.append(f"schema '{n}' {text(v)} is optional and is not read: {why}")
        s = have.get(n)
        if s is None:
            return leave("there is no definition of it here")
        if s.version[0] != v[0] or s.version[1] < v[1]:
            return leave(f"the definition here is {text(s.version)}")
        out.known[n] = s
        left = None
        for b, need in s.builds_on.items():
            if b not in named:
                problems.append(Problem(at, f"schema '{n}' builds on '{b}', which the file does not name"))
                continue
            got, _, _, b_in_space = named[b]
            if got[0] != need[0]:
                problems.append(Problem(at, f"two major versions of schema '{b}' in one file: it names {text(got)}, "
                                            f"and '{n}' builds on {text(need)}"))
            elif got < need:
                problems.append(Problem(at, f"schema '{n}' needs '{b}' {text(need)} or later, and the file names {text(got)}"))
            if in_space and not b_in_space:
                problems.append(Problem(at, f"schema '{n}' is in the space but builds on '{b}', which is only beside it"))
            visit(b, path + (n,))
            if b in out.left_out:
                left = b
        for owner, t in s.changes:
            if owner in out.known and t not in out.known[owner].value_types:
                problems.append(Problem(at, f"schema '{n}' changes '{owner}.{t}', which is not a value type"))
        if optional and (s.changes or s.kinds):
            does = "changes other schemas' values" if s.changes else "declares kinds of element"
            problems.append(Problem(at, f"schema '{n}' {does}, so it cannot be optional"))
        if not in_space and s.kinds:
            problems.append(Problem(at, f"schema '{n}' declares kinds of element, so the space must name it"))
        if wanted is not None and n not in wanted:
            return leave("it is not in the set this file is read against")
        if left:
            return leave(f"it builds on '{left}', which is not read")
        if s.changes and s.code is None:
            return leave("the Python that computes its changes is not installed")
        done.add(n)
        out.used[n] = s
    for n in named:
        visit(n, ())
    if not problems:
        problems += _fit(out, {n: e[2] for n, e in named.items()}, set(beside))
    if problems:
        raise ValidationError(problems)
    return out


def _fit(r: Reading, at: dict, beside: set) -> list[Problem]:
    """What only shows once schemas are side by side: sections, and the names they use from each other."""
    out: list[Problem] = []
    owner, kind_of, kinds = {}, {}, set()
    for s in r.known.values():
        for k, sections in s.kinds.items():
            if k in kinds:
                out.append(Problem(at[s.name], f"kind '{k}' is already declared by another schema"))
            kinds.add(k)
            for sec in s.kinds[k].get("types"), s.kinds[k].get("instances"):
                if sec is None:
                    continue
                if sec in owner or sec in RESERVED or sec in at:
                    out.append(Problem(at[s.name], f"section '{sec}' is already taken"))
                owner[sec] = s.name
                kind_of[sec] = (k, sec == sections["types"], sections)
    items = {(s.name, f.names) for s in r.known.values() for fs in s.on.values() for f in fs.values() if f.names}

    def check(s: Schema, t: Type, where: str, entries: Optional[dict]) -> None:
        for inner in (t.of, t.key):
            if inner is not None:
                check(s, inner, where, None)
        base = r.known.get(t.owner)
        if t.kind == "value" and base and t.name not in base.value_types:
            out.append(Problem(at[s.name], f"{where}: there is no value type '{t.owner}.{t.name}'"))
        if t.kind in ("ref", "select") and base and (owner.get(t.name) != t.owner or t.kind == "select" and not kind_of[t.name][1]):
            out.append(Problem(at[s.name], f"{where}: '{t.owner}' declares no section '{t.name}' to point at"))
        if t.kind in ("item", "pick"):
            if base and (t.owner, t.name) not in items:
                out.append(Problem(at[s.name], f"{where}: '{t.owner}' names no items '{t.name}'"))
            if t.beside and (entries is None or entries.get(t.beside) is None
                             or entries[t.beside].type.kind != {"item": "ref", "pick": "select"}[t.kind]):
                out.append(Problem(at[s.name], f"{where}: '@{t.beside}' is not a pointer beside it"))
    for s in r.known.values():
        reach = {s.name, *s.builds_on}
        for sec, _, _ in s.rules:
            if sec not in WHOLE and owner.get(sec) not in reach:
                out.append(Problem(at[s.name], f"has a rule on '{sec}', which neither it nor what it builds on declares"))
        for sec, line in s.sections_read.items():
            if owner.get(sec) not in reach:
                out.append(Problem(at[s.name], f"{line} reads '{sec}', which neither it nor what it builds on declares"))
        named = set()
        for sec, fields in s.on.items():
            for f, spec in fields.items():
                holder = kind_of[sec][0] if sec in kind_of else sec
                if spec.names and (holder, spec.names) in named:
                    out.append(Problem(at[s.name], f"on.{sec}.{f}: another field already names the {spec.names}s there"))
                named.add((holder, spec.names))
        for name, d in s.value_types.items():
            entries = d.get("class")
            for f, spec in (entries if entries is not None else {name: d.get("is")}).items():
                check(s, spec.type, f"value_types.{name}", entries)
        for sec, fields in s.on.items():
            if sec not in WHOLE and owner.get(sec) != s.owner_of[sec]:
                out.append(Problem(at[s.name], f"puts fields on '{sec}', which '{s.owner_of[sec]}' does not declare"))
                continue
            types = sec not in WHOLE and kind_of[sec][1]
            if s.name in beside and (types or sec == "space"):
                out.append(Problem(at[s.name], f"schema '{s.name}' is named beside the space, so it cannot put data on '{sec}' inside it"))
            for f, spec in fields.items():
                check(s, spec.type, f"on.{sec}.{f}", None)
                of = r.known[spec.type.of.owner].value_types.get(spec.type.of.name, {}) if (
                    spec.type.kind == "map" and spec.type.of.kind == "value" and spec.type.of.owner in r.known) else {}
                if spec.reads and (types or sec in WHOLE or spec.type.key is None or spec.type.key.kind != "item"
                                   or not any(e.type.kind == "ref" for e in of.get("class", {}).values())):
                    out.append(Problem(at[s.name], f"on.{sec}.{f}: 'reads' is for an instance's map from an item to a class "
                                                   "with a pointer"))
                if spec.settable and (not types or f in s.on.get(kind_of[sec][2].get("instances"), {})):
                    out.append(Problem(at[s.name], f"on.{sec}.{f}: only a type's field, with no field of that name on "
                                                   "its instances, can be settable"))
    return out


def file_schema(path: str, data: dict[str, bytes]) -> Schema:
    """A schema from the space's files table: `path` its JSON, `data` the table's file contents by path."""
    if path not in data:
        raise ValueError(f"{path} is not in the space's files table")
    raw = loads(data[path])
    star = raw.get("starlark") if isinstance(raw, dict) else None
    if not isinstance(star, str):
        return Schema(raw)
    at = str(PurePosixPath(path).parent / star)
    if at not in data:
        raise ValueError(f"{at} is not in the space's files table")
    return Schema(raw, _module(Path(at), data[at]))
