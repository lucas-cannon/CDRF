"""What an open space remembers of configured types and of joins, so that a later robot need not work it out again
(`settings.Speed`).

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

A join is an instance with what it points at, such as an edge with the nodes at its ends (`Join`). What is remembered of it are
single answers: that a rule on the instance found nothing wrong, and what a result of its type was that read across the join.
Such an answer is recognised by what the join is, and by what the answer read of it:

- Always by the types joined and by what each end says besides the node, such as its port.
- A rule on an instance sees ids, and could tell one from another without the core noticing. So it is also recognised by the ids
  of the instance and of what that points at. A result of a type sees none.
- A field that is the same on every instance of its type, such as the type of a port, adds nothing more. Any other adds
  everything the robot sets on that type, and the parameters that were read. A field of an instance's own adds its value.
- An answer that read anything else of the robot is worked out again in every robot.

The settings only say which of the rest is worth keeping.
"""
from __future__ import annotations

import json
from collections import OrderedDict
from typing import TYPE_CHECKING, Callable, Iterable, Optional

from .problems import Missing, NeedsRobot, Unavailable, table
from .settings import Speed

if TYPE_CHECKING:
    from .core import Element, Model, Whole
    from .schemas import Type

# What a result read is a set of notes. Each is one of:
# - the name of a parameter;
# - `BEYOND`: something that is not safe to reuse. No parameter has this name;
# - a tuple, for something across a join: the `Join`, the place of the element in its `parts`, and then nothing for what every
#   element of that type has, `"settings"` for the type as the robot sets it, or `"own", schema, field` for a field of the
#   instance's own.
BEYOND = ""


def within(read: Iterable) -> bool:
    """Whether a result of a type read nothing beyond it."""
    return all(type(n) is str and n != BEYOND for n in read)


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
        self.sure = frozenset(k for k in fields if within(seen.read_by.get(k, (BEYOND,))))
        keep = [k for k, derived in fields.items() if k in self.sure and (level == "everything" or level == "results" and derived)]
        self.values = {k: x._values[k] for k in keep if k in x._values}
        self.absent = {k: seen.absent[k] for k in keep if k in seen.absent}
        self.read_by = {k: tuple(seen.read_by[k]) for k in keep if seen.read_by[k]}
        self.passed = frozenset(k for k, read in seen.passed.items() if within(read))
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
    - `read_by`, `absent`, `passed`: as in `Known`, but with every note, and `passed` with what each one read.
    - `sure`: whether the field being read now is one of `known.sure`, so that its checks need not run.
    - `kept`: whether the type is remembered, now that the robot turned out valid.
    """
    __slots__ = ("base", "said", "known", "read_by", "absent", "passed", "sure", "kept")

    def __init__(self, base: Optional[tuple], said: dict):
        self.base, self.said, self.known = base, said, None
        self.read_by, self.absent, self.passed, self.sure, self.kept = {}, {}, {}, False, False


class Join:
    """An instance that points at others, such as an edge, as it is in one robot.

    - `parts`: the instance and each element it points at, once.
    - `where`: (section, id) → the place in `parts`.
    - `types`: what it is but for ids: its type, and under each name it points by, the type there and the rest of what it says,
      such as the port. Two names that point at one element are told from two that point at two.
    - `ids`: those of `parts`.
    """
    __slots__ = ("parts", "where", "types", "ids")

    def __init__(self, x: "Element"):
        model, entries = x.model, []
        self.parts, self.where = [x], {(x.section, x.id): 0}
        for schema, f, _ in model.across.get(x.type.section, ()):
            entry = schema.on[x.section][f].type.of
            try:
                given = x._get(schema, f)
            except Missing:
                given = {}
                entries.append((schema.name, f))  # which is not the same as having none
            for name, there in given.items():
                for k, spec in model.schemas[entry.owner].value_types[entry.name]["class"].items():
                    if spec.type.kind == "ref" and spec.type.name in model.types_of and there[k] is not None:
                        y = x.robot._sections[spec.type.name][there[k]]
                        n = self.where.setdefault((y.section, y.id), len(self.parts))
                        if n == len(self.parts):
                            self.parts.append(y)
                        entries.append((schema.name, f, name, k, n, y.type.id))
                    else:
                        entries.append((schema.name, f, name, k, repr(there[k])))
        self.types, self.ids = (x.section, x.type.id, tuple(entries)), tuple(y.id for y in self.parts)


class Answer:
    """What is remembered of a join: a value or why there is none, or, with neither, that a rule or constraint passed.

    - `read`: the notes of what it read, without the `Join`.
    - `checked`, `under`: as in `Known`.
    """
    __slots__ = ("value", "absent", "read", "checked", "under")

    def __init__(self, value, absent: Optional[str], read: frozenset, checked: bool, under: tuple):
        self.value, self.absent, self.read, self.checked, self.under = value, absent, read, checked, under

    def noted(self, join: Join) -> set:
        """The notes, for a join like the one it is from."""
        return {(join, 0), *(n if type(n) is str else (join, *n) for n in self.read)}


class Kept(OrderedDict):
    """What is remembered, the one used longest ago first. Each has a key: its base, which is what it is always recognised by,
    and the values of whatever else any with that base read. So a base's key may grow longer. What is kept under the short one
    is then no longer found, and is the first to go.

    - `names`: base → what else is in its key, and how many there are with it.
    """

    def __init__(self, most: int):
        super().__init__()
        self.most, self.names = most, {}

    def find(self, base: tuple, value: Callable, robot: "Whole", under: tuple):
        """What there is for a base, when it is safe to use in this robot. `value`: that of a name, or `None` when it has none."""
        if (entry := self.names.get(base)) is None:
            return None
        key = base, tuple(map(value, entry[0]))
        known = self.get(key)
        if known is None or robot.checked and not known.checked or any(a > b for a, b in zip(known.under, under)):
            return None
        self.move_to_end(key)
        return known

    def put(self, base: tuple, names: Iterable, value: Callable, known) -> None:
        entry = self.names.setdefault(base, [(), 0])
        entry[0] = tuple(sorted({*names, *entry[0]}, key=str))
        key = base, tuple(map(value, entry[0]))
        entry[1] += key not in self
        self[key] = known
        self.move_to_end(key)
        if len(self) > self.most:
            (base, _), _ = self.popitem(last=False)
            self.names[base][1] -= 1
            if not self.names[base][1]:
                del self.names[base]



class Memory:
    """What one open space remembers: `kept`, its configured types, and `answers`, those about joins. `across` has the (section,
    type, question) of each answer that was ever kept, so that others need not be looked for."""

    def __init__(self, model: "Model", speed: Speed):
        self.speed = speed
        self.kinds = {section: kind for kind, section in model.kinds.items()}
        self._may_set: dict[tuple, dict] = {}  # a type's (section, id) → schema → its fields that a robot may set
        self._latest: dict[tuple, Known] = {}  # the same → the one of that type that was kept last
        self._fields = {section: {(s.name, f): bool(spec.derive) for s in model.schemas.values()
                                  for f, spec in s.on.get(section, {}).items()} for section in model.instances}
        self.kept, self.answers = Kept(speed.max_remembered), Kept(speed.max_remembered)
        self.across: set[tuple] = set()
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
        if self._continuous_given(x.robot, names):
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

    def _continuous_given(self, robot: "Whole", names: tuple) -> bool:
        """Whether the robot sets a continuous parameter among these, when such are not to be remembered."""
        if self.speed.remember_continuous or not names:
            return False
        given, declared = table(robot.raw.get("parameters")), robot.model.space.raw["parameters"]
        return any(n in given and _continuous(declared[n]) for n in names)

    # --- finding and keeping ---
    def find(self, base: tuple, robot: "Whole", under: tuple) -> Optional[Known]:
        """What is remembered of a type, when it is safe to use in this robot."""
        return self.kept.find(base, robot.parameter, robot, under)

    def keep(self, types: Iterable["Element"], under: tuple) -> None:
        """Remember the types of a robot that turned out valid."""
        done = {}
        for x in types:
            seen, checked = x._seen, x.robot.checked
            if seen.base is None or not checked and self.speed.remember == "checks":
                continue
            if seen.known is not None or seen.base in done:
                seen.kept = done.get(seen.base, True)
                continue
            own = tuple(sorted(set().union(*(read for read in (*seen.read_by.values(), *seen.passed.values()) if within(read)))))
            seen.kept = done[seen.base] = self._worth(x, own)
            if seen.kept:
                of = x.section, x.id
                self._latest[of] = Known(x, self._fields[x.section], self.speed.remember, under, self._latest.get(of))
                self.kept.put(seen.base, own, x.robot.parameter, self._latest[of])

    # --- joins ---
    @staticmethod
    def _base(join: Join, what: tuple, of_instance: bool) -> tuple:
        return what, join.types, join.ids if of_instance else None

    @staticmethod
    def _value(join: Join) -> Callable:
        """What a note is worth in the robot the join is in, or `None` when that cannot be told."""
        def value(note):
            if type(note) is str:
                return join.parts[0].robot.parameter(note)
            x, (sort, *field) = join.parts[note[0]], note[1:]
            if sort == "settings":
                return None if x.type._seen is None or x.type._seen.base is None else x.type._seen.base[2]
            try:
                return repr(x._get(x.model.schemas[field[0]], field[1]))
            except (Missing, NeedsRobot, Unavailable) as e:
                return type(e).__name__
        return value

    def answer(self, join: Join, what: tuple, of_instance: bool, under: tuple) -> Optional[Answer]:
        """What is remembered of a join like this one, when it is safe to use in its robot."""
        return self.answers.find(self._base(join, what, of_instance), self._value(join), join.parts[0].robot, under)

    def keep_joins(self, answers: Iterable[tuple], under: tuple) -> None:
        """Remember what a robot that turned out valid says of its joins, once its types are kept. `answers`: of each the element it
        is about, the question, and what the answer read. One that depends on the settings of a type is kept when that type is."""
        level = self.speed.remember
        for e, what, read in answers:
            x, (sort, *field) = e.instance or e, what
            join, of_instance = x._join, e is x
            if join is None or BEYOND in read or any(type(n) is tuple and n[0] is not join for n in read):
                continue
            notes = {n if type(n) is str else n[1:] for n in read if type(n) is str or len(n) > 2}
            if of_instance:  # what it points by is among what it is always recognised by
                notes -= {(0, "own", schema.name, f) for schema, f, _ in x.model.across[x.type.section]}
            else:
                notes.add((0, "settings"))
            value = absent = None
            if sort == "value":
                # A field of an instance's own is not looked at before its turn, so a value that needs one is not remembered.
                if any(n[1] == "own" for n in notes if type(n) is tuple) or not (
                        level == "everything" or level == "results" and self._fields[e.section][tuple(field)]):
                    continue
                value, absent = e._values.get(tuple(field)), e._seen.absent.get(tuple(field))
            if any(type(n) is tuple and n[1] == "settings" and not _kept(join.parts[n[0]].type) for n in notes) or (
                    self._continuous_given(x.robot, tuple(n for n in notes if type(n) is str))):
                continue
            self.across.add((x.section, x.type.id, what))
            self.answers.put(self._base(join, what, of_instance), notes, self._value(join),
                             Answer(value, absent, frozenset(notes), x.robot.checked, under))


def _kept(t: "Element") -> bool:
    return t._seen is not None and t._seen.kept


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
