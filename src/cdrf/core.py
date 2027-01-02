"""The core (SPEC §2–5, §10, §14): elements and their fields, how each value is worked out, and the checks.

The core knows elements only as members of sections that schemas declare. It has no word for a node or a joint, and no
branch on any schema's name.
"""
from __future__ import annotations

import itertools
import json
import math
import re
import weakref
from pathlib import Path
from typing import Any, Iterable, Optional

from . import expr as X
from .hashing import PartialHash, partial_hash, space_hash
from .problems import WHOLE as LARGEST
from .problems import (Bad, Missing, NeedsRobot, NoFolder, NotFinished, Problem, RememberedDiffers, Stop, Unavailable,
                       ValidationError, pointer, table, unusable)
from .remember import BEYOND, Answer, Join, Memory, Seen
from .schemas import NAME, Reading, Schema, Type
from .settings import CANCELLED, OUT_OF_TIME, TOO_MUCH_WORK, CheckLimits, Part, Settings, Watch
from .starlark_runtime import Execution, StarlarkError

ID = re.compile(r"[A-Za-z0-9_-]+")
TYPE_ID = re.compile(r"[A-Za-z0-9_/-]+")
HASH = re.compile(r"sha256:[0-9a-f]{64}")
_VIEW = Path(__file__).with_name("view.star").read_text(encoding="utf-8")
_NONE = object()   # no fallback given
_BUSY = object()   # a value being worked out
_KNOB = {"type", "default", "min", "max", "values", "unit", "description"}


def matches(pattern: str, name: str) -> bool:
    """Whether a pattern (§3.4), an exact name or `re:<regex>`, matches a whole name."""
    return bool(re.fullmatch(pattern[3:], name)) if pattern.startswith("re:") else pattern == name


# --- single values ------------------------------------------------------------------------------------------------
def scalar(kind: str, v, at: str):
    """`v` as a value of a scalar type. An `integer` is always an int and a `real` always a float, however it is written:
    `3` and `3.0` have the same hash, so they must act the same, and so must `0.0` and `-0.0`."""
    number = isinstance(v, (int, float)) and not isinstance(v, bool) and (abs(v) <= LARGEST if isinstance(v, int) else math.isfinite(v))
    good = {"real": number, "integer": number and float(v).is_integer(), "bool": isinstance(v, bool),
            "string": isinstance(v, str)}[kind]
    if not good:
        raise Bad(at, f"expected {kind}, got {v!r}")
    return int(v) if kind == "integer" else float(v) + 0.0 if kind == "real" else v


def literal(kind: str, v, at: str):
    """`v` as the value of a feature or parameter, which is never an expression."""
    if X.is_expr(v):
        raise Bad(at, "expected a plain value, not an expression")
    return scalar("string" if kind == "enum" else kind, v, at)


def copied(v):
    """`v` with its lists and maps new, so that nobody can change a value others read."""
    if isinstance(v, dict):
        return {k: copied(x) for k, x in v.items()}
    return [copied(x) for x in v] if isinstance(v, list) else v


def in_range(d: dict, v, at: str) -> None:
    said = X.number_text(v) if isinstance(v, float) else repr(v)
    if "values" in d and v not in d["values"]:
        raise Bad(at, f"{said} is not one of {d['values']}")
    if "min" in d and v < d["min"] or "max" in d and v > d["max"]:
        raise Bad(at, f"{said} is outside {d.get('min', '-inf')}..{d.get('max', 'inf')}")


def check_range(d: dict, kind: str, at: str) -> None:
    """A range (of a feature, a parameter or a field left free) is one that `kind` can have, and holds its default."""
    if not isinstance(d, dict):
        raise Bad(at, "expected an object")
    if "default" not in d:
        raise Bad(at, "needs a default")
    for k in ("unit", "description"):
        if not isinstance(d.get(k, ""), str):
            raise Bad(f"{at}/{k}", "expected text")
    number = "integer" if kind == "integer" else "real"
    for k in ("min", "max"):
        if k in d:
            if kind not in ("real", "integer"):
                raise Bad(f"{at}/{k}", f"a {kind} has no {k}")
            scalar(number, d[k], f"{at}/{k}")
    if kind == "enum" and "values" not in d:
        raise Bad(at, "an enum needs its values")
    if "values" in d:
        if kind not in ("real", "integer", "enum"):
            raise Bad(f"{at}/values", f"a {kind} has no list of values")
        if "min" in d or "max" in d:
            raise Bad(at, "has both values and bounds")
        if not isinstance(d["values"], list) or not d["values"]:
            raise Bad(f"{at}/values", "expected a list with at least one value")
        for v in d["values"]:
            literal("enum" if kind == "enum" else number, v, f"{at}/values")
        if len(set(d["values"])) != len(d["values"]):
            raise Bad(f"{at}/values", "a value is listed twice")
    in_range(d, literal(kind, d["default"], f"{at}/default"), f"{at}/default")


def knob(d: dict, at: str) -> None:
    """A feature's or a parameter's declaration (§3.3) is well formed."""
    if not isinstance(d, dict) or d.get("type") not in ("real", "integer", "bool", "enum", "string"):
        raise Bad(at, "needs a type: real, integer, bool, enum or string")
    for k in d:
        if k not in _KNOB:
            raise Bad(at, f"unknown entry '{k}'")
    check_range(d, d["type"], at)


# --- elements -------------------------------------------------------------------------------------------------------
class Element:
    """A type, an instance, a robot or the space: what a schema's data attaches to.

    Its members are the ones Starlark sees (§16), read the same way.

    - `type`: for an instance, its type as this instance has it: an element of the types' section whose values are
      worked out with the instance's own.
    - `instance`: on such a type, the instance; else `None`.
    """

    def __init__(self, model: "Model", section: str, id: str, raw: dict, robot: Optional["Whole"] = None,
                 instance: Optional["Element"] = None, where: str = ""):
        self.model, self.section, self.id, self.raw = model, section, id, raw
        self.robot, self.instance, self.where = robot, instance, where
        self.type: Optional[Element] = None
        self._values: dict = {}
        self._seen: Optional[Seen] = None  # of a type in a robot, when something may be remembered
        self._join: Optional[Join] = None  # of an instance that points at others, once it was asked for
        self._changed_by: dict[str, str] = {}  # where a value was changed → the schema that did

    def __repr__(self):
        return f"<{self.section} {self.id}>"

    @property
    def space(self) -> "Whole":
        return self.model.space

    @property
    def ref(self) -> dict:
        """How Starlark names this element back to the core."""
        return {"id": self.id, "section": self.section, "robot": self.robot.key if self.robot else None,
                "of": self.instance.id if self.instance else None}

    # --- reading ---
    def feature(self, name: str, default=_NONE):
        """The value of a feature: the instance's, else the type's default."""
        if self.type is not None:
            return self.type.feature(name, default)
        declared = (self.raw.get("features") or {}).get(name)
        if declared is None:
            if default is not _NONE:
                return default
            raise Missing(f"{self.where or self.section} has no feature '{name}'")
        given = table(self.instance.raw.get("features")) if self.instance else {}
        if name not in given:
            return literal(declared["type"], declared["default"], self.where + pointer("features", name, "default"))
        at = self.instance.where + pointer("features", name)
        v = literal(declared["type"], given[name], at)
        in_range(declared, v, at)
        return v

    def parameter(self, name: str):
        """The value of a space parameter: this robot's, else its default."""
        declared = (self.model.space.raw.get("parameters") or {}).get(name)
        if declared is None:
            raise Missing(f"the space has no parameter '{name}'")
        given = table(self.robot.raw.get("parameters")) if self.robot else {}
        if self.robot is not None:
            self.model.reads(name)
        if name not in given:
            return literal(declared["type"], declared["default"], "/space" + pointer("parameters", name, "default"))
        at = self.robot.where + pointer("parameters", name)
        v = literal(declared["type"], given[name], at)
        in_range(declared, v, at)
        return v

    def field(self, name: str, default=_NONE):
        """The value of `"schema.field"`; raises `Missing` when it isn't stated and there is no `default`, and
        `Unavailable` when it needs a schema outside the set."""
        owner, _, f = name.partition(".")
        if owner in self.model.reading.left_out:
            raise Unavailable(f"{self.where or self.section}: {name}", owner)
        schema = self.model.schemas.get(owner)
        if schema is not None and not any(f in fs for fs in schema.on.values()):
            raise ValueError(f"schema '{owner}' has no field '{f}'")
        holder = self if schema and f in schema.on.get(self.section, {}) else self.type
        if schema and holder is not None and f in schema.on.get(holder.section, {}):
            try:
                return copied(holder._get(schema, f))
            except Missing:
                if default is _NONE:
                    raise
        if default is not _NONE:
            return default
        raise Missing(f"{self.where or self.section} has no {name}")

    def elements(self, section: str, types: Optional[Iterable[str]] = None) -> list["Element"]:
        raise ValueError("only a robot and the space hold elements")

    def element(self, section: str, id: str) -> "Element":
        """The element that a pointer in this one's data means. A type of a kind without instances, such as a material, is
        given as this element's robot has it: with the robot's parameters."""
        if self.robot is not None and section in self.model.alone:
            return self.robot.alone(section, id)
        if section not in self.model.owner:
            raise ValueError(f"there is no section '{section}'")
        return self._whole(section).element(section, id)

    # --- working a value out ---
    def _given(self, schema: str) -> dict:
        """What the robot says for a type's fields: the instance's block."""
        return table(self.instance.raw.get(schema)) if self.instance else {}

    def _applies(self, schema: Schema) -> bool:
        """Whether the schema says anything here: its data is written, or it declares this kind of element."""
        if schema.name in self.raw or self.model.owner.get(self.section) == schema.name:
            return True
        return any(s.settable and f in self._given(schema.name) for f, s in schema.on.get(self.section, {}).items())

    def _get(self, schema: Schema, f: str):
        key, model, seen = (schema.name, f), self.model, self._seen
        v = self._values.get(key, _NONE)
        if v is _BUSY:
            model.reads(BEYOND)  # which of the two fails depends on which was asked for first
            raise Bad(self.where + pointer(schema.name, f), "its value depends on itself")
        if v is not _NONE:
            if seen is not None:
                model.reads(*seen.read_by.get(key, ()))
            return v
        if seen is not None:
            if key in seen.absent:
                model.reads(*seen.read_by.get(key, ()))
                raise Missing(seen.absent[key])
            if not model.verify and (known := model.joined(self, ("value", *key))) is not None:
                return self._take_over(key, known)
            sure, seen.sure = seen.sure, seen.known is not None and key in seen.known.sure and not model.verify
        # What an instance's own value reads is no matter to who asks for it: that is noted as having read the value itself.
        noted, outer = seen is not None or self.type is not None, model._read_now
        if noted:
            model._read_now = None if seen is None else set()
        self._values[key] = _BUSY
        watch = model.watch
        watch.enter(("value", schema.name, f, self.section))
        try:
            v = self._work_out(schema, f)
            watch.check()
            self._values[key] = v
            return v
        except BaseException as e:
            del self._values[key]
            if seen is not None:
                if isinstance(e, Missing):
                    seen.absent[key] = str(e)
                else:
                    model.reads(BEYOND)  # a schema's Python may go on without the value
            raise
        finally:
            watch.leave()
            if seen is not None:
                seen.sure, seen.read_by[key] = sure, model._read_now
            if noted:
                model._read_now = outer
            if seen is not None:
                model.reads(*seen.read_by[key])
                model.across_read(self, ("value", *key), seen.read_by[key])

    def _take_over(self, key: tuple, known: Answer):
        """The value of a type's field as it is remembered of a join like this one."""
        seen = self._seen
        seen.read_by[key] = known.noted(self.instance._join)
        self.model.reads(*seen.read_by[key])
        if known.absent is not None:
            seen.absent[key] = known.absent
            raise Missing(known.absent)
        self._values[key] = known.value
        return known.value

    def _work_out(self, schema: Schema, f: str):
        spec, at = schema.on[self.section][f], self.where + pointer(schema.name, f)
        if spec.derive:
            if schema.code is None:
                raise Unavailable(at, schema.name, "whose installed Python is missing")
            v = self._python(schema, spec.derive, at, self._reads(schema))
            if v is None:
                raise Missing(f"{at} has no value")
            return self._read(spec.type, self._stated(spec.type, v), at, [spec.raw], literal=True, change=False)
        written, given = self.raw.get(schema.name, {}), self._given(schema.name)
        if not isinstance(written, dict):
            raise Bad(self.where + pointer(schema.name), "expected an object")
        raw = written.get(f, _NONE)
        free = raw["$free"] if isinstance(raw, dict) and "$free" in raw else None
        if free is not None and (len(raw) > 1 or not isinstance(free, dict)):
            raise Bad(at, "expected {\"$free\": {…}} and nothing beside it")
        in_robot = self.robot is not None and self.section in self.model.instances  # a type, as a robot has it
        stated = in_robot and (schema.name in self.raw or self.model.owner[self.section] == schema.name)
        if stated and f not in given and self.model.plain(self, schema, f):
            return self.model.space.element(self.section, self.id)._get(schema, f)
        literal = self.section not in self.model.instances
        if free is not None:
            if self.section not in self.model.instances:
                raise Bad(at, "only a type can leave a field free")
            kind = spec.type.kind
            if kind not in ("real", "integer", "bool", "enum", "string"):
                raise Bad(at, "only a single number, bool or string can be left free")
            for k in free:
                if k not in _KNOB - {"type"}:
                    raise Bad(at, f"unknown entry '{k}'")
            check_range({"values": list(spec.type.values), **free} if kind == "enum" else free, kind, at)
        if f in given and (free is not None or spec.settable):
            raw, at, literal = given[f], self.instance.where + pointer(schema.name, f), True
        elif free is not None:
            raw, literal = free["default"], True
        elif raw is _NONE:
            if not self._applies(schema) or spec.optional:
                raise Missing(f"{at} is not stated")
            if not spec.has_default:
                if self.instance and schema.name not in self.raw:
                    raise Bad(self.instance.where + pointer(schema.name), f"its type '{self.id}' has no {schema.name} data")
                raise Bad(at, "required, but missing")
            raw, literal = spec.default, True
        v = self._read(spec.type, raw, at, [spec.raw], literal)
        if free is not None:
            in_range(free, v, at)
        return v

    def _read(self, t: Type, raw, at: str, limits: list, literal: bool, change: bool = True,
              beside: Optional[dict] = None, entries: Optional[dict] = None):
        """One value checked against its type, its expressions worked out.

        - `limits`: the declarations whose `min`, `max`, `unique` and `plain` hold here.
        - `literal`: refuse expressions: only the space's types hold any.
        - `change`: let schemas change it (§14.4).
        - `beside`, `entries`: the class entries already read, and their declarations, for a type written `x@entry`.
        """
        kind = t.kind
        if kind in ("real", "integer", "bool", "string", "enum", "file"):
            if X.is_expr(raw):
                if literal:
                    raise Bad(at, "only the data on the space's types holds expressions")
                if any(d.get("plain") for d in limits):
                    raise Bad(at, "expected a plain value, not an expression")
                raw = self._evaluate(raw, at)
            v = scalar("string" if kind in ("enum", "file") else kind, raw, at)
            if kind == "file" and v not in table(self.model.space.raw.get("files")):
                raise Bad(at, f"{v!r} is not in the space's files table")
            if kind == "enum" and v not in t.values:
                raise Bad(at, f"{v!r} is not one of {', '.join(t.values)}")
            if kind in ("real", "integer"):
                for d in limits:
                    in_range({k: d[k] for k in ("min", "max") if k in d}, v, at)
            return v
        if kind == "value":
            d = self.model.schemas[t.owner].value_types[t.name]
            if "is" in d:
                v = self._read(d["is"].type, raw, at, [*limits, d["is"].raw], literal, change)
            else:
                if not isinstance(raw, dict):
                    raise Bad(at, f"expected {t.name}, got {raw!r}")
                for k in raw:
                    if k not in d["class"]:
                        raise Bad(at, f"{t.name} has no entry '{k}'")
                v = {}
                for f, spec in sorted(d["class"].items(), key=lambda e: bool(e[1].type.beside)):  # pointers before what is beside them
                    if f in raw or spec.has_default:
                        v[f] = self._read(spec.type, raw.get(f, spec.default), at + pointer(f), [spec.raw],
                                          literal or f not in raw, change, v, d["class"])
                    elif spec.optional:
                        v[f] = None
                    else:
                        raise Bad(at + pointer(f), "required, but missing")
                v = {f: v[f] for f in d["class"]}
            if "check" in d and self._to_check() and (said := self.model.said_of(self.model.schemas[t.owner], d["check"], v, at)):
                raise Bad(at, "; ".join(said))
            return self._changed(t, v, at, limits) if change else v
        if kind in ("list", "array", "select", "pick"):
            if not isinstance(raw, list) or kind == "array" and len(raw) != t.size:
                raise Bad(at, f"expected a list{f' of {t.size}' if kind == 'array' else ''}, got {raw!r}")
        if kind in ("list", "array"):
            v = [self._read(t.of, x, f"{at}/{i}", limits, literal, change) for i, x in enumerate(raw)]
            if any(d.get("unique") for d in limits) and any(x in v[:i] for i, x in enumerate(v)):
                raise Bad(at, "an entry is listed twice")
            return v
        if kind == "map":
            if not isinstance(raw, dict):
                raise Bad(at, f"expected a map, got {raw!r}")
            out = {}
            for k, x in sorted(raw.items()):  # the hash ignores the order of a map, so nothing may depend on it
                if t.key is None and not ID.fullmatch(k):
                    raise Bad(at, f"{k!r} is not a name: letters, digits, '_' and '-'")
                k = k if t.key is None else self._read(t.key, k, at, [], True)
                out[k] = self._read(t.of, x, at + pointer(k), limits, literal, change)
            return out
        if kind == "ref":
            self._target(t, raw, at)
            return raw
        if kind == "select":
            return self._pick(raw, {"": list(self.model.types[t.name])}, t.name, at)
        # item, pick: a named part of this element, or of the one a neighbouring entry points at
        holders = [self]
        if t.beside:
            other = beside.get(t.beside)
            if other is None:
                raise Bad(at, f"needs '{t.beside}' beside it")
            section = entries[t.beside].type.name
            holders = ([self._whole(section).element(section, other)] if kind == "item" else
                       [self.model.types[section][i] for i in other])
        parts = {h.id: h.items(t.owner, t.name) for h in holders}
        if kind == "pick":
            return self._pick(raw, parts, t.name, at)
        have = next(iter(parts.values()))
        if not isinstance(raw, str) or raw not in have:
            of = f" on '{holders[0].id}'" if t.beside else ""
            raise Bad(at, f"there is no {t.name} {raw!r}{of} (there is {', '.join(have) or 'none'})")
        return raw

    def _to_check(self) -> bool:
        """Whether the `check` of a value type has to run on the value being read."""
        return self.robot is None or self.robot.checked and not (self._seen is not None and self._seen.sure)

    @staticmethod
    def _pick(patterns: list, pools: dict, what: str, at: str) -> list:
        """The names patterns match, in order. Every pattern matches something, and something matches in every pool."""
        hits = {}
        for p in patterns:
            if not isinstance(p, str):
                raise Bad(at, f"expected a pattern, got {p!r}")
            try:
                got = [n for names in pools.values() for n in names if matches(p, n)]
            except re.error as e:
                raise Bad(at, f"pattern {p!r}: {e}") from e
            if not got:
                raise Bad(at, f"pattern {p!r} matches no {what}")
            hits.update(dict.fromkeys(got))
        for holder, names in pools.items():
            if not any(n in hits for n in names):
                raise Bad(at, f"no {what} of '{holder}' matches" if holder else f"matches no {what}")
        return list(hits)

    def _whole(self, section: str) -> "Whole":
        """What holds a section: the space its types, the robot its instances."""
        if section in self.model.instances:
            return self.model.space
        if self.robot is None:
            raise NeedsRobot(f"{self.where}: '{section}' are known only in a robot")
        self.model.reads(BEYOND)
        return self.robot

    def _target(self, t: Type, raw, at: str) -> "Element":
        pool = self._whole(t.name)._sections[t.name]
        if not isinstance(raw, str) or raw not in pool:
            raise Bad(at, f"there is no {raw!r} in {t.name}")
        return pool[raw]

    def items(self, owner: str, item: str) -> list[str]:
        """The names of this element's parts of one sort, such as its ports: those a field declares with `names`."""
        schema = self.model.schemas[owner]
        for el in (self, self.type):
            for f, spec in schema.on.get(el.section, {}).items() if el else ():
                if spec.names == item:
                    try:
                        return el._names(schema, f)
                    except Missing:
                        return []
        return []

    def _names(self, schema: Schema, f: str) -> list[str]:
        """The names in a map. They are read as written, without its values: those may wait for a robot, or read the names."""
        spec, given = schema.on[self.section][f], self._given(schema.name)
        raw = given[f] if spec.settable and f in given else table(self.raw.get(schema.name)).get(f)
        if not spec.derive and spec.type.kind == "map" and isinstance(raw, dict) and all(ID.fullmatch(k) for k in raw):
            return sorted(raw)
        return list(self._get(schema, f))

    def _changed(self, t: Type, v, at: str, limits: list):
        """`v` after the schemas that change its type (§14.4). Two schemas changing one value is refused."""
        for schema in self.model.changers.get((t.owner, t.name), ()):
            name = schema.changes[(t.owner, t.name)]
            if self.instance is not None and at.startswith(self.instance.where):
                self.model.reads(BEYOND)  # the change is told a place that no other robot has
            new = self.model.step(("change", schema.name, name, self.section),
                                  self._python, schema, name, at, copied(v), self._reads(schema), at)
            if new is None or new == v:
                continue
            for path, by in self._changed_by.items():
                if by != schema.name and (path == at or path.startswith(at + "/") and _within(v, path[len(at):]) != _within(new, path[len(at):])):
                    raise Bad(path, f"schemas '{by}' and '{schema.name}' both change this value")
            self._changed_by[at] = schema.name
            try:
                v = self._read(t, self._stated(t, new), at, limits, literal=True, change=False)
            except Bad as e:
                raise Bad(e.problem.pointer, f"after the change by schema '{schema.name}': {e.problem.message}") from e
        return v

    def _stated(self, t: Type, v):
        """What Python gave, with the optional entries it says are `None`, as it reads them, left out."""
        if t.kind == "value":
            d = self.model.schemas[t.owner].value_types[t.name]
            if "is" in d:
                return self._stated(d["is"].type, v)
            if isinstance(v, dict):
                return {k: self._stated(d["class"][k].type, x) if k in d["class"] else x for k, x in v.items()
                        if x is not None or k not in d["class"] or not d["class"][k].optional}
        elif t.kind in ("list", "array") and isinstance(v, (list, tuple)):
            return [self._stated(t.of, x) for x in v]
        elif t.kind == "map" and isinstance(v, dict):
            return {k: self._stated(t.of, x) for k, x in v.items()}
        return v

    def _reads(self, schema: Schema) -> "Reads":
        return (Reads if self.model.watch.on_step is None else ToldReads)(self, schema)

    def _python(self, schema: Schema, name: str, at: str, *args):
        watch = self.model.watch
        watch.tell(("python", schema.name, name, self.section))
        try:
            return getattr(schema.code, name)(*args)
        except Missing as e:  # its own fault, not a value that is left out
            raise Bad(at, f"{schema.name}.{name} failed: {e}") from e
        except (Bad, NeedsRobot, Unavailable, NotFinished, RecursionError):
            raise
        except Exception as e:  # without checks, a schema's Python may meet a value that its checks would have refused
            if self.robot is None or self.robot.checked:
                raise
            raise Bad(at, f"{schema.name}.{name} failed: {type(e).__name__}: {e}") from e
        finally:
            watch.tell()

    # --- expressions ---
    def _evaluate(self, text: str, at: str, bare: bool = False):
        """The value of a string with `${…}` in it, or of one `bare` expression."""
        if "_cdrf_" in text:
            self.model.reads(BEYOND)  # it may read what the core put there for its own use, such as which robot this is
        try:
            if bare:
                tree = X.parse(text)
            scope, prelude = self._scope(self.model.names_in(text, bare), at)
            options = {"prelude": prelude, "given": {"_cdrf_ref": self.ref}, "callbacks": self.model.callbacks}
            return self.model.starlark(lambda ex: X.evaluate(tree, scope, text, execution=ex, **options) if bare
                                       else X.value(text, scope, execution=ex, **options))
        except X.ExprError as e:
            raise Bad(at, f"in expression {text!r}: {e}") from e

    def _scope(self, reads: Iterable[str], at: str) -> tuple[dict, str]:
        """The values the names of an expression read (§3.2), and the Starlark the schemas' functions need."""
        scope, prelude = {}, ""
        for name in reads:
            root, *rest = name.split(".")
            try:
                if root in (self.raw.get("features") or {}):
                    scope[root] = self.feature(root)
                elif root in (self.model.space.raw.get("parameters") or {}):
                    scope[root] = self.parameter(root)
                elif root in self.model.reading.in_space and rest:
                    if root in self.model.schemas and rest[0] in self.model.schemas[root].functions:
                        if not prelude:
                            prelude = _VIEW + "_cdrf_here = _cdrf_view(_cdrf_ref)\n"
                        call = f"_cdrf_{root}_{rest[0]}"
                        if call not in prelude:
                            prelude = f'load("{root}", {call}="{rest[0]}")\n' + prelude
                        scope[f"{root}.{rest[0]}"] = X.Source(f"lambda *a, **k: {call}(_cdrf_here, *a, **k)")
                    else:
                        scope[f"{root}.{rest[0]}"] = self.field(f"{root}.{rest[0]}")
                elif (target := self._across(root)) is not None:
                    if not rest:
                        raise Bad(at, f"'{root}' is an element: read something of it, such as {root}.<feature>")
                    if rest[0] in self.model.reading.in_space and len(rest) > 1:
                        self.model.reads_of(self.instance, target, "field", ".".join(rest[:2]))
                        scope[".".join([root, *rest[:2]])] = target.field(".".join(rest[:2]))
                    else:
                        self.model.reads_of(self.instance, target, "feature", rest[0])
                        scope[f"{root}.{rest[0]}"] = target.feature(rest[0])
            except (Bad, NeedsRobot, Unavailable):
                raise
            except ValueError as e:
                raise Bad(at, f"reads '{name}': {e}") from e
        return scope, prelude

    def _across(self, name: str) -> Optional["Element"]:
        """The element an expression on a type reads through `name`: one that an instance's field with `reads` points at,
        such as the part at one end. Known only in a robot."""
        for schema, f, item in self.model.across.get(self.section, ()):
            if name not in self.items(*item):
                continue
            if self.instance is None:
                raise NeedsRobot(f"{self.where}: '{name}' is known only in a robot")
            spec = schema.on[self.instance.section][f]
            pointed = self.instance._get(schema, f).get(name)
            self.model.reads((join, 0) if (join := self.model.join(self.instance)) is not None else BEYOND)
            if pointed is None:
                raise Bad(self.instance.where + pointer(schema.name, f), f"'{name}' is not given")
            for k, entry in self.model.schemas[spec.type.of.owner].value_types[spec.type.of.name]["class"].items():
                if entry.type.kind == "ref" and pointed[k] is not None:
                    whole = self.robot if entry.type.name in self.model.types_of else self.space
                    return whole._sections[entry.type.name][pointed[k]]  # it is there, or the field had no value
        return None


def _within(v, path: str):
    """The part of `v` at a JSON Pointer, or `None`."""
    for k in path.split("/")[1:]:
        k = k.replace("~1", "/").replace("~0", "~")
        try:
            v = v[int(k)] if isinstance(v, list) else v[k]
        except (KeyError, IndexError, TypeError, ValueError):
            return None
    return v


class Whole(Element):
    """A robot (`section` is `"robot"`) or the space (`"space"`): an element that holds sections of others.

    - `checked`: `False` for a robot that was read with `check=False`.
    """
    _keys = itertools.count(1)

    def __init__(self, model, section, id, raw, where):
        super().__init__(model, section, id, raw, where=where)
        self._sections: dict[str, dict[str, Element]] = {}
        self._alone: dict[tuple, Element] = {}
        self._noted: list[Element] = []  # the types that have notes
        self._answers: list[tuple] = []  # (element, what, what it read) of each answer that may be remembered of a join
        self.key = next(self._keys)
        self.checked = True

    def alone(self, section: str, id: str) -> Element:
        """In a robot: a type of a kind without instances, with this robot's parameters."""
        if (section, id) not in self._alone:
            t = self.model.space.element(section, id)
            new = self._alone[section, id] = Element(self.model, section, id, t.raw, self, where=t.where)
            self.model.recognise(new)
        return self._alone[section, id]

    def elements(self, section: str, types: Optional[Iterable[str]] = None) -> list[Element]:
        """The elements of one section, a robot's in file order and the space's by name; `types` keeps those whose type matches a pattern."""
        if section not in self._sections:
            raise ValueError(f"{'a robot' if self.robot else 'the space'} has no section '{section}'")
        all_ = list(self._sections[section].values())
        if types is None:
            return all_
        if isinstance(types, str):
            raise ValueError("types is a list of patterns")
        kind = section if self.robot is None else self.model.types_of[section]
        chosen = self._pick(list(types), {"": list(self.model.types[kind])}, kind, self.where)
        return [e for e in all_ if (e.type or e).id in chosen]

    def element(self, section: str, id: str) -> Element:
        if self.robot is not None and section in self.model.alone:
            return self.alone(section, id)
        if section not in self._sections:
            raise ValueError(f"{'a robot' if self.robot else 'the space'} has no section '{section}'")
        if id not in self._sections[section]:
            raise ValueError(f"there is no {id!r} in {section}")
        return self._sections[section][id]


class Reads:
    """What a schema's Python gets instead of an `Element`: the same members, limited to what the schema builds on, and `file`."""

    def __init__(self, element: Element, schema: Schema):
        self._e, self._s = element, schema
        self.id, self.section = element.id, element.section

    def _wrap(self, e):
        return None if e is None else type(self)(e, self._s)

    def _allowed(self, owner):
        if owner != self._s.name and owner not in self._s.builds_on:
            raise ValueError(f"schema '{self._s.name}' reads '{owner}', which it does not build on")

    @property
    def type(self):
        return self._wrap(self._e.type)

    @property
    def robot(self):
        if self._e.robot is None:
            raise NeedsRobot(f"{self._e.where}: there is no robot yet")
        self._e.model.reads(BEYOND)
        return self._wrap(self._e.robot)

    @property
    def space(self):
        return self._wrap(self._e.space)

    def feature(self, name, default=_NONE):
        return self._e.feature(name, default)

    def parameter(self, name):
        return self._e.parameter(name)

    def field(self, name, default=_NONE):
        self._allowed(name.partition(".")[0])
        return self._e.field(name, default)

    def elements(self, section, types=None):
        self._allowed(self._e.model.owner.get(section))
        return [self._wrap(e) for e in self._e.elements(section, types)]

    def element(self, section, id):
        self._allowed(self._e.model.owner.get(section))
        return self._wrap(self._e.element(section, id))

    def file(self, path) -> bytes:
        """The contents of a file in the space's files table, as its hash there says they are."""
        files = self._e.model.reading.files
        if files is None:
            raise NoFolder(f"{self._e.where}: {self._s.name}", path)
        return files[path]


class ToldReads(Reads):
    """`Reads` that tells `Diagnostics.on_step` while the core answers, so that the time is not the schema's. A class of its own,
    so that it costs nothing when nobody listens."""


def _told(name: str, f):
    def answer(self, *args, **more):
        watch = self._e.model.watch
        watch.tell(("answer", "", name, self.section))
        try:
            return f(self, *args, **more)
        finally:
            watch.tell()
    return answer


for _name, _f in vars(Reads).items():
    if not _name.startswith("_"):
        setattr(ToldReads, _name, property(_told(_name, _f.fget)) if isinstance(_f, property) else _told(_name, _f))


# --- a file, read ---------------------------------------------------------------------------------------------------
class Model:
    """A CDRF file, read and checked. Made by `cdrf.read`.

    - `space`: the space, an element that holds the types.
    - `robots`: name → robot, an element that holds the instances.
    - `schemas`: name → `Schema`, those the file is read with, each after what it builds on.
    - `notes`: what was not read or could not be checked, and why.
    - `raw`: the file's JSON.
    - `settings`: the `Settings` it is read with, fixed while it is open.

    It belongs to one thread: reading a robot or a value works on what the others share.
    """

    def __init__(self, raw: dict, reading: Reading, settings: Optional[Settings] = None, watch: Optional[Watch] = None):
        """`watch`: what the loading of the space is already under, since reading its files is part of it."""
        self.settings = settings or Settings()
        limits = self.settings.check_limits
        on_step = self.settings.diagnostics.on_step
        self.watch = watch or Watch(limits, limits.seconds_to_load, "/space", on_step=on_step)  # of what is being done now
        self.raw, self.reading, self.schemas, self.notes = raw, reading, reading.used, list(reading.notes)
        self.owner: dict[str, str] = {}         # section → the schema that declares it
        self.instances: dict[str, Optional[str]] = {}  # section of types → section of instances
        self.kinds: dict[str, str] = {}         # kind → section of types
        self.across: dict[str, list] = {}       # section of types → (schema, instance field, the items that key it)
        self.changers: dict[tuple, list[Schema]] = {}
        self._live = weakref.WeakValueDictionary()
        self._raised: Optional[Exception] = None
        self._plain: dict = {}
        self._same: dict = {}
        self._names: dict[tuple, list[str]] = {}
        self._execution: Optional[Execution] = None  # of the run being done now
        self._kept: Optional[tuple[tuple, Execution]] = None  # the one that later runs go on with, and the limits it is for
        self._hash: Optional[str] = None
        self._memory: Optional[Memory] = None
        self.verify = self.settings.diagnostics.verify_remembered
        self._read_now: Optional[set] = None       # what the result being worked out has read, when that is noted
        self._read_by_rule: list[set] = []         # the same for each element a rule is running on
        self._rule_on: list[Element] = []          # those elements, when they are instances
        self.callbacks = {"_cdrf_ask": self._ask}
        for s in self.schemas.values():
            for kind, k in s.kinds.items():
                self.kinds[kind] = k["types"]
                self.instances[k["types"]] = k.get("instances")
                self.owner.update({sec: s.name for sec in (k["types"], k.get("instances")) if sec})
            for t in s.changes:
                self.changers.setdefault(t, []).append(s)
        self.types_of = {i: t for t, i in self.instances.items() if i}
        self.alone = [t for t, i in self.instances.items() if not i]  # sections of types that have no instances
        for s in self.schemas.values():
            for sec, fields in s.on.items():
                for f, spec in fields.items():
                    if spec.reads:
                        key = spec.type.key
                        self.across.setdefault(self.types_of[sec], []).append((s, f, (key.owner, key.name)))
        if self.settings.speed.remember != "nothing":
            self._memory = Memory(self, self.settings.speed)
        self.joins = self._memory is not None and self.settings.speed.remember_joins and bool(self.across)
        self.space = Whole(self, "space", str(raw["space"].get("name", "")), raw["space"], "/space")
        self.robots: dict[str, Whole] = {}
        problems: list[Problem] = []
        try:
            self.step(("space", "", "the space's data", ""), self._check_space, problems)
        except RecursionError:
            raise ValidationError([Problem("/space", "values depend on each other in too long a chain")]) from None
        except NotFinished as e:
            raise NotFinished(e.stops, problems) from None
        self.watch = Watch(limits, on_step=on_step)  # for a value asked for later: each is work of its own
        found: list[Problem] = []
        stops: list[Stop] = []
        for name, r in raw.get("robots", {}).items():
            if stops and stops[-1].reason == CANCELLED:
                stops.append(Stop(pointer("robots", name), CANCELLED, robot=name))
                continue
            try:
                self.robots[name] = self.robot(r, name)
            except ValidationError as e:
                found += e.problems
            except NotFinished as e:  # which says nothing about the others
                found += e.problems
                stops += e.stops
        if stops:
            raise NotFinished(stops, found)
        if found:
            raise ValidationError(found)

    @property
    def types(self) -> dict[str, dict[str, Element]]:
        return self.space._sections

    @property
    def space_hash(self) -> str:
        """The space's identity (§12). Raises `Unavailable` when a schema it names has no definition here."""
        if self._hash is None:
            self._hash = space_hash(self.space.raw, self.reading)
        return self._hash

    @property
    def partial_hash(self) -> Optional[PartialHash]:
        """What there is instead when `space_hash` is unavailable, marked as partial; else `None`."""
        return partial_hash(self.space.raw, self.reading)

    def plain(self, el: Element, schema: Schema, f: str) -> bool:
        """Whether a field of a type is the same in every robot: it holds no expression, nothing changes it, and it points
        at no instance and at no item an instance may set."""
        key = (el.section, el.id, schema.name, f)
        if key not in self._plain:
            self._plain[key] = (not self._varies(schema.on[el.section][f].type, set())
                                and "${" not in json.dumps(table(el.raw.get(schema.name)).get(f)))
        return self._plain[key]

    def _varies(self, t: Type, seen: set) -> bool:
        """Whether one written value of a type may read differently in two robots: it holds a type that a schema changes, or
        a pointer to an instance or its items."""
        if t.kind in ("ref", "item") or t.kind == "pick" and not t.beside or t.kind == "value" and (t.owner, t.name) in self.changers:
            return True
        if t.kind == "value" and (t.owner, t.name) not in seen:
            seen.add((t.owner, t.name))
            d = self.schemas[t.owner].value_types[t.name]
            return any(self._varies(s.type, seen) for s in (d["class"].values() if "class" in d else [d["is"]]))
        return any(self._varies(x, seen) for x in (t.of, t.key) if x is not None)

    def names_in(self, text: str, bare: bool) -> list[str]:
        """The names read by a string with `${…}` in it, or by one `bare` expression, in order. Only the space holds expressions,
        so what is kept here grows no larger than it."""
        if (text, bare) not in self._names:
            self._names[text, bare] = sorted(X.names(X.parse(text)) if bare else X.field_names(text))
        return self._names[text, bare]

    def step(self, part: Part, f, *args):
        """`f(*args)` as one step of the work, named in a `NotFinished`, with the limits checked after it."""
        watch = self.watch
        watch.enter(part)
        try:
            out = f(*args)
            watch.check()
            return out
        finally:
            watch.leave()

    # --- Starlark ---
    def starlark(self, run):
        """`run(execution)`, with the core's own errors coming through Starlark unharmed."""
        outer, outermost, watch = self._raised, self._execution is None, self.watch
        watch.tell(("run", "", "", ""))
        try:
            if outermost:
                self._execution = self._start_run()
            self._raised = None
            return run(self._execution)
        except (X.ExprError, StarlarkError):
            if isinstance(self._raised, (NeedsRobot, Unavailable, Bad)):
                raise self._raised from None
            raise
        finally:
            self._raised = outer
            if outermost:
                self._execution = None
            watch.tell()

    def _start_run(self) -> Execution:
        """What a new run of Starlark happens in: with the modules that earlier ones loaded, when they are loaded once."""
        # A robot may have limits of its own, and would hit some of these while loading a module. So they must be those the modules
        # were loaded under, for every setting of `load_modules` to stop the same runs.
        under = self._under()
        if self._kept is not None and self._kept[0] == under:
            self._kept[1].start(self.watch)
            return self._kept[1]
        new = Execution({s.name: s.source for s in self.schemas.values() if s.source}, watch=self.watch)
        if self.settings.speed.load_modules == "once":
            self._kept = under, new  # in place of the other, so that there is never more than one
        return new

    def _under(self) -> tuple:
        """The limits that decide which runs of Starlark are stopped, but for the time."""
        limits = self.watch.limits
        return limits.steps_per_run, limits.call_depth, limits.module_bytes, limits.modules

    def _ask(self, what: str, ref: dict, *args, **fallback):
        watch, outer, by = self.watch, self._read_now, ref.get("by")
        watch.tell(("answer", "", what, ref["section"]))
        if by is not None:
            self._read_now = self._read_by_rule[by]
        try:
            e = self._find(ref)
            if by is not None and self._rule_on:
                if what in ("field", "feature"):
                    self.reads_of(self._rule_on[by], e, what, *args)
                elif what == "element" and e.type is not None and args[0] in self.types_of:
                    join = self.join(self._rule_on[by])
                    self.reads(BEYOND if join is None or tuple(args) not in join.where else (join, join.where[tuple(args)]))
                    self._read_now = None  # which element that is, and no more of the robot
            answer = self._answer(what, e, args, fallback)
            if by is not None and answer and what in ("type", "robot", "space", "element", "elements"):
                for r in answer if what == "elements" else [answer]:
                    r["by"] = by  # what is asked of these counts for it too
            return answer
        except Exception as e:
            self._raised = e
            raise
        finally:
            self._read_now = outer
            watch.tell()

    def _find(self, ref: dict) -> Element:
        whole = self.space if ref["robot"] is None else self._live[ref["robot"]]
        if ref["section"] == whole.section:
            return whole
        if ref["of"] is not None:
            return whole.element(self.instances[ref["section"]], ref["of"]).type
        return whole.element(ref["section"], ref["id"])

    @staticmethod
    def _answer(what: str, e: Element, args: tuple, fallback: dict):
        if set(fallback) - {"default"}:
            raise ValueError(f"{what} takes only 'default'")
        if what == "type":
            return e.type.ref if e.type else None
        if what == "robot":
            if e.robot is None:
                raise NeedsRobot(f"{e.where}: there is no robot yet")
            e.model.reads(BEYOND)
            return e.robot.ref
        if what == "space":
            return e.space.ref
        if what == "elements":
            return [x.ref for x in e.elements(*args)]
        if what == "element":
            return e.element(*args).ref
        return getattr(e, what)(*args, **fallback)

    def said_of(self, schema: Schema, check: str, v, at: str) -> list[str]:
        """What a value type's `check` (§14.3) says is wrong with a value."""
        source = f'load("{schema.name}", _cdrf_check="{check}")\n_cdrf_check(_cdrf_value)'
        try:
            said = self.step(("check", schema.name, check, ""), self.starlark,
                             lambda ex: ex.evaluate(source, {"_cdrf_value": v}, {}, f"{schema.name}.{check}"))
        except StarlarkError as e:
            raise Bad(at, f"check {schema.name}.{check} failed: {e}") from e
        if not isinstance(said, list) or not all(isinstance(m, str) for m in said):
            raise Bad(at, f"check {schema.name}.{check} must return a list of strings, not {said!r}")
        return said

    def _run_rule(self, schema: Schema, check: str, elements: list[Element], problems: list) -> None:
        source = _VIEW + f'load("{schema.name}", _cdrf_rule="{check}")\n[_cdrf_rule(_cdrf_view(r)) for r in _cdrf_refs]'
        refs = [e.ref for e in elements]
        self._read_by_rule = read = [set() for _ in elements]
        on_joins = self.joins and elements[0].type is not None and self.types_of[elements[0].section] in self.across
        self._rule_on = elements if on_joins else []
        for i, e in enumerate(elements):
            if e._seen is not None or on_joins:
                refs[i]["by"] = i

        def run(some):
            return self.step(("rule", schema.name, check, elements[0].section), self.starlark,
                             lambda ex: ex.evaluate(source, {"_cdrf_refs": some}, self.callbacks, f"{schema.name}.{check}"))
        answers = None
        try:
            answers = run(refs)
        except NotFinished as e:
            if e.reason != TOO_MUCH_WORK or len(elements) == 1:
                raise
            self.watch.resume()  # the work limit is for one run, and this one was for many elements at once
        except (StarlarkError, NeedsRobot, Unavailable, Bad):
            pass
        if answers is None:  # find which ones, and let the others have their answer
            answers = []
            for i, e in enumerate(elements):
                try:
                    answers += run([refs[i]])
                except NeedsRobot as err:
                    if e.robot is not None:
                        problems.append(Problem((e.instance or e).where, f"rule {schema.name}.{check} could not be checked: {err}"))
                    answers.append([])
                except Unavailable as err:
                    self.note(f"{e.where}: rule {schema.name}.{check} was not checked: {err}")
                    read[i].add(BEYOND)  # so that it is not remembered as passed
                    answers.append([])
                except Bad as err:
                    problems.append(err.problem)
                    answers.append([])
                except StarlarkError as err:
                    problems.append(Problem(e.where, f"rule {schema.name}.{check} failed: {err}"))
                    answers.append([])
        for e, said in zip(elements, answers):
            at = (e.instance or e).where
            if not isinstance(said, list) or not all(isinstance(m, str) for m in said):
                problems.append(Problem(at, f"rule {schema.name}.{check} must return a list of strings, not {said!r}"))
            else:
                problems += [Problem(at, m) for m in said]
        for e, what in zip(elements, read):
            # Or the robot is refused, and leaves nothing.
            if e._seen is not None:
                e._seen.passed[schema.name, check] = what
                self.across_read(e, ("rule", schema.name, check), what)
            elif on_joins:
                e.robot._answers.append((e, ("rule", schema.name, check), what))

    # --- what is remembered ---
    def reads(self, *what) -> None:
        """The result being worked out reads these: see `remember.py` for what they can be."""
        if self._read_now is not None:
            self._read_now.update(what)

    def reads_of(self, x: Element, y: Element, what: str, name: str) -> None:
        """The result being worked out, which is about the join of an instance `x`, reads a field or feature of `y`: an instance
        or the type of one, and that is `x` or what it points at."""
        if self._read_now is None or (i := y.instance or y).type is None or not isinstance(name, str):
            return  # of the space, a type in it or a material, what is read is noted by itself
        join = self.join(x)
        if join is None or (n := join.where.get((i.section, i.id))) is None:
            return self.reads(BEYOND)
        self.reads((join, n))
        if what == "feature":
            if name in table(i.type.raw.get("features")):
                self.reads((join, n, "settings"))
            return
        owner, _, f = name.partition(".")
        schema = self.schemas.get(owner)
        if schema is None:
            return
        if y is i and f in schema.on.get(i.section, {}):
            self.reads((join, n, "own", owner, f))
        elif f in schema.on.get(i.type.section, {}) and not self.same_in_all(i.type, schema, f):
            self.reads((join, n, "settings"))

    def same_in_all(self, t: Element, schema: Schema, f: str) -> bool:
        """Whether a field has the same value, or none, on every instance of a type in every robot. A field that a robot may set
        has not, also where this robot leaves it."""
        key = (t.section, t.id, schema.name, f)
        if key not in self._same:
            fields, written = schema.on[t.section], table(t.raw.get(schema.name))
            stated = schema.name in t.raw or self.owner[t.section] == schema.name
            self._same[key] = (not fields[f].derive and not fields[f].settable and "$free" not in table(written.get(f))
                               and (stated or not any(spec.settable for spec in fields.values())) and self.plain(t, schema, f))
        return self._same[key]

    def join(self, x: Element) -> Optional[Join]:
        """An instance with what it points at, or `None` when that cannot be read."""
        if x._join is None:
            outer, self._read_now = self._read_now, None
            try:
                x._join = Join(x)
            except (Bad, NeedsRobot, Unavailable):
                pass  # it is found again where it is a problem
            except NotFinished as e:
                if e.reason in (CANCELLED, OUT_OF_TIME):
                    raise
                self.watch.resume()  # the same, for a limit on one run
            finally:
                self._read_now = outer
        return x._join

    def joined(self, e: Element, what: tuple) -> Optional[Answer]:
        """What is remembered of a join like this one: an answer about an instance, or about its type. `None` when there is none
        that is safe to use here."""
        x = e.instance or e
        if not self.joins or x.type is None or (x.section, x.type.id, what) not in self._memory.across:
            return None
        if (join := self.join(x)) is None:
            return None
        outer, self._read_now = self._read_now, None
        try:
            return self._memory.answer(join, what, e is x, self._under())
        finally:
            self._read_now = outer

    def across_read(self, t: Element, what: tuple, read: set) -> None:
        """A result of a type has read this. When some of that is across a join, the join may be remembered."""
        if read and self.joins and t.instance is not None and any(type(n) is tuple for n in read):
            t.robot._answers.append((t, what, read))

    def recognise(self, x: Element) -> None:
        """Note what the results of a type in a robot read from now on, and take over what is remembered of it."""
        if self._memory is None:
            return
        seen = self._memory.see(x)
        if seen.base is None and x.instance is not None:
            return  # nothing else reads it unnoticed, so its notes would serve nobody; those of a material do
        x._seen = seen
        x.robot._noted.append(x)
        if seen.base is not None and (known := self._memory.find(seen.base, x.robot, self._under())) is not None:
            seen.known = known
            if not self.verify:
                # Shared when nothing more will be worked out.
                x._values, seen.absent, seen.read_by = (map(dict, (known.values, known.absent, known.read_by)) if known.again else
                                                        (known.values, known.absent, known.read_by))

    def _passed(self, x: Element, what) -> bool:
        """Whether a rule or constraint on an element is remembered to have found nothing wrong."""
        if x._seen is not None and x._seen.known is not None and what in x._seen.known.passed:
            return True
        return self.joined(x, ("constraint", what) if isinstance(what, str) else ("rule", *what)) is not None

    def _check_type(self, problems: list, x: Element, schema: Schema, fields: Iterable[str]) -> None:
        """The values a type has of one schema, in a robot or the space, but for those that are remembered."""
        known = x._seen.known if x._seen is not None else None
        for f in fields if known is None or self.verify else known.again.get(schema.name, ()):
            key = schema.name, f
            if known is not None and self.verify and key in known.sure:
                self._same_again(x, schema, f, known.values.get(key, _NONE), known.absent.get(key))
            elif self.verify and (of_join := self.joined(x, ("value", *key))) is not None:
                self._same_again(x, schema, f, _NONE if of_join.absent is not None else of_join.value, of_join.absent)
            else:
                self._try(problems, x._get, schema, f, inside=x.where + pointer(schema.name, f) if x.robot else "")

    def _same_again(self, x: Element, schema: Schema, f: str, was, was_absent: Optional[str]) -> None:
        """`was`, `was_absent`: the value that is remembered, or why there was none; neither when only that it was fine."""
        v, why, at = _NONE, None, x.where + pointer(schema.name, f)
        try:
            v = x._get(schema, f)
        except Missing as e:
            why = str(e)
        except (Bad, NeedsRobot, Unavailable) as e:
            raise RememberedDiffers(f"{at}: was fine when it was remembered, and now: {e}") from e
        if was is not _NONE and v != was or was_absent is not None and why != was_absent:
            then, now = (repr(x) if x is not _NONE else "no value" for x in (was, v))
            raise RememberedDiffers(f"{at}: was {then} when it was remembered, and is now {now}")

    def _still_passes(self, what: str, problems: list) -> None:
        """`problems`: what a rule or constraint that is remembered to have passed finds now."""
        if problems:
            raise RememberedDiffers(f"{what} passed when it was remembered, and now: {problems[0]}")

    def note(self, text: str) -> None:
        if text not in self.notes:
            self.notes.append(text)

    # --- checks ---
    def _try(self, problems: list, f, *args, inside: str = ""):
        """`f(*args)`, its failure collected. What needs a robot or a schema outside the set is no failure. But a value
        `inside` a robot, named by its place, has nothing left to wait for: it would never be checked."""
        try:
            return f(*args)
        except Bad as e:
            problems.append(e.problem)
        except NeedsRobot as e:
            if inside:
                problems.append(Problem(inside, f"could not be worked out: {e}"))
        except (Missing, Unavailable):
            pass
        return None

    @staticmethod
    def _entries(problems: list, raw, allowed: Iterable[str], at: str) -> bool:
        if not isinstance(raw, dict):
            problems.append(Problem(at, "expected an object"))
            return False
        problems += [Problem(at, f"unknown entry '{k}'") for k in raw if k not in allowed]
        if allowed is not raw and "description" in allowed and not isinstance(raw.get("description", ""), str):
            problems.append(Problem(at + "/description", "expected text"))
        return True

    def _named(self) -> set[str]:
        return {*self.schemas, *self.reading.left_out}

    def _check_space(self, problems: list) -> None:
        raw = self.space.raw
        name = raw.get("name")
        if not isinstance(name, str) or not name or re.search(r"\s", name):
            problems.append(Problem("/space/name", "a space needs a name without spaces"))
        self._entries(problems, raw, {"name", "description", "schemas", "files", "parameters", "constraints",
                                      *self.instances, *self._named()}, "/space")
        if not isinstance(raw.get("constraints", []), list):
            problems.append(Problem("/space/constraints", "expected a list"))
        parameters = raw.get("parameters", {})
        if self._entries(problems, parameters, parameters, "/space/parameters"):
            for p, d in parameters.items():
                at = "/space" + pointer("parameters", p)
                self._try(problems, knob, d, at)
                if not NAME.fullmatch(p) or p in self.reading.in_space or p == "pi":
                    problems.append(Problem(at, "is not a name an expression can read, or is a schema's or 'pi'"))
        for section in self.instances:
            self.space._sections[section] = {}
            types = raw.get(section, {})
            if not self._entries(problems, types, types, f"/space/{section}"):
                continue
            for i, t in sorted(types.items()):  # the hash ignores the order of a map, so nothing may depend on it
                at = "/space" + pointer(section, i)
                if not TYPE_ID.fullmatch(i):
                    problems.append(Problem(at, f"{i!r} is not a type's name: letters, digits, '_', '-' and '/'"))
                if self._entries(problems, t, {"features", "description", *self._named()}, at):
                    self.space._sections[section][i] = Element(self, section, i, t, where=at)
                    self._check_features(problems, t, at)
        if problems:
            raise ValidationError(problems)
        types = [e for s in self.types.values() for e in s.values()]
        for e in (self.space, *types):
            self._check_blocks(problems, e)
        for e in types:
            self._check_across(problems, e)
        self._finish(problems, [self.space, *types])

    def _check_features(self, problems, raw, at) -> None:
        features = raw.get("features", {})
        if self._entries(problems, features, features, at + "/features"):
            for f, d in features.items():
                here = at + pointer("features", f)
                self._try(problems, knob, d, here)
                if not NAME.fullmatch(f):
                    problems.append(Problem(here, "is not a name an expression can read: letters, digits and '_'"))
                elif f in table(self.space.raw.get("parameters")) or f in self.reading.in_space or f == "pi":
                    problems.append(Problem(here, f"'{f}' is already a parameter, a schema or 'pi'"))

    def _check_across(self, problems, e: Element) -> None:
        """The names an expression reads other elements by clash with nothing else it reads."""
        taken = {*(e.raw.get("features") or {}), *(self.space.raw.get("parameters") or {}), *self.reading.in_space, "pi"}
        for schema, _, item in self.across.get(e.section, ()):
            for name in self._try(problems, e.items, *item) or ():
                if name in taken:
                    problems.append(Problem(e.where, f"{item[1]} '{name}' is already a feature, a parameter, a schema or 'pi'"))
                elif not NAME.fullmatch(name):
                    problems.append(Problem(e.where, f"{item[1]} '{name}' is not a name an expression can read: letters, "
                                                     "digits and '_'"))

    def _check_blocks(self, problems, e: Element) -> None:
        """Every entry known, and every value of its type."""
        for s in self.schemas.values():
            fields = s.on.get(e.section, {})
            of_type = s.on.get(e.type.section, {}) if e.type else {}
            if s.name in e.raw:
                at, block = e.where + pointer(s.name), e.raw[s.name]
                written = e.type.raw.get(s.name) if e.type else None
                free = {f for f, v in (written or {}).items() if isinstance(v, dict) and "$free" in v}
                may = {f for f, spec in of_type.items() if spec.settable or f in free}
                if not self._entries(problems, block, {*fields, *of_type}, at):
                    continue
                for f in block:
                    if f in fields and fields[f].derive:
                        problems.append(Problem(at + pointer(f), "is worked out, so a file cannot set it"))
                    elif f in of_type and f not in fields and f not in may:
                        problems.append(Problem(at + pointer(f), f"is fixed by the type '{e.type.id}'"))
                    elif f in fields and f in free:
                        problems.append(Problem(at + pointer(f), f"the type '{e.type.id}' leaves its own '{f}' free, "
                                                                 "and this element has a field of that name too"))
            for x, specs in ((e, fields), (e.type, of_type)):
                if specs:
                    self._check_type(problems, x, s, specs)

    def _finish(self, problems: list, elements: list[Element]) -> None:
        """Rules and constraints, once every value is of its type: they may rely on that."""
        if problems:
            raise ValidationError(problems)
        by_section: dict[str, list] = {}
        for e in elements:
            by_section.setdefault(e.section, []).append(e)
            if e.type:
                by_section.setdefault(e.type.section, []).append(e.type)
        for s in self.schemas.values():
            for section, check, always in s.rules:
                if section in by_section:
                    on = [e for e in by_section[section] if always or e._applies(s) or e.type and e.type._applies(s)]
                    if passed := [e for e in on if self._passed(e, (s.name, check))]:
                        on = [e for e in on if not self._passed(e, (s.name, check))]
                        if self.verify:
                            self._run_rule(s, check, passed, found := [])
                            self._still_passes(f"rule {s.name}.{check}", found)
                    if on:
                        self._run_rule(s, check, on, problems)
        in_robot = elements[0].robot is not None
        for i, c in enumerate(self.space.raw.get("constraints", [])):
            self._constraint(problems, c, f"/space/constraints/{i}", elements, in_robot)
        if problems:
            raise ValidationError(problems)

    def _constraint(self, problems, c, at, elements, in_robot) -> None:
        if not self._entries(problems, c, {"on", "expr", "description"}, at):
            return
        if not isinstance(c.get("expr"), str):
            problems.append(Problem(at, "needs an expression: 'expr'"))
            return
        targets = [elements[0]]
        if "on" in c:
            on = c["on"]
            if not isinstance(on, dict) or len(on) != 1 or next(iter(on)) not in self.kinds:
                problems.append(Problem(at + "/on", f"expected one kind of element ({', '.join(self.kinds) or 'none'}) and its types"))
                return
            (kind, patterns), = on.items()
            section = self.kinds[kind]
            if not isinstance(patterns, list):
                problems.append(Problem(at + pointer("on", kind), "expected a list of patterns"))
                return
            chosen = self._try(problems, self.space._pick, patterns, {"": list(self.types[section])}, section, at + pointer("on", kind))
            targets = [e.type or e for e in elements if (e.type or e).section == section and (e.type or e).id in (chosen or ())]
        for e in targets:
            if not self._passed(e, at):
                self._hold(problems, c, at, e, in_robot)
            elif self.verify:
                self._hold(found := [], c, at, e, in_robot)
                self._still_passes(f"the constraint at {at}", found)

    def _hold(self, problems: list, c: dict, at: str, e: Element, in_robot: bool) -> None:
        """Whether a constraint holds for one element."""
        here, name, outer = (e.instance or e).where, "", self._read_now
        self._read_now = read = None if e._seen is None else set()
        try:
            held = self.step(("constraint", "", at, e.section), e._evaluate, c["expr"], at + "/expr", True)
        except (Bad, NeedsRobot) as err:
            if isinstance(err, Bad):
                problems.append(err.problem)
            elif in_robot:
                problems.append(Problem(at + "/expr", f"could not be worked out: {err}"))
            return
        except Unavailable as err:
            self.note(f"{at} was not checked: {err}")
            return
        finally:
            self._read_now = outer
        if not isinstance(held, bool):
            problems.append(Problem(at + "/expr", f"must be true or false, not {held!r}"))
        elif not held and in_robot:  # a type at its defaults need not hold: only robots do
            if e.instance is None and e.section in self.alone:  # say in which robot
                here, name = e.robot.where, f"{e.id} "
            problems.append(Problem(here, name + "breaks the constraint " + c.get("description", c["expr"])
                                    + (f" ({c['expr']})" if "description" in c else "")))
        elif e._seen is not None:
            e._seen.passed[at] = read
            self.across_read(e, ("constraint", at), read)

    def robot(self, raw: dict, name: str = "robot", *, check: bool = True, check_limits: Optional[CheckLimits] = None) -> Whole:
        """One robot of this space, checked; `raw` as in the file's `robots`.

        Use it to try many robots in one space: the space is read and checked once.

        - `check`: `False` skips the schemas' rules, the space's constraints and the `check` of each value type, for a
          caller that makes only robots which keep them. Every value is still read and worked out, and one that is
          missing, malformed or out of its range is still refused. A robot that breaks a rule may then have wrong values
          without an error: a node joined to no root has no pose.
        - `check_limits`: in place of the settings', for this robot.

        Raises `ValidationError` with every problem found, and `NotFinished` when it hit a limit or was cancelled.
        """
        limits, outer = check_limits or self.settings.check_limits, self.watch
        at, problems = pointer("robots", name), []
        wrong_space: list[Problem] = []  # reported with the rest: a wrong hash hides nothing else
        self.watch = Watch(limits, where=at, robot=name, on_step=self.settings.diagnostics.on_step)
        try:
            return self.step(("robot", "", "the robot's data", ""), self._robot, raw, name, check, at, problems, wrong_space)
        except NotFinished as e:
            raise NotFinished(e.stops, wrong_space + problems) from None
        finally:
            self.watch = outer

    def _robot(self, raw: dict, name: str, check: bool, at: str, problems: list, wrong_space: list) -> Whole:
        self.watch.check()
        r = Whole(self, "robot", name, raw, at)
        r.robot, r.checked = r, check
        self._live[r.key] = r
        if bad := unusable(raw, at):
            raise ValidationError(bad)
        if not ID.fullmatch(name):
            problems.append(Problem(at, f"{name!r} is not a name: letters, digits, '_' and '-'"))
        if not self._entries(problems, raw, {"space", "description", "parameters", *self.types_of, *self._named()}, at):
            raise ValidationError(problems)
        self._check_space_ref(wrong_space, raw.get("space"), at + "/space")
        try:
            self._fill_robot(r, raw, at, problems)
        except ValidationError as e:
            raise ValidationError(wrong_space + e.problems) from None
        except RecursionError:
            raise ValidationError([*wrong_space, Problem(at, "values depend on each other in too long a chain")]) from None
        if wrong_space:
            raise ValidationError(wrong_space)
        if self._memory is not None:
            self._memory.keep(r._noted, self._under())
            self._memory.keep_joins(r._answers, self._under())
        return r

    def _fill_robot(self, r: Whole, raw: dict, at: str, problems: list) -> None:
        if self._entries(problems, raw.get("parameters", {}), self.space.raw.get("parameters", {}), at + "/parameters"):
            for p in raw.get("parameters", {}):
                self._try(problems, r.parameter, p)
        recognised = not problems  # by the values of its parameters, among others
        for section, types in self.types_of.items():
            r._sections[section] = {}
            held = raw.get(section, {})
            if not self._entries(problems, held, held, f"{at}/{section}"):
                continue
            for i, x in held.items():
                here = at + pointer(section, i)
                if not ID.fullmatch(i):
                    problems.append(Problem(here, f"{i!r} is not an id: letters, digits, '_' and '-'"))
                if not self._entries(problems, x, {"type", "features", "description", *self._named()}, here):
                    continue
                t = self.types[types].get(x["type"]) if isinstance(x.get("type"), str) else None
                if t is None:
                    problems.append(Problem(here + "/type", f"there is no type {x.get('type')!r} in {types}"))
                    continue
                e = r._sections[section][i] = Element(self, section, i, x, r, where=here)
                e.type = Element(self, types, t.id, t.raw, r, instance=e, where=t.where)
                if recognised:
                    self.recognise(e.type)
                if self._entries(problems, x.get("features", {}), t.raw.get("features", {}), here + "/features"):
                    for f in x.get("features", {}):
                        self._try(problems, e.feature, f)
        if problems:
            raise ValidationError(problems)
        inside = [e for s in r._sections.values() for e in s.values()]
        inside += [r.alone(section, i) for section in self.alone for i in self.types[section]]
        for e in (r, *inside):
            self._check_blocks(problems, e)
        if r.checked:
            self._finish(problems, [r, *inside])
        elif problems:
            raise ValidationError(problems)

    def _check_space_ref(self, problems, ref, at) -> None:
        if ref is None:
            problems.append(Problem(at, "a robot names its space: {name, hash}"))
            return
        if not self._entries(problems, ref, {"name", "hash", "path"}, at):
            return
        if ref.get("name") != self.space.id:
            problems.append(Problem(at + "/name", f"names the space {ref.get('name')!r}, and this one is {self.space.id!r}"))
        try:
            if ref.get("hash") != self.space_hash:
                problems.append(Problem(at + "/hash", f"names {ref.get('hash')}, and this space's hash is {self.space_hash}"))
        except Unavailable as e:
            self.note(f"{at}/hash was not checked: {e}")


def needs_robot(model: Model, fields: Iterable[str]) -> list[str]:
    """Which of `fields` can't be read from the types alone, as `"<section> <type>: <field>"`: they depend on the robot.

    For a generator that must know them before it builds anything (§14.7): a strict one refuses to start unless this is
    empty; a lenient one builds, and treats a robot that fails to read as invalid.
    """
    out = []
    for section in model.types.values():
        for e in section.values():
            for f in fields:
                try:
                    e.field(f, default=None)
                except NeedsRobot:
                    out.append(f"{e.section} {e.id}: {f}")
                except NoFolder:  # needs a file, not a robot
                    pass
    return out
