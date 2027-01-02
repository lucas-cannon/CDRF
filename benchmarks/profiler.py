"""Where the time of reading a robot goes: in the core, or in each schema. Used by `time_rules.py`.

    profile = Profile()
    m = cdrf.read(path, settings=cdrf.Settings(diagnostics=cdrf.Diagnostics(on_step=profile)))
    profile.clear()             # without the loading of the space
    m.robot(robot)
    profile.spent               # (group, schema, name, whose work) → seconds

It listens to the core's own hook, `Diagnostics.on_step`. The schema's name comes with each part, so a schema nobody thought of
has its own rows. Times are self times: a part's clock stops while it waits for another, so all of them add up to the total.
"""
from __future__ import annotations

import time
from collections import Counter
from types import SimpleNamespace

import cdrf

PYTHON = "installed Python"
LOADING = "loading modules"
VALUES = "core: reading and checking values"
ANSWERS = "core: answers to Starlark"
TO_PYTHON = "core: answers to installed Python"
CALLING = "core: calling rules, checks, constraints, changes"
STARTING = "core: starting Starlark runs"
REST = "core: the robot's entries, and the rest"
RUNS = {"rule": "rules", "check": "checks on values", "value": "expressions", "constraint": "constraints"}  # step → its Starlark


class Profile:
    """- `spent`: (group, schema, name, whose work) → seconds, without what it waited for.
    - `calls`: the same → how often it was entered from another part.

    "Whose work" is what the core was busy with: the values of a section's elements, a rule on them, or a constraint.
    """

    def __init__(self, clock=time.perf_counter):
        self.spent, self.calls, self.stack = Counter(), Counter(), []
        self.clock, self._since, self._seen = clock, 0.0, {}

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

    def __call__(self, part):
        """A part begins, or with `None` the latest one ends."""
        now, stack = self.clock(), self.stack
        if stack:
            self.spent[stack[-1][0]] += now - self._since
        self._since = now
        if part is None:
            stack.pop()
            return
        around = stack[-1] if stack else (None, None, "file")
        if (entry := self._seen.get((around, part))) is None:  # the same parts come back in every robot
            entry = self._seen[around, part] = self._entry(around, part)
        stack.append(entry)
        if entry[0] != around[0]:
            self.calls[entry[0]] += 1

    @staticmethod
    def _entry(around, part):
        """(its label, the step that Starlark in it runs for, whose work): `around` is the same of the part it is in."""
        sort, schema, name, section = part
        within, step, whose = around
        if within is not None and within[0] == LOADING and sort != "load":
            return around
        if sort in RUNS:
            step = (RUNS[sort], schema, name)
            whose = {"value": section, "rule": f"rule on {section}", "constraint": f"constraint on {section}"}.get(sort, whose)
        if sort == "value":
            label = (VALUES, schema, "")
        elif sort in ("rule", "check", "constraint", "change"):
            label = (CALLING, "", "")
        elif sort == "python":
            label = (PYTHON, schema, name)
        elif sort == "run":
            label = (STARTING, "", "")
        elif sort == "starlark":
            group, schema, of = step or ("expressions", "", "")
            label = (group, schema, of if group in ("rules", "checks on values") else name)  # else the expression's own text
        elif sort == "load":
            label = (LOADING, "", name)
        elif sort == "answer":
            label = (TO_PYTHON if within and within[0] == PYTHON else ANSWERS, "", "")
        else:
            label = (REST, "", "")
        return (*label, whose), step, whose


def made_up_schema(folder) -> cdrf.Schema:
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
