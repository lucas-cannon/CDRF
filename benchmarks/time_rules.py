"""How long it takes to read and check robots, and where the time goes. Prints the tables of RESULTS.md.

    PYTHONPATH=src python benchmarks/time_rules.py [levels] [sizes] [invalid] [where] [whatif] [batch] [profile]
        [crossing] [floor] [remember] [remembered]

Without words it runs them all. The robots are made up from `examples/walker.cdrf`: a walker with other lengths and
parameters, or a torso with two long legs. It changes nothing in `cdrf`: `whatif` and `floor` swap parts of the core in this
process only, to see what a change could save. Times are of one process, with the settings' defaults where nothing is said.
`profile` uses `profiler.py`, and `floor` `reuse.py`, a sketch of what the core now does itself for types, and does not yet for joins.
"""
from __future__ import annotations

import argparse
import copy
import gc
import json
import math
import multiprocessing
import random
import statistics
import sys
import tempfile
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager, nullcontext
from pathlib import Path

import cdrf
from cdrf import core
from cdrf.core import Model
from cdrf.settings import CheckLimits, Diagnostics, Settings, Speed
from cdrf.starlark_runtime import Execution

import profiler
from reuse import Reuse

WALKER = json.loads((Path(__file__).resolve().parents[1] / "examples" / "walker.cdrf").read_text())
# The example names a set; here its schemas are spelled out, which means the same, so that some can be left out.
WALKER["space"]["schemas"] = {name: {"version": v} for name, v in cdrf.named_sets()["rigid_body_sim"]["1.0"].items()}
BODIES = ["shapes", "visual", "collision", "mass", "materials", "contact", "rigid_body"]
JOINTS = ["joints", "joint_limits", "joint_dynamics", "drives", "sensors"]
LEVELS = {"graph": ["graph"], "+ frames": ["frames"], "+ bodies": BODIES, "+ joints": JOINTS, "+ symmetries": ["symmetries"]}
SYMMETRIES = {  # true of the walker's parts, and not in the example
    "Torso": {"turns": [{"axis": [0, 0, 1], "order": 2}]},
    "Knee": {"round": [{"axis": [1, 0, 0]}]},
    "Foot/Flat": {"turns": [{"axis": [1, 0, 0], "order": 2}]},
    "Foot/Ball": {"round": [{"axis": [1, 0, 0]}]},
}
EVERY_RUN = Settings(speed=Speed(load_modules="every_run", remember="nothing"))
ONCE = Settings(speed=Speed(remember="nothing"))
MODULES = {"modules loaded every run": EVERY_RUN, "modules loaded once": ONCE}


# --- spaces and robots --------------------------------------------------------------------------------------------
def space(level: str) -> dict:
    """The walker's space with the schemas up to `level`. Its limit on motors is raised, so that long legs are allowed."""
    s, names = copy.deepcopy(WALKER["space"]), []
    for name, schemas in LEVELS.items():
        names += schemas
        if name == level:
            break
    if "symmetries" in names:
        s["schemas"]["symmetries"] = {"version": "1.0"}
        for t, v in SYMMETRIES.items():
            s["node_types"][t]["symmetries"] = copy.deepcopy(v)
    gone = set(s["schemas"]) - set(names)
    for g in gone:
        del s["schemas"][g]
    for section in ("node_types", "edge_types", "material_types"):
        for t in s[section].values():
            for g in gone & set(t):
                del t[g]
    if "materials" in gone:
        del s["material_types"]
    for c in s["constraints"]:
        c["expr"] = c["expr"].replace("<= 8", "<= 1000")
    s["constraints"] = [c for c in s["constraints"] if "drives." not in c["expr"] or "drives" in names]
    return s


def model(level: str, plain=False, settings=None) -> Model:
    raw = space(level)
    return cdrf.read({"cdrf": "5.0", "space": numbers(raw) if plain else raw}, settings=settings)


def numbers(raw: dict) -> dict:
    """A space whose parts have numbers in place of expressions and nothing to choose, as a library of bought parts has."""
    names = {"scale": 1.0, "knee_radius": 0.006, "length": 0.05, "pi": math.pi}

    def plain(v):
        if isinstance(v, dict):
            return {k: plain(x) for k, x in v.items()}
        if isinstance(v, list):
            return [plain(x) for x in v]
        return eval(v[2:-1], {}, names) if isinstance(v, str) and v.startswith("${") else v
    raw = plain(raw)
    del raw["parameters"]
    for t in raw["node_types"].values():
        t.pop("features", None)
    raw["constraints"] = [c for c in raw["constraints"] if "length" not in c["expr"]]
    return raw


def trimmed(m: Model, robot: dict) -> dict:
    """`robot` for a space with fewer schemas."""
    robot["space"] = {"name": m.space.id, "hash": m.space_hash}
    if "parameters" not in m.space.raw:
        del robot["parameters"]
        for x in robot["nodes"].values():
            x.pop("features", None)
    for x in (robot, *robot["nodes"].values(), *robot["edges"].values()):
        for name in (*BODIES, *JOINTS, "frames", "components"):
            if name not in m.schemas:
                x.pop(name, None)
    return robot


def walker(m: Model, rng: random.Random) -> dict:
    """The walker (6 nodes) with other lengths, parameters and a start pose."""
    r = copy.deepcopy(WALKER["robots"]["walker"])
    r["parameters"] = {"scale": rng.uniform(0.5, 2), "knee_radius": rng.uniform(0.004, 0.01)}
    for n in r["nodes"].values():
        if n["type"] == "Knee":
            n["features"] = {"length": rng.uniform(0.02, 0.08)}
    r["edges"]["e3"]["joints"] = {"initial": {"hinge": rng.uniform(-1, 1)}}
    return trimmed(m, r)


def legs(m: Model, size: int, rng: random.Random) -> dict:
    """A torso with two legs, `size` nodes in all, every knee with a length of its own."""
    nodes = {"torso": {"type": "Torso", "frames": {"root": True, "anchor": {}}}}
    edges = {}
    for side in (0, 1):
        before, kind, count = ("torso", f"slot{side}"), "torso_knee", (size - 1 + side) // 2
        ends = ("torso", "leg")
        for i in range(count):
            foot = i == count - 1
            id = f"n{side}_{i}"
            nodes[id] = {"type": "Foot/Flat" if side else "Foot/Ball"} if foot else \
                {"type": "Knee", "features": {"length": rng.uniform(0.02, 0.08)}}
            if foot:
                kind, ends = "knee_foot", ("knee", "foot")
            edges[f"e{side}_{i}"] = {"type": kind, "graph": {"ends": {
                ends[0]: {"node": before[0], "port": before[1]}, ends[1]: {"node": id, "port": "in"}}}}
            before, kind, ends = (id, "out"), "knee_knee", ("upper", "lower")
    return trimmed(m, {"parameters": {"scale": rng.uniform(0.5, 2), "knee_radius": rng.uniform(0.004, 0.01)},
                       "nodes": nodes, "edges": edges})


def broken(m: Model, how: str, rng: random.Random) -> dict:
    r = walker(m, rng)
    if how == "a type that is not there":
        r["nodes"]["l1"]["type"] = "Elbow"
    elif how == "a length out of range":
        r["nodes"]["l1"]["features"]["length"] = 1.0
    elif how == "a port used twice":
        r["edges"]["e4"]["graph"]["ends"]["knee"]["node"] = "l0"
    elif how == "a join of the wrong port types":
        r["edges"]["e2"]["graph"]["ends"]["knee"]["port"] = "in"
    elif how == "a broken constraint":
        r["nodes"]["l1"]["features"]["length"] = 0.01
        r["parameters"]["knee_radius"] = 0.009
    elif how == "a loose piece":
        del r["edges"]["e2"]
    return r


BROKEN = ["a type that is not there", "a length out of range", "a port used twice", "a join of the wrong port types",
          "a broken constraint", "a loose piece"]


# --- timing -------------------------------------------------------------------------------------------------------
def one(m: Model, robot: dict, valid=True) -> float:
    """Milliseconds to read a robot."""
    t, said = time.perf_counter(), None
    try:
        m.robot(robot)
    except cdrf.ValidationError as e:
        said = e
    t = (time.perf_counter() - t) * 1e3
    if (said is None) != valid:
        raise AssertionError(f"expected {'a valid' if valid else 'an invalid'} robot: {said}")
    return t


def each(m: Model, robots: list[dict]) -> list[float]:
    gc.collect()
    return [one(m, r) for r in robots]


def in_turn(cases: dict, times: int) -> dict:
    """The times of several cases, `name -> a function that gives the time of its i-th run`. They take turns, so that a
    processor that changes its clock changes it for all of them."""
    out = {name: [] for name in cases}
    for run in cases.values():
        run(0)
    gc.collect()
    for i in range(times):
        for name, run in cases.items():
            out[name].append(run(i))
    return out


def warm_up(seconds=20):
    """A laptop runs at twice its steady clock for the first seconds of a load. `steady` then finds anew what that clock is."""
    vars(steady).pop("slow", None)
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        sum(range(10000))


def spin() -> float:
    t = time.perf_counter()
    sum(range(30000))
    return time.perf_counter() - t


def steady(run, again=True):
    """`run()` at the clock the processor holds under a long load. A laptop may go back to its fast clock for a few seconds
    at any time: what ran then is run again, or given as `None`."""
    if not hasattr(steady, "slow"):  # the slow clock is there for most of a second, or soon
        steady.slow = max(statistics.median(spin() for _ in range(500)) for _ in range(20))
    while True:
        before, out = spin(), run()
        if min(before, spin()) > 0.75 * steady.slow:
            return out
        if not again:
            return None


def ms(times: list[float]) -> str:
    return f"{statistics.median(times):.1f}" if len(times) < 10 else \
        f"{statistics.median(times):.1f} ({statistics.quantiles(times, n=10)[-1]:.1f})"


def row(*cells):
    print("| " + " | ".join(str(c) for c in cells) + " |", flush=True)


def head(title, *cells):
    print(f"\n### {title}\n")
    row(*cells)
    row(*("---" for _ in cells))


# --- where the time goes ------------------------------------------------------------------------------------------
@contextmanager
def watched(constraints=()):
    """Time spent in each part, without what it waits for: every Starlark run by name, and the core's answers to them."""
    spent, calls, stack = Counter(), Counter(), []
    evaluate, ask = Execution._evaluate, Model._ask

    def part(label, run):
        now = time.perf_counter()
        if stack:
            spent[stack[-1][0]] += now - stack[-1][1]
        stack.append([label, now])
        calls[label] += 1
        try:
            return run()
        finally:
            now = time.perf_counter()
            label, since = stack.pop()
            spent[label] += now - since
            if stack:
                stack[-1][1] = now

    def label(name):
        if name.endswith(".star"):
            return "loading modules", name
        if name in constraints:
            return "constraints", name
        owner, _, check = name.partition(".")
        s = cdrf_schemas.get(owner)
        if s and check in {r[1] for r in s.rules}:
            return "rules", name
        if s and any(d.get("check") == check for d in s.value_types.values()):
            return "checks on values", name
        return "expressions", name

    cdrf_schemas = {}

    def watching(self, source, name, bindings, callbacks):
        return part(label(name), lambda: evaluate(self, source, name, bindings, callbacks))

    def asked(self, what, *args, **more):
        cdrf_schemas.update(self.schemas)
        return part(("the core's answers to Starlark", what), lambda: ask(self, what, *args, **more))

    Execution._evaluate, Model._ask = watching, asked
    try:
        yield spent, calls, cdrf_schemas
    finally:
        Execution._evaluate, Model._ask = evaluate, ask


def where(level: str, make, count: int):
    with watched({c["expr"] for c in space(level)["constraints"]}) as (spent, calls, known):
        m = model(level)
        known.update(m.schemas)
        robots = [make(m) for _ in range(count)]
        each(m, robots[:3])
        spent.clear(), calls.clear()
        total = sum(each(m, robots))
    groups, runs = Counter(), Counter()
    for (group, _), t in spent.items():
        groups[group] += t * 1e3
    for (group, _), n in calls.items():
        runs[group] += n
    groups["Python outside Starlark"] = total - sum(groups.values())
    return total / count, {g: (t / count, runs[g] / count) for g, t in groups.most_common()}, \
        {k: (t * 1e3 / count, calls[k] / count) for k, t in spent.most_common(12)}


# --- what if ------------------------------------------------------------------------------------------------------
@contextmanager
def swapped(**new):
    old = {k: getattr(Model, k) for k in new}
    for k, v in new.items():
        setattr(Model, k, v)
    try:
        yield
    finally:
        for k, v in old.items():
            setattr(Model, k, v)


RUN_RULE, SAID_OF, ROBOT = Model._run_rule, Model.said_of, Model.robot


def remembered():
    seen = {}

    def said_of(self, schema, check, v, at):
        key = (schema.name, check, json.dumps(v, sort_keys=True))
        if key not in seen:
            seen[key] = SAID_OF(self, schema, check, v, at)
        return seen[key]
    return said_of


def one_of_each(self, schema, check, elements, problems):
    """Each rule on types once per type and features, instead of once per node. Only right for a rule that reads nothing else."""
    if elements and elements[0].section in self.instances:
        def says(e):
            return json.dumps({k: v for k, v in e.instance.raw.items() if k != "graph"} if e.instance else None, sort_keys=True)
        elements = list({(e.id, says(e)): e for e in elements}.values())
    RUN_RULE(self, schema, check, elements, problems)


def remembered_parts():
    """Each rule on types once per part and not again in later robots. Only right for a rule that reads no more than its part:
    the core could see that, since a rule asks it for everything else."""
    good = set()

    def run_rule(self, schema, check, elements, problems):
        if not elements or elements[0].section not in self.instances:
            return RUN_RULE(self, schema, check, elements, problems)
        fixed = "parameters" not in self.space.raw
        new = {}
        for e in elements:
            says = e.instance and {k: v for k, v in e.instance.raw.items() if k != "graph"}
            key = json.dumps([schema.name, check, e.id, says, None if fixed or not e.robot else e.robot.raw.get("parameters")], sort_keys=True)
            if key not in good:
                new.setdefault(key, []).append(e)
        if new:
            found = []
            RUN_RULE(self, schema, check, [e for es in new.values() for e in es], found)
            problems += found
            if not found:
                good.update(new)
    return run_rule


NO_RULES = dict(_run_rule=lambda self, *a: None, said_of=lambda self, *a: [])


def whatifs() -> dict:
    """name → the settings, and the parts of the core to swap."""
    once, every = ONCE, EVERY_RUN
    return {
        "modules loaded every run": (every, {}),
        "the same, every rule free (the most that rules as data could save)": (every, dict(_run_rule=NO_RULES["_run_rule"])),
        "the same, every rule and every check on a value free": (every, NO_RULES),
        "B. modules loaded once": (once, {}),
        "C. remember checks on equal values": (every, dict(said_of=remembered())),
        "D. a rule on types once per different part": (every, dict(_run_rule=one_of_each)),
        "E. a rule on types once per part, remembered between robots": (every, dict(_run_rule=remembered_parts())),
        "B + C": (once, dict(said_of=remembered())),
        "B + C + E": (once, dict(said_of=remembered(), _run_rule=remembered_parts())),
        "B + C, and every rule free": (once, dict(said_of=remembered(), _run_rule=NO_RULES["_run_rule"])),
        "B, and every rule and check free": (once, NO_RULES),
    }


# --- the core against schemas' Python, by schema ------------------------------------------------------------------
def profile_of(opened, robots: list[dict], context=lambda m: nullcontext(), new=False):
    """A profile of reading `robots`, and milliseconds a robot with and without the clocks.

    `opened(diagnostics)` gives the space, opened with them; `context(m)` is entered to read a robot of it. The same robots are
    read with the clocks and without, in turn. With `new`, each is read once, so that nothing remembers it: half with the clocks
    and half without.
    """
    p, q, times = profiler.Profile(), profiler.Profile(), {True: [], False: []}
    spaces = {True: opened(Diagnostics(on_step=q)), False: opened(Diagnostics())}

    def read(r, clocks):
        q.clear()
        with context(spaces[clocks]):
            return one(spaces[clocks], r)
    for clocks in spaces:  # what is kept between robots is there
        for r in robots[:3]:
            read(r, clocks)
    gc.collect()
    for i, r in enumerate(robots):
        for clocks in ((bool(i % 2),) if new else (False, True)):
            if (got := steady(lambda: read(r, clocks), again=not new)) is not None:
                times[clocks].append(got)
                if clocks:
                    p.spent += q.spent
                    p.calls += q.calls
    return p, statistics.mean(times[True]), statistics.mean(times[False]), len(times[True])


SHORT = {profiler.PYTHON: "Python", "rules": "rules", "checks on values": "checks", "expressions": "expressions",
         profiler.VALUES: "core, its values"}


def print_profile(title: str, cases: dict):
    """`cases`: name → (profile, ms with clocks, ms without, robots)."""
    def cell(spent, calls, k, n):
        return f"{spent[k] * 1e3 / n:.2f} ({calls[k] / n:.0f})" if calls[k] else "0"
    sums = {c: p.by(lambda group, *_: group) for c, (p, *_) in cases.items()}
    groups = Counter()
    for spent, _ in sums.values():
        groups.update(spent)
    head(f"{title}: milliseconds a robot (calls)", "part", *cases)
    for g, _ in groups.most_common():
        row(g, *(cell(*sums[c], g, cases[c][3]) for c in cases))
    row("**sum of the parts**", *(f"{sum(sums[c][0].values()) * 1e3 / cases[c][3]:.2f}" for c in cases))
    row("measured, with the clocks", *(f"{cases[c][1]:.2f}" for c in cases))
    row("remainder", *(f"{cases[c][1] - sum(sums[c][0].values()) * 1e3 / cases[c][3]:.3f}" for c in cases))
    row("measured, without the clocks", *(f"{cases[c][2]:.2f}" for c in cases))
    row("the clocks' own cost", *(f"{cases[c][1] - cases[c][2]:.2f}" for c in cases))
    for c, (p, _, _, n) in cases.items():
        spent, calls = p.by(lambda group, schema, name, whose: (schema, SHORT[group]) if schema and group in SHORT else None)
        total = Counter()
        for (schema, _), t in spent.items():
            total[schema] += t
        head(f"{title}, by schema, {c}: milliseconds a robot (calls)", "schema", *SHORT.values(), "together")
        for schema, t in total.most_common():
            row(schema, *(cell(spent, calls, (schema, g), n) for g in SHORT.values()), f"{t * 1e3 / n:.2f}")
        spent, calls = p.by(lambda group, schema, name, whose: (group, schema, name) if name else None)
        print("\nThe dearest single parts, and all installed Python:\n")
        for i, (k, t) in enumerate(spent.most_common()):
            if i < 8 or k[0] == profiler.PYTHON:
                print(f"- `{'.'.join(filter(None, k[1:]))}` ({k[0]}): {cell(spent, calls, k, n)}")


def painted(settings=None) -> Model:
    """The walker's space with a schema made up here, as anyone might add one."""
    raw = space("+ symmetries")
    raw["schemas"]["paint"] = {"version": "1.0"}
    for t in raw["node_types"].values():
        t["paint"] = {}
    with tempfile.TemporaryDirectory() as folder:
        return cdrf.read({"cdrf": "5.0", "space": raw}, extra=[profiler.made_up_schema(Path(folder))], settings=settings)


def crossing(a):
    """What reading one field costs from Starlark and from Python. The clocks give most of it to the rule that reads."""
    m = model("+ joints")
    nodes = m.robot(legs(m, 50, random.Random(1))).elements("nodes")
    kept = Execution({s.name: s.source for s in m.schemas.values() if s.source}, watch=m.watch)

    def run(source, refs):
        def timed():
            t = time.perf_counter()
            kept.evaluate(source, {"_cdrf_refs": refs}, m.callbacks, "crossing")
            return (time.perf_counter() - t) * 1e3
        return statistics.median(steady(timed) for _ in range(200))

    def in_python():
        t = time.perf_counter()
        for n in nodes:
            n.field("graph.ports")
        return (time.perf_counter() - t) * 1e3
    refs = [n.ref for n in nodes]
    views = core._VIEW + "[[] for r in _cdrf_refs if _cdrf_view(r) == None]"
    reads = core._VIEW + "[[] for r in _cdrf_refs if _cdrf_view(r).field('graph.ports') == None]"
    head("Starlark and the core, modules loaded once", "", "milliseconds")
    row("a run that does nothing", f"{run('1', []):.3f}")
    row("a run with the core's view of a robot, and no element", f"{run(views, []):.3f}")
    row("each element given to it", f"{(run(views, refs) - run(views, [])) / 50:.4f}")
    row("each field read from Starlark", f"{(run(reads, refs) - run(views, refs)) / 50:.4f}")
    row("the same field read from Python", f"{statistics.median(steady(in_python) for _ in range(200)) / 50:.4f}")


def profile(a):
    for title, opened, make, count in (
            ("Walkers up to joints, 6 nodes", lambda s: model("+ joints", settings=s), walker, 60),
            ("Walkers with every schema, 6 nodes", lambda s: model("+ symmetries", settings=s), walker, 60),
            ("Numbers only, every schema, 6 nodes", lambda s: model("+ symmetries", plain=True, settings=s), walker, 60),
            ("50 nodes, every schema", lambda s: model("+ symmetries", settings=s), lambda m, rng: legs(m, 50, rng), 10),
            ("Walkers with a schema made up here", painted, walker, 20)):
        m, rng = opened(None), random.Random(4)
        robots = [make(m, rng) for _ in range(count)]
        print_profile(title, {name: profile_of(lambda d, s=s: opened(Settings(speed=s.speed, diagnostics=d)), robots)
                              for name, s in MODULES.items()})


# --- the floor ----------------------------------------------------------------------------------------------------
def reusing(m: Model, reuse=None):
    """With what `reuse` remembers."""
    return reuse.on(m) if reuse else nullcontext()


WHOLE = ("rules on the whole robot", "constraints on the whole robot", "values of the whole robot (the layout)")


def work(m: Model, whose: str) -> str:
    """What a part of the time is spent on, from the sections a schema declares."""
    of = whose.rpartition(" on ")[2]
    if of == "robot":
        return {"rule on robot": WHOLE[0], "constraint on robot": WHOLE[1]}.get(whose, WHOLE[2])
    if of in m.instances or whose.startswith("rule on") and of in m.types_of:
        return "a join"  # what is not remembered of a type reads across one
    return "the rest"


def values(robot) -> dict:
    """Every value of a robot, or what kept it from being read."""
    out, m = {}, robot.model
    for e in (robot, *(x for s in m.types_of for i in robot.elements(s) for x in (i, i.type)), *(robot.element(s, t) for s in m.alone for t in m.types[s])):
        for s in m.schemas.values():
            for f in s.on.get(e.section, {}):
                at = (e.section, e.id, e.instance.id if e.instance else None, s.name, f)
                try:
                    out[at] = e.field(f"{s.name}.{f}")
                except ValueError as err:
                    out[at] = (type(err).__name__, str(err))
    return out


def across_a_join() -> dict:
    """A file with no robot, and a space where edge types read the part at one end, a part's value and constraint read a parameter, and a constraint on
    parts reads the whole robot."""
    raw = space("+ symmetries")
    raw["edge_types"]["knee_knee"]["joint_limits"]["effort"]["hinge"] = "${upper.length * 50}"
    raw["edge_types"]["knee_foot"]["joint_limits"]["effort"]["hinge"] = "${knee.length * 50 * scale}"
    raw["material_types"]["plastic"]["materials"]["density"] = "${1000 * scale}"
    raw["constraints"] += [{"on": {"node": ["Knee"]}, "expr": "frames.depth() <= 1000"},
                           {"on": {"node": ["Knee"]}, "expr": "length * scale >= 0.006"}]
    return {"cdrf": "5.0", "space": raw}


def same_reuse(m: Model, name: str, joins: bool):
    """The reuse finds the same problems and the same values, whether a part was seen before or not."""
    reuse, rng = Reuse(joins), random.Random(6)
    robots = [(True, walker(m, rng)) for _ in range(4)] + [(True, legs(m, 12, rng))]
    for r in [copy.deepcopy(r) for _, r in robots[:2]]:  # the parts of the first, with one thing changed
        r["parameters"]["scale"] = 1.7
        robots.append((True, r))
    other = copy.deepcopy(robots[0][1])
    other["nodes"]["l0"]["features"]["length"] = 0.031
    robots.append((True, other))
    robots += [(how == "nothing", broken(m, how, random.Random(i))) for i in (5, 7) for how in ["nothing", *BROKEN]]

    def found(r):
        try:
            return values(m.robot(r))
        except cdrf.ValidationError as e:
            return [(p.pointer, p.message) for p in e.problems]
    want = [found(r) for _, r in robots]
    assert all(isinstance(w, dict) == valid for (valid, _), w in zip(robots, want)), name
    for again in range(2):
        for i, (_, r) in enumerate(robots):
            with reusing(m, reuse):
                got = found(r)
            assert got == want[i], (name, joins, again, i)
    assert reuse.types and (reuse.joined or not joins)


def floor(a):
    for name, m in (("every schema", model("+ symmetries", settings=ONCE)), ("up to joints", model("+ joints", settings=ONCE)),
                    ("across a join", cdrf.read(across_a_join(), settings=ONCE))):
        for joins in (False, True):
            same_reuse(m, name, joins)
    print("\nThe reuse gave the same problems and the same values as the core on valid and on broken robots.")
    sizes_, kinds = (6, 10, 17, 50), (*WHOLE, "a join", "the rest")
    names = (*MODULES, "+ parts seen before", "+ joins seen before")
    for level in ("+ symmetries", "+ joints"):
        m, slow, times, shares = model(level, settings=ONCE), model(level, settings=EVERY_RUN), {}, {}
        for n in sizes_:
            robots = [walker(m, random.Random(i)) if n == 6 else legs(m, n, random.Random(i)) for i in range(15)]
            reuses = {names[0]: None, names[1]: None, names[2]: Reuse(), names[3]: Reuse(joins=True)}
            for r in robots:
                for name in names[2:]:
                    with reusing(m, reuses[name]):
                        one(m, r)

            def run(i, name):
                with reusing(m, reuses[name]):
                    return steady(lambda: one(slow if name == names[0] else m, robots[i]))
            times[n] = in_turn({name: lambda i, name=name: run(i, name) for name in names}, len(robots))
            for name in names[2:]:
                p, *_ = profile_of(lambda d: model(level, settings=Settings(speed=ONCE.speed, diagnostics=d)), robots,
                                   lambda m: reusing(m, reuses[name]))
                spent, _ = p.by(lambda group, schema, part, whose: work(m, whose))
                shares[n, name] = {k: spent[k] / sum(spent.values()) for k in kinds}
        head(f"The floor, schemas {level}: median milliseconds a robot", "", *(f"{n} nodes" for n in sizes_))
        for name in names:
            row(name, *(f"{statistics.median(times[n][name]):.2f}" for n in sizes_))
            if name in names[2:]:
                for k in kinds:
                    row(f"of it, {k}", *(f"{shares[n, name][k] * statistics.median(times[n][name]):.2f}" for n in sizes_))
    m, slow, rng = model("+ joints", settings=ONCE), model("+ joints", settings=EVERY_RUN), random.Random(3)
    robots = [walker(m, rng) for _ in range(a.batch)]
    cases = {names[0]: None, names[1]: None, "+ parts remembered": Reuse(), "+ parts and joins remembered": Reuse(joins=True)}

    def reading(i, name):
        with reusing(m, cases[name]):
            return steady(lambda: one(slow if name == names[0] else m, robots[i]), again=False)
    times = in_turn({name: lambda i, name=name: reading(i, name) for name in cases}, a.batch)
    head(f"{a.batch} different walkers up to joints", "", "seconds", "ms a robot", "read at the steady clock")
    for name in cases:
        kept = [t for t in times[name] if t is not None]
        row(name, f"{statistics.mean(kept) * a.batch / 1e3:.1f}", f"{statistics.mean(kept):.1f}", len(kept))
    robots = [walker(m, rng) for _ in range(200)]
    print_profile("Different walkers up to joints, parts remembered",
                  {"parts remembered": profile_of(lambda d: model("+ joints", settings=Settings(speed=ONCE.speed, diagnostics=d)), robots,
                                                  lambda m: reusing(m, cases["+ parts remembered"]), new=True)})


# --- what is remembered --------------------------------------------------------------------------------------------
def from_lists(m: Model, rng: random.Random) -> dict:
    """A walker whose lengths, parameters and start pose are each one of a few, as in a search that tries a grid or keeps
    most of a design."""
    r = walker(m, rng)
    r["parameters"] = {"scale": rng.choice([0.8, 1.0, 1.25]), "knee_radius": rng.choice([0.005, 0.006])}
    for n in r["nodes"].values():
        if n["type"] == "Knee":
            n["features"] = {"length": rng.choice([0.03, 0.04, 0.05, 0.06, 0.07])}
    r["edges"]["e3"]["joints"] = {"initial": {"hinge": rng.choice([-0.5, 0, 0.5])}}
    return r


REMEMBER = {"nothing": Speed(remember="nothing"), "checks": Speed(remember="checks"), "results": Speed(remember="results"),
            "everything": Speed(), "everything, nothing continuous": Speed(remember_continuous=False),
            "everything, at most 100 types": Speed(max_remembered=100)}
DRAWN = {"all different": walker, "from short lists": from_lists}


def grown(level: str, case: str, drawn: str, count: int) -> tuple[float, int]:
    """Megabytes that `count` walkers add to one open space, and how many types it keeps then. Run in a process of its own."""
    m, rng = model(level, settings=Settings(speed=REMEMBER[case])), random.Random(3)
    robots = [DRAWN[drawn](m, rng) for _ in range(count + 20)]
    each(m, robots[count:])
    before = memory()
    each(m, robots[:count])
    return memory() - before, len(m._memory.kept) if m._memory else 0


def remember(a):
    """Each level of `Speed.remember` on walkers whose types repeat, and on ones whose types do not."""
    for level in ("+ joints", "+ symmetries"):
        for drawn, make in DRAWN.items():
            models, rng = {c: model(level, settings=Settings(speed=s)) for c, s in REMEMBER.items()}, random.Random(3)
            robots = [make(models["nothing"], rng) for _ in range(a.batch)]

            def run(i, c):
                return steady(lambda: one(models[c], robots[i]), again=False)
            times = in_turn({c: lambda i, c=c: run(i, c) for c in REMEMBER}, a.batch)
            head(f"{a.batch} walkers, {drawn}, schemas {level}, by what is remembered", "", "ms a robot", "read at the steady clock",
                 "memory grown, MB", "types kept")
            for c in REMEMBER:
                kept = [t for t in times[c] if t is not None]
                with ProcessPoolExecutor(1, multiprocessing.get_context("spawn")) as apart:
                    more, types = apart.submit(grown, level, c, drawn, a.batch).result()
                row(c, f"{statistics.mean(kept):.1f}", len(kept), f"{more:.1f}", types)


def remembered(a):
    """Where the time goes that is left, and how it grows with the robot."""
    for drawn, make in DRAWN.items():
        warm_up()
        m, rng = model("+ joints"), random.Random(3)
        robots = [make(m, rng) for _ in range(300)]
        print_profile(f"Walkers up to joints, {drawn}", {
            c: profile_of(lambda d, c=c: model("+ joints", settings=Settings(speed=REMEMBER[c], diagnostics=d)), robots, new=True)
            for c in ("nothing", "everything")})
    sizes_ = (6, 10, 17, 50)
    table = {c: [] for c in ("nothing", "everything")}
    for n in sizes_:
        models = {c: model("+ symmetries", settings=Settings(speed=REMEMBER[c])) for c in table}
        robots = [walker(models["nothing"], random.Random(i)) if n == 6 else legs(models["nothing"], n, random.Random(i)) for i in range(15)]
        for r in robots:
            one(models["everything"], r)
        times = in_turn({c: lambda i, c=c: steady(lambda: one(models[c], robots[i])) for c in table}, len(robots))
        for c in table:
            table[c].append(statistics.median(times[c]))
    head("Every type seen before, every schema: median milliseconds a robot", "remembered", *(f"{n} nodes" for n in sizes_))
    for c, t in table.items():
        row(c, *(f"{x:.1f}" for x in t))


# --- the tables ---------------------------------------------------------------------------------------------------
def levels(a):
    head("Walkers (6 nodes) by schemas: median milliseconds (one in ten takes longer than)",
         "schemas", "the space, in a new process", "the space again", "one robot")
    raw = {level: {"cdrf": "5.0", "space": space(level)} for level in LEVELS}
    ms_, rng = {level: cdrf.read(raw[level]) for level in LEVELS}, random.Random(0)
    robots = {level: [walker(ms_[level], rng) for _ in range(a.robots)] for level in LEVELS}

    def reading(level, new):
        def run(i):
            if new:  # as a new process finds it: no source parsed
                cdrf.starlark_runtime._parse.cache_clear(), cdrf.starlark_runtime._compile.cache_clear()
            t = time.perf_counter()
            cdrf.read(raw[level])
            return (time.perf_counter() - t) * 1e3
        return run
    first = in_turn({level: reading(level, True) for level in LEVELS}, 11)
    again = in_turn({level: reading(level, False) for level in LEVELS}, 11)
    robot = in_turn({level: lambda i, level=level: one(ms_[level], robots[level][i]) for level in LEVELS}, a.robots)
    for level in LEVELS:
        row(level, f"{statistics.median(first[level]):.0f}", f"{statistics.median(again[level]):.0f}", ms(robot[level]))


def sizes(a):
    head("One robot by size: median milliseconds", "schemas", *(f"{n} nodes" for n in a.sizes))
    cases = {}
    for level in [*LEVELS, "+ symmetries, and a constraint that asks the whole robot for each knee"]:
        raw = space(level if level in LEVELS else "+ symmetries")
        if level not in LEVELS:
            raw["constraints"].append({"on": {"node": ["Knee"]}, "expr": "frames.depth() <= 1000"})
        m = cdrf.read({"cdrf": "5.0", "space": raw})
        for n in a.sizes:
            robots = [legs(m, n, random.Random(i)) for i in range(7)]
            cases[level, n] = lambda i, m=m, robots=robots: one(m, robots[i])
    times = in_turn(cases, 7)
    for level in dict.fromkeys(lv for lv, _ in times):
        row(level, *(f"{statistics.median(times[level, n]):.0f}" for n in a.sizes))


def invalid(a):
    levels = ["graph", "+ joints", "+ symmetries"]
    cases = {}
    for level in levels:
        m = model(level)
        for how in ["nothing", *BROKEN]:
            robots = [broken(m, how, random.Random(i)) for i in range(30)]
            cases[how, level] = lambda i, m=m, robots=robots, how=how: one(m, robots[i], how == "nothing")
    times = in_turn(cases, 30)
    head("Invalid walkers (6 nodes): median milliseconds", "what is wrong", *levels)
    for how in ["nothing", *BROKEN]:
        row(how, *(f"{statistics.median(times[how, level]):.1f}" for level in levels))


def where_(a):
    for title, make, count in (("walkers, 6 nodes", lambda m: walker(m, random.Random(1)), 40),
                               ("200 nodes", lambda m: legs(m, 200, random.Random(1)), 2)):
        total, groups, parts = where("+ symmetries", make, count)
        head(f"Where the time goes: {title}, every schema ({total:.1f} ms a robot, with the timer's own cost)", "part", "ms", "share", "runs")
        for g, (t, n) in groups.items():
            row(g, f"{t:.1f}", f"{t / total:.0%}", f"{n:.0f}" if n else "")
        print("\nThe largest single parts:\n")
        for (group, name), (t, n) in parts.items():
            print(f"- {name} ({group}): {t:.2f} ms in {n:.0f} runs")


def whatif(a):
    columns, times = ((6, False), (50, False), (200, False), (6, True), (50, True)), {}
    for n, plain in columns:
        cases = {}
        for name, (settings, new) in whatifs().items():
            m, rng = model("+ symmetries", plain, settings), random.Random(2)
            robots = [walker(m, rng) if n == 6 else legs(m, n, rng) for _ in range(40 if n == 6 else 7)]

            def run(i, m=m, robots=robots, new=new):
                with swapped(**new):
                    return one(m, robots[i])
            cases[name] = run
            if n == 6 and not plain and "free" not in name:
                same_answers(model("+ symmetries", settings=EVERY_RUN), m, new, name)
        times[n, plain] = in_turn(cases, 40 if n == 6 else 7)
    head("What a change could save, with every schema: median milliseconds a robot", "change",
         *(f"{n} nodes{', numbers only' if plain else ''}" for n, plain in columns))
    for name in whatifs():
        row(name, *(f"{statistics.median(times[c][name]):.1f}" for c in columns))


def same_answers(reference: Model, m: Model, new: dict, name: str):
    """A change that saves time and misses a fault saves nothing."""
    def problems(m, robot):
        try:
            m.robot(robot)
        except cdrf.ValidationError as e:
            return [(p.pointer, p.message) for p in e.problems]
    for how in ["nothing", *BROKEN]:
        robot = broken(m, how, random.Random(5))
        with swapped(**new):
            got = problems(m, robot)
        assert got == problems(reference, robot), (name, how)


def memory() -> float:
    """What this process has now, in MB, where Linux says it. Its peak would hide what grows after a larger model is gone."""
    gc.collect()
    return next(int(line.split()[1]) / 1024 for line in open("/proc/self/status") if line.startswith("VmRSS"))


def batch(a):
    head(f"{a.batch} different walkers, one after another", "", "seconds", "ms a robot", "memory grown, MB")
    for level in LEVELS:
        for name, settings in MODULES.items():
            m, rng = model(level, settings=settings), random.Random(3)
            robots = [walker(m, rng) for _ in range(a.batch)]
            each(m, robots[:10])
            before = memory()
            t = sum(each(m, robots)) / 1e3
            row(f"{level}, {name}", f"{t:.1f}", f"{t * 1e3 / a.batch:.1f}", f"{memory() - before:.1f}")


TABLES = {"levels": levels, "sizes": sizes, "invalid": invalid, "where": where_, "whatif": whatif, "batch": batch,
          "profile": profile, "crossing": crossing, "floor": floor, "remember": remember, "remembered": remembered}

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("tables", nargs="*", help=f"which of {', '.join(TABLES)}; all when none is named")
    p.add_argument("--batch", type=int, default=1024)
    p.add_argument("--robots", type=int, default=100)
    p.add_argument("--sizes", type=int, nargs="+", default=[10, 50, 100, 200])
    a = p.parse_args()
    if unknown := set(a.tables) - set(TABLES):
        p.error(f"no table {', '.join(unknown)}")
    print(f"cdrf from {cdrf.__file__}", file=sys.stderr)
    warm_up()
    for name in a.tables or TABLES:
        TABLES[name](a)
