"""How long it takes to read and check robots, and where the time goes. Prints the tables of RESULTS.md.

    PYTHONPATH=src python benchmarks/time_rules.py [levels] [sizes] [invalid] [where] [whatif] [batch]

Without words it runs them all. The robots are made up from `examples/walker.cdrf`: a walker with other lengths and
parameters, or a torso with two long legs. It changes nothing in `cdrf`: `whatif` swaps parts of the core in this process
only, to see what a change could save. Times are of one process.
"""
from __future__ import annotations

import argparse
import copy
import gc
import json
import math
import random
import resource
import statistics
import sys
import time
from collections import Counter
from contextlib import contextmanager
from pathlib import Path

import cdrf
from cdrf.core import Model
from cdrf.settings import CheckLimits
from cdrf.starlark_runtime import Execution

WALKER = json.loads((Path(__file__).resolve().parents[1] / "examples" / "walker.cdrf").read_text())
BODIES = ["shapes", "visual", "collision", "mass", "materials", "contact", "rigid_body"]
JOINTS = ["joints", "joint_limits", "joint_dynamics", "drives", "sensors"]
LEVELS = {"graph": ["graph"], "+ frames": ["frames"], "+ bodies": BODIES, "+ joints": JOINTS, "+ symmetries": ["symmetries"]}
SYMMETRIES = {  # true of the walker's parts, and not in the example
    "Torso": {"turns": [{"axis": [0, 0, 1], "order": 2}]},
    "Knee": {"round": [{"axis": [1, 0, 0]}]},
    "Foot/Flat": {"turns": [{"axis": [1, 0, 0], "order": 2}]},
    "Foot/Ball": {"round": [{"axis": [1, 0, 0]}]},
}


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


def model(level: str, plain=False) -> Model:
    raw = space(level)
    return cdrf.read({"cdrf": "5.0", "space": numbers(raw) if plain else raw})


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
    """A laptop runs at twice its steady clock for the first seconds of a load."""
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        sum(range(10000))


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


def in_one_execution(self, raw, name="robot"):
    """All of a robot's Starlark in one execution, so that each module is loaded once for it and not once per run."""
    self._execution = Execution({s.name: s.source for s in self.schemas.values() if s.source})
    try:
        return ROBOT(self, raw, name)
    finally:
        self._execution = None


def in_kept_execution(self, raw, name="robot"):
    """One execution for all robots of a space: each module is loaded once. Its budget of time is then not per run."""
    if not hasattr(self, "_kept"):
        self._kept = Execution({s.name: s.source for s in self.schemas.values() if s.source},
                               CheckLimits(seconds_per_robot=1e6, steps_per_run=10**9))
    self._execution = self._kept
    try:
        return ROBOT(self, raw, name)
    finally:
        self._execution = None


NO_RULES = dict(_run_rule=lambda self, *a: None, said_of=lambda self, *a: [])


def whatifs():
    return {
        "as it is": {},
        "every rule free (the most that rules as data could save)": dict(_run_rule=NO_RULES["_run_rule"]),
        "every rule and every check on a value free": NO_RULES,
        "A. one execution per robot": dict(robot=in_one_execution),
        "B. one execution per space": dict(robot=in_kept_execution),
        "C. remember checks on equal values": dict(said_of=remembered()),
        "D. a rule on types once per different part": dict(_run_rule=one_of_each),
        "E. a rule on types once per part, remembered between robots": dict(_run_rule=remembered_parts()),
        "A + C": dict(robot=in_one_execution, said_of=remembered()),
        "B + C": dict(robot=in_kept_execution, said_of=remembered()),
        "B + C + E": dict(robot=in_kept_execution, said_of=remembered(), _run_rule=remembered_parts()),
        "B + C, and every rule free": dict(robot=in_kept_execution, said_of=remembered(), _run_rule=NO_RULES["_run_rule"]),
        "B, and every rule and check free": dict(robot=in_kept_execution, **NO_RULES),
    }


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
        for name, new in whatifs().items():
            m, rng = model("+ symmetries", plain), random.Random(2)
            robots = [walker(m, rng) if n == 6 else legs(m, n, rng) for _ in range(40 if n == 6 else 7)]

            def run(i, m=m, robots=robots, new=new):
                with swapped(**new):
                    return one(m, robots[i])
            cases[name] = run
            if n == 6 and not plain and "free" not in name:
                same_answers(m, new, name)
        times[n, plain] = in_turn(cases, 40 if n == 6 else 7)
    head("What a change could save, with every schema: median milliseconds a robot", "change",
         *(f"{n} nodes{', numbers only' if plain else ''}" for n, plain in columns))
    for name in whatifs():
        row(name, *(f"{statistics.median(times[c][name]):.1f}" for c in columns))


def same_answers(m: Model, new: dict, name: str):
    """A change that saves time and misses a fault saves nothing."""
    def problems(robot):
        try:
            m.robot(robot)
        except cdrf.ValidationError as e:
            return [(p.pointer, p.message) for p in e.problems]
    for how in ["nothing", *BROKEN]:
        robot = broken(m, how, random.Random(5))
        want = problems(robot)
        with swapped(**new):
            assert problems(robot) == want, (name, how)


def batch(a):
    head(f"{a.batch} different walkers, one after another", "", "seconds", "ms a robot", "memory grown, MB")
    for level, change in [*((level, "as it is") for level in LEVELS), ("+ symmetries", "B + C")]:
        m, rng = model(level), random.Random(3)
        robots = [walker(m, rng) for _ in range(a.batch)]
        before = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        with swapped(**whatifs()[change]):
            t = sum(each(m, robots)) / 1e3
        grown = (resource.getrusage(resource.RUSAGE_SELF).ru_maxrss - before) / 1024
        row(level + ("" if change == "as it is" else f", with {change}"), f"{t:.1f}", f"{t * 1e3 / a.batch:.1f}", f"{grown:.0f}")


TABLES = {"levels": levels, "sizes": sizes, "invalid": invalid, "where": where_, "whatif": whatif, "batch": batch}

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
