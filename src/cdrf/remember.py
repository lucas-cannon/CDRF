"""What an open space remembers of configured types, so that a later robot need not work it out again (`settings.Speed`).

A configured type is a type with one robot's settings filled in. It is recognised by the type, everything the robot sets on it,
and the value of each robot parameter that its results read. The id of the node or edge that has it, what that is joined to and
whether it is a root are no part of it.

What is safe to reuse is decided here and in the core, and no setting changes it:

- The core records what each result of a type reads. A result that read anything beyond its type, the space, the types of kinds
  without instances (such as materials) and the robot's parameters is worked out again in every robot. What another value read
  counts as read by whatever asked for that value.
- Only a valid robot leaves anything, so a failure is never remembered.
- What a robot that was not checked leaves is used only for others that are not checked.
- What was worked out under some limits is used only under the same or wider ones, so that the same runs are stopped.

The settings only say which of the rest is worth keeping.
"""
from __future__ import annotations

import json
from collections import OrderedDict
from typing import TYPE_CHECKING, Iterable, Optional

from .problems import table
from .settings import Speed

if TYPE_CHECKING:
    from .core import Element, Model, Whole
    from .schemas import Type

BEYOND = ""  # among the parameters a result read: it read something that is not safe to reuse. No parameter has this name.


class Known:
    """What is remembered of one configured type. It holds no element, and nothing in it changes.

    - `values`, `absent`: (schema, field) → its value, or why it has none. By the level of `Speed.remember`, all, some or none.
    - `read_by`: (schema, field) → the parameters that value read, for those that read any.
    - `sure`: the (schema, field)s whose values, kept or not, were fine and would be again.
    - `passed`: the rules and constraints that found nothing wrong and would not again.
    - `again`: schema → its fields that are neither in `values` nor in `absent`, in order.
    - `checked`, `under`: whether the robot it is from was checked, and the limits on its runs.
    """
    __slots__ = ("values", "absent", "read_by", "sure", "passed", "again", "checked", "under")

    def __init__(self, x: "Element", fields: dict, level: str, under: tuple, like: Optional["Known"]):
        """`fields`: each (schema, field) the type may have, in order, and whether Python works it out. `like`: another one of the
        same type. The two share what is the same in both, which takes half the memory."""
        seen = x._seen
        self.sure = frozenset(k for k in fields if BEYOND not in seen.read_by.get(k, (BEYOND,)))
        keep = [k for k, derived in fields.items() if k in self.sure and (level == "everything" or level == "results" and derived)]
        self.values = {k: x._values[k] for k in keep if k in x._values}
        self.absent = {k: seen.absent[k] for k in keep if k in seen.absent}
        self.read_by = {k: tuple(seen.read_by[k]) for k in keep if seen.read_by[k]}
        self.passed = frozenset(k for k, read in seen.passed.items() if BEYOND not in read)
        self.again = {}
        for schema, f in fields:
            if (schema, f) not in self.values and (schema, f) not in self.absent:
                self.again.setdefault(schema, []).append(f)
        self.checked, self.under = x.robot.checked, under
        for name in ("sure", "absent", "read_by", "passed", "again") if like is not None else ():
            if getattr(self, name) == getattr(like, name):
                setattr(self, name, getattr(like, name))


class Seen:
    """What the core notes of a type as the robot being read has it.

    - `base`: what it is recognised by, but for the parameters; `None` when it is not to be kept.
    - `said`: what the robot sets on it: `features`, and each schema's fields.
    - `known`: what was remembered of it, if anything.
    - `read_by`, `absent`, `passed`: as in `Known`, `BEYOND` included, and `passed` with what each one read.
    - `sure`: whether the field being read now is one of `known.sure`, so that its checks need not run.
    """
    __slots__ = ("base", "said", "known", "read_by", "absent", "passed", "sure")

    def __init__(self, base: Optional[tuple], said: dict):
        self.base, self.said, self.known = base, said, None
        self.read_by, self.absent, self.passed, self.sure = {}, {}, {}, False


class Memory:
    """The configured types one open space remembers.

    Each has a key: its `base`, and the values of the parameters that any robot with that base read. So a base's key may
    grow longer. What is kept under the short one is then no longer found, and is the first to go.
    """

    def __init__(self, model: "Model", speed: Speed):
        self.speed = speed
        self.kinds = {section: kind for kind, section in model.kinds.items()}
        self._may_set: dict[tuple, dict] = {}  # a type's (section, id) → schema → its fields that a robot may set
        self._latest: dict[tuple, Known] = {}  # the same → the one of that type that was kept last
        self._fields = {section: {(s.name, f): bool(spec.derive) for s in model.schemas.values()
                                  for f, spec in s.on.get(section, {}).items()} for section in model.instances}
        self.kept: OrderedDict[tuple, Known] = OrderedDict()  # the one used longest ago first
        self._names: dict[tuple, list] = {}                   # base → the parameters in its key, and how many of `kept` have it
        self._times: OrderedDict[tuple, int] = OrderedDict()  # of a type not kept → in how many robots it was seen

    # --- what the settings say is worth keeping ---
    def see(self, x: "Element") -> Seen:
        """The notes for a type of a robot that is being read, with what is remembered of it."""
        said = self._said(x)
        worth = x.id not in self.speed.never_remember and not _tuples(said) and (
            self.speed.remember_continuous or not _sets_continuous(x, said))
        return Seen((x.section, x.id, json.dumps(said, sort_keys=True) if said else "") if worth else None, said)

    def _said(self, x: "Element") -> dict:
        """What the robot sets on a type: the instance's features, and its entries for fields the type leaves free or settable.
        An instance may have a field of its own with the name of one of its type: an edge's ends are not its type's."""
        if x.instance is None:
            return {}
        raw = x.instance.raw
        if (may := self._may_set.get((x.section, x.id))) is None:
            may = self._may_set[x.section, x.id] = {
                s.name: {f for f, spec in s.on.get(x.section, {}).items()
                         if spec.settable or "$free" in table(table(x.raw.get(s.name)).get(f))} for s in x.model.schemas.values()}
        out = {"features": raw["features"]} if raw.get("features") else {}
        for name, block in raw.items():
            if name in may and isinstance(block, dict) and (mine := {f: v for f, v in block.items() if f in may[name]}):
                out[name] = mine
        return out

    def _worth(self, x: "Element", names: tuple) -> bool:
        """Whether to keep a type whose results read these parameters."""
        speed = self.speed
        if not speed.remember_continuous:
            given, declared = table(x.robot.raw.get("parameters")), x.model.space.raw["parameters"] if names else {}
            if any(n in given and _continuous(declared[n]) for n in names):
                return False
        if speed.remember_after == 1 and speed.should_remember is None:
            return True
        key = x._seen.base, tuple(x.robot.parameter(n) for n in names)
        times = self._times[key] = self._times.pop(key, 0) + 1
        if len(self._times) > speed.max_remembered:
            self._times.popitem(last=False)
        if times < speed.remember_after or speed.should_remember is not None and not speed.should_remember(
                self.kinds[x.section], x.id, json.loads(json.dumps(x._seen.said)), times):
            return False
        self._times.pop(key, None)
        return True

    # --- finding and keeping ---
    def find(self, base: tuple, robot: "Whole", under: tuple) -> Optional[Known]:
        """What is remembered of a type, when it is safe to use in this robot."""
        if (entry := self._names.get(base)) is None:
            return None
        key = base, tuple(robot.parameter(n) for n in entry[0])
        known = self.kept.get(key)
        if known is None or robot.checked and not known.checked or any(a > b for a, b in zip(known.under, under)):
            return None
        self.kept.move_to_end(key)
        return known

    def keep(self, types: Iterable["Element"], under: tuple) -> None:
        """Remember the types of a robot that turned out valid."""
        done = set()
        for x in types:
            seen, checked = x._seen, x.robot.checked
            if seen.base is None or seen.known is not None or seen.base in done or not checked and self.speed.remember == "checks":
                continue
            done.add(seen.base)
            own = set().union(*(read for read in (*seen.read_by.values(), *seen.passed.values()) if BEYOND not in read))
            if not self._worth(x, tuple(sorted(own))):
                continue
            entry = self._names.setdefault(seen.base, [(), 0])
            entry[0] = tuple(sorted(own.union(entry[0])))
            key = seen.base, tuple(x.robot.parameter(n) for n in entry[0])
            entry[1] += key not in self.kept
            of = x.section, x.id
            self.kept[key] = self._latest[of] = Known(x, self._fields[x.section], self.speed.remember, under, self._latest.get(of))
            self.kept.move_to_end(key)
            if len(self.kept) > self.speed.max_remembered:
                self._drop()

    def _drop(self) -> None:
        (base, _), _ = self.kept.popitem(last=False)
        self._names[base][1] -= 1
        if not self._names[base][1]:
            del self._names[base]


def _tuples(v) -> bool:
    """Whether some data holds a tuple. Python code may give a robot with one where a list belongs, which is refused; as text
    the two are the same."""
    if isinstance(v, dict):
        return any(_tuples(x) for x in v.values())
    return isinstance(v, tuple) or isinstance(v, list) and any(_tuples(x) for x in v)


def _continuous(declared: dict) -> bool:
    return declared["type"] == "real" and "values" not in declared


def _sets_continuous(x: "Element", said: dict) -> bool:
    """Whether the robot sets a real number with no fixed list of values on a type."""
    for name, block in said.items():
        if name == "features":
            declared = x.raw.get("features") or {}
            if any(f in declared and _continuous(declared[f]) for f in table(block)):
                return True
            continue
        for f, v in block.items():
            free = table(table(table(x.raw.get(name)).get(f)).get("$free"))
            if "values" not in free and _holds_real(x.model, x.model.schemas[name].on[x.section][f].type, v):
                return True
    return False


def _holds_real(model: "Model", t: "Type", v) -> bool:
    """Whether some data, as written for a type, holds a real number. What is not of the type is refused later."""
    if t.kind == "value":
        d = model.schemas[t.owner].value_types[t.name]
        return _holds_real(model, d["is"].type, v) if "is" in d else any(
            k in d["class"] and _holds_real(model, d["class"][k].type, x) for k, x in table(v).items())
    if t.kind in ("list", "array", "map"):
        return any(_holds_real(model, t.of, x) for x in (v.values() if isinstance(v, dict) else v if isinstance(v, list) else ()))
    return t.kind == "real"
