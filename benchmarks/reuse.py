"""What is left of a robot's time when all that is settled by a configured type is remembered. Used by `time_rules.py`.

A configured type is a node or edge type with one robot's settings filled in. It is recognised by its type, what the instance
sets on it, and the value of each robot parameter it read. This is a way to measure, not a proposal: it swaps parts of the core
in this process only.

The core now remembers types itself (`cdrf/remember.py`). This stays for what it does with joins, and to compare with. It needs a
space opened with `Speed(remember="nothing")`.

- Remembered, once a valid robot had it: the type's values, which of its fields have none, its derived values, the checks on
  them, the rules on types and the constraints on types, and that its features are in range. The same for types without
  instances, such as materials.
- Not remembered: a value, rule or constraint that read anything beyond the type, such as the part across a join. The core sees
  that and does it again in each robot.
- With `joins`, also each rule on an instance that read only its own type and the types of the parts it points at.
- Left out altogether: remembering anything of a robot that failed, values an edge type reads across a join, and any limit
  on memory.
"""
from __future__ import annotations

import json
from contextlib import contextmanager

from cdrf.core import ID, Element, Model, Reads, Whole
from cdrf.problems import Missing, NeedsRobot, Problem, Unavailable, ValidationError, pointer, table

BEYOND = ""  # among the parameters a value read: it read more than its type
GET, PARAMETER, WHOLE, EVALUATE, ASK, ALONE, FINISH = (
    Element._get, Element.parameter, Element._whole, Element._evaluate, Model._ask, Whole.alone, Model._finish)
CHECK_BLOCKS, ROBOT_OF = Model._check_blocks, Reads.robot


class Known:
    """What is remembered of one configured type."""

    def __init__(self, x: Element):
        good = {k for k, read in x._read_by.items() if BEYOND not in read}
        self.values = {k: v for k, v in x._values.items() if k in good}
        self.absent = {k: v for k, v in x._absent.items() if k in good}
        self.changed, self.read_by = x._changed_by, {k: v for k, v in x._read_by.items() if k in good}
        self.fields: dict[str, list] = {}  # schema → the fields to work out again
        for schema, f in x._read_by.keys() - good:
            self.fields.setdefault(schema, []).append(f)
        self.again = {k for k, read in x._said_by.items() if BEYOND in read}  # rules and constraints to run again
        self.parameters = tuple(sorted(set().union(*(r for r in (*x._read_by.values(), *x._said_by.values()) if BEYOND not in r))))


class Joins:
    """What the rules on some instances may ask of the robot and still be settled by the types they join."""

    def __init__(self, model: Model, on: list[Element]):
        self.model, self.good, self.may = model, True, {}
        for e in on:
            self.may[e.section, e.id, None] = self.may[e.type.section, e.type.id, e.id] = "own"
            for _, x in pointed(e):
                self.may[x.section, x.id, None], self.may[x.type.section, x.type.id, x.id] = "other", "its type"

    def allows(self, what, ref, args) -> bool:
        who = self.may.get((ref["section"], ref["id"], ref["of"]))
        if who == "own":
            return what != "parameter"
        if who == "other" and what == "field":
            owner, _, f = args[0].partition(".")
            return f not in self.model.schemas[owner].on.get(ref["section"], {})
        if who:
            return what in ("type", "feature", "field", "space")
        return ref["section"] == "space" or ref["section"] == "robot" and what == "element" and (*args, None) in self.may


def pointed(e: Element):
    """(field, element) for each instance that `e` points at, in the fields that expressions read through."""
    for schema, f, _ in e.model.across.get(e.type.section, ()):
        entry_type = schema.on[e.section][f].type.of
        for name, entry in e._get(schema, f).items():
            for k, spec in e.model.schemas[entry_type.owner].value_types[entry_type.name]["class"].items():
                if spec.type.kind == "ref" and entry[k] is not None:
                    yield (schema.name, f, name, k), e.robot.element(spec.type.name, entry[k])


class Reuse:
    """What is remembered for one space."""

    def __init__(self, joins=False):
        self.types, self.joined, self.joins, self.reading = {}, set(), joins, []

    # --- seeing what a value reads ---
    def note(self, read):
        if self.reading and isinstance(self.reading[-1], set):
            self.reading[-1].add(read)

    def get(self, e: Element, schema, f):
        if not hasattr(e, "_read_by"):
            return GET(e, schema, f)
        key = (schema.name, f)
        inside = self.reading and isinstance(self.reading[-1], set)
        if key in e._values or key in e._absent:
            if inside:
                self.reading[-1] |= e._read_by.get(key, set())
            if key in e._absent:
                raise Missing(e._absent[key])
            return GET(e, schema, f)
        read = set()
        self.reading.append(read)
        try:
            return GET(e, schema, f)
        except Missing as err:
            e._absent[key] = str(err)
            raise
        except (NeedsRobot, Unavailable):
            read.add(BEYOND)
            raise
        finally:
            self.reading.pop()
            e._read_by[key] = read
            if inside:
                self.reading[-1] |= read

    def evaluate(self, e: Element, text, at, bare=False):
        if not bare or not hasattr(e, "_said_by"):
            return EVALUATE(e, text, at, bare)
        read = set()
        self.reading.append(read)
        try:
            return EVALUATE(e, text, at, bare)
        except (NeedsRobot, Unavailable):
            read.add(BEYOND)
            raise
        finally:
            self.reading.pop()
            e._said_by[at] = read

    def ask(self, m: Model, what, ref, *args, **more):
        top = self.reading[-1] if self.reading else None
        if top is None or isinstance(top, set):
            if what == "robot":
                self.note(BEYOND)
            return ASK(m, what, ref, *args, **more)
        if isinstance(top, Joins):
            top.good = top.good and top.allows(what, ref, args)
            into = ()
        else:  # a rule on several types at once: what each asks counts for it, and what nobody owns counts for all
            own = top.get((ref["section"], ref["id"], ref["of"]))
            into = top.values() if own is None else (own,)
        read = {BEYOND} if what == "robot" else set()
        self.reading.append(read)
        try:
            return ASK(m, what, ref, *args, **more)
        except (NeedsRobot, Unavailable):
            read.add(BEYOND)
            raise
        finally:
            self.reading.pop()
            for x in into:
                x |= read
            if isinstance(top, Joins) and BEYOND in read and what != "robot":
                top.good = False

    # --- recognising a type ---
    def key(self, types: str, id: str, x: dict, m: Model):
        said = {"features": x["features"]} if x.get("features") else {}
        for name, block in x.items():
            if name in m.schemas and isinstance(block, dict):
                if of_type := {f: v for f, v in block.items() if f in m.schemas[name].on.get(types, {})}:
                    said[name] = of_type
        return types, id, json.dumps(said, sort_keys=True) if said else ""

    def recognise(self, x: Element, key, robot: Whole):
        x._key, x._known, x._read_by, x._absent, x._said_by = key, None, {}, {}, {}
        for names, there in self.types.get(key, {}).items():
            if (known := there.get(self.settings(names, robot))) is not None:
                x._known, x._values, x._absent, x._read_by = known, known.values, known.absent, known.read_by
                if known.fields:  # its own, as more will be worked out
                    x._values, x._absent, x._read_by, x._changed_by = map(dict, (x._values, x._absent, x._read_by, known.changed))
                return

    @staticmethod
    def settings(names, robot):
        given, declared = robot.raw.get("parameters", {}), robot.model.space.raw.get("parameters", {})
        return tuple(given[n] if n in given else declared[n]["default"] for n in names)

    def remember(self, robot: Whole, types: list[Element]):
        for x in types:
            if x._known is None:
                x._known = known = Known(x)
                self.types.setdefault(x._key, {}).setdefault(known.parameters, {})[self.settings(known.parameters, robot)] = known

    def join(self, s, check, e: Element):
        """What settles a rule on `e`, when all it asks is its own type and the types of the parts it points at."""
        raw = {k: dict(v) if isinstance(v, dict) else v for k, v in e.raw.items()}
        parts = []
        for (schema, f, name, k), x in pointed(e):
            if x.type._known is None:
                return None
            parts.append((name, k, id(x.type._known)))
            raw[schema][f] = {**raw[schema][f], name: {**raw[schema][f][name], k: None}}
        return (s.name, check, id(e.type._known), tuple(parts), json.dumps(raw, sort_keys=True)) if e.type._known else None

    # --- the core's own steps, without what is known ---
    def fill_robot(self, m: Model, r: Whole, raw, at, problems):
        """`Model._fill_robot`, with each type recognised."""
        if m._entries(problems, raw.get("parameters", {}), m.space.raw.get("parameters", {}), at + "/parameters"):
            for p in raw.get("parameters", {}):
                m._try(problems, r.parameter, p)
        r._types = []
        known = not problems
        for section, types in m.types_of.items():
            r._sections[section] = {}
            held = raw.get(section, {})
            if not m._entries(problems, held, held, f"{at}/{section}"):
                continue
            for i, x in held.items():
                here = at + pointer(section, i)
                if not ID.fullmatch(i):
                    problems.append(Problem(here, f"{i!r} is not an id: letters, digits, '_' and '-'"))
                if not m._entries(problems, x, {"type", "features", "description", *m._named()}, here):
                    continue
                t = m.types[types].get(x["type"]) if isinstance(x.get("type"), str) else None
                if t is None:
                    problems.append(Problem(here + "/type", f"there is no type {x.get('type')!r} in {types}"))
                    continue
                e = r._sections[section][i] = Element(m, section, i, x, r, where=here)
                e.type = Element(m, types, t.id, t.raw, r, instance=e, where=t.where)
                if known:
                    self.recognise(e.type, self.key(types, t.id, x, m), r)
                    r._types.append(e.type)
                    if e.type._known:
                        continue
                if m._entries(problems, x.get("features", {}), t.raw.get("features", {}), here + "/features"):
                    for f in x.get("features", {}):
                        m._try(problems, e.feature, f)
        if problems:
            raise ValidationError(problems)
        inside = [e for s in r._sections.values() for e in s.values()]
        inside += [r.alone(section, i) for section in m.alone for i in m.types[section]]
        for e in (r, *inside):
            m._check_blocks(problems, e)
        m._finish(problems, [r, *inside])
        self.remember(r, r._types)
        for s, check, e in r._to_join:
            if (key := self.join(s, check, e)) is not None:
                self.joined.add(key)

    def alone(self, r: Whole, section, id):
        new = (section, id) not in r._alone
        x = ALONE(r, section, id)
        if new and hasattr(r, "_types"):
            self.recognise(x, (section, id, ""), r)
            r._types.append(x)
        return x

    def check_blocks(self, m: Model, problems, e: Element):
        """`Model._check_blocks`, passing over a type that is known."""
        x = e.type or e
        known = getattr(x, "_known", None)
        if known is None:
            return CHECK_BLOCKS(m, problems, e)
        for s in m.schemas.values():
            fields = s.on.get(e.section, {}) if e.type else {}
            if e.type and s.name in e.raw:
                of_type = s.on.get(e.type.section, {})
                at, block, written = e.where + pointer(s.name), e.raw[s.name], e.type.raw.get(s.name)
                free = {f for f, v in (written or {}).items() if isinstance(v, dict) and "$free" in v}
                may = {f for f, spec in of_type.items() if spec.settable or f in free}
                if not m._entries(problems, block, {*fields, *of_type}, at):
                    continue
                for f in block:
                    if f in fields and fields[f].derive:
                        problems.append(Problem(at + pointer(f), "is worked out, so a file cannot set it"))
                    elif f in of_type and f not in fields and f not in may:
                        problems.append(Problem(at + pointer(f), f"is fixed by the type '{e.type.id}'"))
                    elif f in fields and f in free:
                        problems.append(Problem(at + pointer(f), f"the type '{e.type.id}' leaves its own '{f}' free, "
                                                                 "and this element has a field of that name too"))
            for holder, specs in ((e, fields), (x, known.fields.get(s.name, ()))):
                for f in specs:
                    m._try(problems, holder._get, s, f, inside=holder.where + pointer(s.name, f))

    def finish(self, m: Model, problems, elements):
        """`Model._finish`, without the rules and constraints on types that are known."""
        if elements[0].robot is None:
            return FINISH(m, problems, elements)
        if problems:
            raise ValidationError(problems)
        by_section: dict[str, list] = {}
        for e in elements:
            for x in (e, e.type):
                if x is not None and not (getattr(x, "_known", None) and not x._known.again):
                    by_section.setdefault(x.section, []).append(x)
        elements[0]._to_join = []
        for s in m.schemas.values():
            for section, check, always in s.rules:
                on = [e for e in by_section.get(section, ()) if always or e._applies(s) or e.type and e.type._applies(s)]
                if section in m.instances:
                    self.on_types(m, s, check, [x for x in on if x._known is None or (s.name, check) in x._known.again], problems)
                elif self.joins and section in m.types_of:
                    self.on_joins(m, s, check, on, problems)
                elif on:
                    m._run_rule(s, check, on, problems)
        for i, c in enumerate(m.space.raw.get("constraints", [])):
            at, on = f"/space/constraints/{i}", elements
            if "on" in c:
                section = m.kinds[next(iter(c["on"]))]
                on = [e for e in elements[1:] if (x := e.type or e).section == section
                      and (x._known is None or at + "/expr" in x._known.again)]
                if not on:
                    continue
                on = [elements[0], *on]
            m._constraint(problems, c, at, on, True)
        if problems:
            raise ValidationError(problems)

    def on_types(self, m, s, check, on, problems):
        if on:
            read = {(x.section, x.id, x.instance.id if x.instance else None): set() for x in on}
            self.reading.append(read)
            try:
                m._run_rule(s, check, on, problems)
            finally:
                self.reading.pop()
            for x, r in zip(on, read.values()):
                x._said_by[s.name, check] = r

    def on_joins(self, m, s, check, on, problems):
        new = [e for e in on if self.join(s, check, e) not in self.joined]
        if new:
            watch = Joins(m, new)
            self.reading.append(watch)
            try:
                m._run_rule(s, check, new, problems)
            finally:
                self.reading.pop()
            if watch.good:
                new[0].robot._to_join += [(s, check, e) for e in new]

    @contextmanager
    def on(self, m: Model):
        """`m` with this reuse; its methods are put back after."""
        new = {
            (Element, "_get"): lambda e, s, f: self.get(e, s, f),
            (Element, "parameter"): lambda e, name: (self.note(name) if e.robot is not None else None, PARAMETER(e, name))[1],
            (Element, "_whole"): lambda e, sec: (self.note(BEYOND) if sec not in e.model.instances else None, WHOLE(e, sec))[1],
            (Element, "_evaluate"): lambda e, text, at, bare=False: self.evaluate(e, text, at, bare),
            (Reads, "robot"): property(lambda x: (self.note(BEYOND), ROBOT_OF.fget(x))[1]),
            (Whole, "alone"): lambda r, sec, i: self.alone(r, sec, i),
            (Model, "_ask"): lambda m, what, ref, *a, **k: self.ask(m, what, ref, *a, **k),
            (Model, "_fill_robot"): lambda m, *a: self.fill_robot(m, *a),
            (Model, "_check_blocks"): lambda m, problems, e: self.check_blocks(m, problems, e),
            (Model, "_finish"): lambda m, *a: self.finish(m, *a),
        }
        old, callbacks = {k: vars(k[0])[k[1]] for k in new}, m.callbacks
        for (owner, name), f in new.items():
            setattr(owner, name, f)
        m.callbacks = {"_cdrf_ask": m._ask}
        try:
            yield self
        finally:
            for (owner, name), f in old.items():
                setattr(owner, name, f)
            m.callbacks = callbacks
