"""Where the time of reading a robot goes: in the core, or in each schema. Used by `time_rules.py`.

It wraps the core's entry points in this process only. A label is made of the schema the core has in hand when it calls,
so a schema nobody thought of has its own rows. Times are self times: a part's clock stops while it waits for another.
"""
from __future__ import annotations

import time
from collections import Counter
from contextlib import contextmanager
from types import SimpleNamespace

import cdrf
from cdrf import core, expr, starlark_runtime
from cdrf.core import Element, Model, Reads
from cdrf.starlark_runtime import Execution

PYTHON = "installed Python"
STARLARK = ("rules", "checks on values", "expressions", "constraints")
LOADING = "loading modules"
VALUES = "core: reading and checking values"
ANSWERS = "core: answers to Starlark"
TO_PYTHON = "core: answers to installed Python"
SCOPES = "core: values that expressions read"
NAMES = "core: finding the names in expressions"
CALLING = "core: calling rules, checks, constraints, expressions"
STARTING = "core: starting Starlark runs"
ENTRIES = "core: going over entries and fields"
FILLING = "core: filling the robot"
JSON = "core: is the JSON usable"
REST = "core: the rest"


class Profile:
    """- `spent`: (group, schema, name, whose work) → seconds, without what it waited for.
    - `calls`: the same → how often it was entered from another part.

    "Whose work" is what the core was busy with: the values of a section's elements, a rule on them, or a constraint.
    """

    def __init__(self):
        self.spent, self.calls, self.stack = Counter(), Counter(), []

    def clear(self):
        self.spent.clear(), self.calls.clear()

    def by(self, key) -> tuple[Counter, Counter]:
        """Seconds and calls, summed by `key(group, schema, name, whose)`; `None` leaves a part out."""
        spent, calls = Counter(), Counter()
        for have, into in ((self.spent, spent), (self.calls, calls)):
            for part, x in have.items():
                if (k := key(*part)) is not None:
                    into[k] += x
        return spent, calls

    def timed(self, run, label):
        """`run` with a clock. `label(now, *args)` gives the part and what runs inside it: `now` holds the `run` (the label
        of Starlark that starts next), the `schema` in hand and `whose` work it is."""
        spent, calls, stack, clock = self.spent, self.calls, self.stack, time.perf_counter
        nothing = (None, "", "")

        def wrapped(*args, **more):
            part, now = label(stack[-1][2] if stack else nothing, *args, **more)
            part = (*part, now[2])
            t = clock()
            if stack:
                top = stack[-1]
                spent[top[0]] += t - top[1]
                if top[0] != part:
                    calls[part] += 1
            else:
                calls[part] += 1
            stack.append([part, t, now])
            try:
                return run(*args, **more)
            finally:
                t = clock()
                part, since, _ = stack.pop()
                spent[part] += t - since
                if stack:
                    stack[-1][1] = t
        return wrapped


def _labels() -> list[tuple]:
    """(owner, name, label) for each entry point of the core."""
    def core_part(group):
        return lambda now, *a, **k: ((group, "", ""), now)

    def loading(now, ex, name):
        part = (STARTING, "", "") if name in ex._loaded else (LOADING, "", name)
        return part, (part, now[1], now[2])

    def running(now, *a, **k):
        return (now[0] if now[0] and now[0][0] == LOADING else (STARTING, "", "")), now

    def evaluate(now, e, text, at, bare=False):
        if bare:
            return (CALLING, "", ""), (("constraints", "", text), now[1], f"constraint on {e.section}")
        return (CALLING, "", ""), (("expressions", now[1], text), now[1], now[2])

    def evaluated(now, *a, **k):
        return now[0] or ("expressions", "", "?"), now
    return [
        (Model, "robot", lambda now, *a, **k: ((REST, "", ""), (None, "", "file"))),
        (Model, "_fill_robot", core_part(FILLING)),
        (Model, "_check_blocks", core_part(ENTRIES)),
        (Model, "_finish", core_part(CALLING)),
        (Model, "_run_rule", lambda now, m, s, check, on, problems:
            ((CALLING, "", ""), (("rules", s.name, check), s.name, f"rule on {on[0].section}"))),
        (Model, "said_of", lambda now, m, s, check, v, at:
            ((CALLING, "", ""), (("checks on values", s.name, check), s.name, now[2]))),
        (Model, "starlark", core_part(STARTING)),
        (Model, "_ask", core_part(ANSWERS)),
        (Element, "_work_out", lambda now, e, s, f: ((VALUES, s.name, ""), (None, s.name, e.section))),
        (Element, "_python", lambda now, s, name, *a: ((PYTHON, s.name, name), (None, s.name, now[2]))),
        (Element, "_evaluate", evaluate),
        (Element, "_scope", core_part(SCOPES)),
        *((Reads, name, core_part(TO_PYTHON)) for name in
          ("type", "robot", "space", "feature", "parameter", "field", "elements", "element", "file")),
        (Execution, "__init__", core_part(STARTING)),
        (Execution, "_load", loading),
        (Execution, "_run", running),
        (starlark_runtime.sl, "eval_with", evaluated),
        (expr, "names", core_part(NAMES)),
        (core, "unusable", core_part(JSON)),
    ]


@contextmanager
def profiled(m: Model):
    """A `Profile` of what `m` does. Enter it after any swap of the core's parts, so that it times those."""
    p, before, sl, callbacks = Profile(), [], starlark_runtime.sl, m.callbacks
    starlark_runtime.sl = SimpleNamespace(**vars(sl))  # a copy, so that only the core's runs are timed
    for owner, name, label in _labels():
        old = vars(owner)[name]
        before.append((owner, name, old))
        if isinstance(old, property):
            new = property(p.timed(old.fget, label))
        elif isinstance(old, staticmethod):
            new = staticmethod(p.timed(old.__func__, label))
        else:
            new = p.timed(old, label)
        setattr(owner, name, new)
    m.callbacks = {"_cdrf_ask": m._ask}
    try:
        yield p
    finally:
        for owner, name, old in before:
            setattr(owner, name, old)
        starlark_runtime.sl, m.callbacks = sl, callbacks


def made_up_schema(folder) -> "cdrf.Schema":
    """A schema nobody thought of, with a derived value in Python, a check and a rule: `paint`, for the area to paint."""
    (folder / "paint.json").write_text("""{
      "schema": "paint", "version": "1.0", "builds_on": {"graph": "1.0", "shapes": "1.0"}, "starlark": "paint.star",
      "value_types": {"Coat": {"class": {"layers": {"type": "integer", "default": 1}}, "check": "some_paint"}},
      "on": {"graph.node_types": {
        "coat": {"type": "Coat", "default": {}},
        "area": {"type": "real", "derive": "area"}}},
      "rules": [{"on": "graph.node_types", "check": "can_be_painted"}]}""")
    (folder / "paint.star").write_text("""
def some_paint(v):
    return [] if v["layers"] > 0 else ["no paint"]

def can_be_painted(x):
    return [] if x.field("paint.area") > 0 else ["nothing to paint"]
""")

    def area(x):
        total = 0.0
        for shape in x.field("shapes.geometry", default={}).values():
            (size,) = (v for k, v in shape.items() if k != "pose" and v is not None)
            total += sum(v ** 2 for v in size.values() if isinstance(v, float)) + 1e-6
        return total
    return cdrf.schema_from_file(folder / "paint.json", SimpleNamespace(area=area))
