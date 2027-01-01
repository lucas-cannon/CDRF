"""Settings change how long an answer takes, and never the answer: the same problems, in the same order, and the same values.

Every setting that could go wrong is compared with the slow way, which loads modules for every run and remembers nothing. A new
setting under `speed` belongs in `SETTINGS`.
"""
import copy
import random
import sys

import pytest

import cdrf
from cdrf import CheckLimits, Diagnostics, NotFinished, Settings, Speed
from newform import EXAMPLE, ROOT, edit, schema, using

sys.path.insert(0, str(ROOT / "benchmarks"))
import time_rules  # noqa: E402

REFERENCE = Settings(speed=Speed(load_modules="every_run", remember="nothing"))
SETTINGS = {
    "the defaults": Settings(),  # the fastest
    "with a profiler": Settings(diagnostics=Diagnostics(on_step=lambda part: None)),
    "nothing remembered": Settings(speed=Speed(remember="nothing")),
    "checks remembered": Settings(speed=Speed(remember="checks")),
    "results remembered": Settings(speed=Speed(remember="results")),
    "everything remembered, modules loaded every run": Settings(speed=Speed(load_modules="every_run", remember="everything")),
    "few types remembered": Settings(speed=Speed(max_remembered=3)),
    "one type remembered": Settings(speed=Speed(max_remembered=1, remember="results")),
    "remembered when seen twice": Settings(speed=Speed(remember_after=2)),
    "nothing continuous remembered": Settings(speed=Speed(remember_continuous=False)),
    "some types never remembered": Settings(speed=Speed(never_remember=["Torso", "plastic", "knee_knee"])),
    "types remembered by a function": Settings(speed=Speed(should_remember=lambda kind, name, settings, times: (len(name) + times) % 2)),
    "what is remembered verified": Settings(diagnostics=Diagnostics(verify_remembered=True)),
}

# --- a space where everything can go wrong -----------------------------------------------------------------------------
ODD = schema("odd", """
load("frames", "depth")
def not_seven(v):
    return ["seven is refused"] if v == 7 else [] if v != 8 else [1 // (v - 8)]
def divides(x):
    return [] if 1 / x.field("odd.by") > 0 else ["is negative"]
def spins(x):
    return ["spun" for _ in range(x.field("odd.turns")) if False]
def _deep(n):
    return 0 if n == 0 else 1 + _deep(n - 1)
def dives(x):
    _deep(x.field("odd.depth"))
    return []
def asks_for_what_is_not_there(x):
    asked = x.field("odd.asks")
    return [] if asked == "" or x.robot().element("nodes", asked).field("odd.by") else ["nothing"]
def far(x):
    return [] if depth(x.robot()) < 50 else ["too far out"]
""", builds_on={"graph": "1.0", "frames": "1.0"},
             value_types={"NotSeven": {"is": "integer", "check": "not_seven"}},
             on={"graph.nodes": {"by": {"type": "real", "default": 1}, "turns": {"type": "integer", "default": 0},
                                 "depth": {"type": "integer", "default": 0}, "asks": {"type": "string", "default": ""},
                                 "number": {"type": "NotSeven", "default": 1}}},
             rules=[{"on": "graph.nodes", "check": c} for c in ("divides", "spins", "dives", "asks_for_what_is_not_there")]
             + [{"on": "robot", "check": "far", "always": True}])


class Sly:
    """Python that looks past the type it is asked about, or not, depending on a parameter."""
    def parts(x):
        return len(x.robot.elements("nodes"))

    def far(x):
        return float(len(x.robot.elements("nodes"))) if x.parameter("knee_radius") > 0.008 else 0.0

    def twice_far(x):
        return 2 * x.field("sly.far")

    def heavy(x):
        return x.element("material_types", "plastic").field("materials.density") * x.feature("length", default=1.0)

    def one(x):  # which of these two fails depends on which is asked for first
        return Sly._other(x, "sly.other")

    def other(x):
        return Sly._other(x, "sly.one")

    def _other(x, name):
        try:
            return x.field(name) + 1
        except ValueError as e:
            return len(str(e))

    def peek(x):
        return sum(n.type.field("sly.other") for n in x.elements("nodes") if n.id == "more")

    def told_where(value, x, at):
        return value + at


# On types, where a result may be remembered: each of these would be wrong in some later robot if it were reused there.
SLY = schema("sly", """
def even(v):
    return [] if v % 2 == 0 else ["is odd"]
def few_parts(x):
    return [] if len(x.robot().elements("nodes")) <= x.field("sly.most") else ["is in too large a robot"]
def not_too_much(x):
    return [] if not x.field("sly.list") or sum(x.field("sly.list")) * x.parameter("scale") <= 10 else ["is too much"]
def sees_a_heavy_material(x):
    return [] if x.element("material_types", "plastic").field("materials.density") <= x.field("sly.densest") else ["is of too heavy a material"]
def not_in_wind(x):
    return [] if x.element("material_types", "plastic").parameter("wind") < 5 else ["is blown away"]
def of_one_node(x):
    return [n.id + " is long" for n in x.robot().elements("nodes") if n.id == "l0" and n.feature("length", default=0) > 0.075]
""", Sly, builds_on={"graph": "1.0", "materials": "1.0"},
             value_types={"Even": {"is": "integer", "check": "even"}, "Place": {"is": "string"}},
             on={"graph.node_types": {
                 "list": {"type": "list<Even>", "default": [], "settable": True}, "place": {"type": "Place", "default": "", "settable": True},
                 "most": {"type": "integer", "default": 1000, "settable": True}, "densest": {"type": "real", "default": 1e9, "settable": True},
                 "own_id": {"type": "string", "optional": True},
                 "parts": {"type": "integer", "derive": "parts"}, "far": {"type": "real", "derive": "far"},
                 "twice_far": {"type": "real", "derive": "twice_far"}, "heavy": {"type": "real", "derive": "heavy"},
                 "one": {"type": "integer", "derive": "one"}, "other": {"type": "integer", "derive": "other"}},
                 "robot": {"peek": {"type": "integer", "derive": "peek"}}},
             rules=[{"on": "graph.node_types", "check": c} for c in ("few_parts", "not_too_much", "sees_a_heavy_material", "not_in_wind", "of_one_node")])
MOVER = schema("mover", code=Sly, builds_on={"sly": "1.0"}, changes={"sly.Place": "told_where"})
MADE = (ODD, SLY, MOVER)
SPACE = using(time_rules.across_a_join(), *MADE)
SPACE["space"]["schemas"]["components"] = {"version": "1.0"}  # the benchmark leaves it out
SPACE["space"]["node_types"]["Knee"]["sly"] = {"own_id": "${str(_cdrf_ref['of'])}"}  # the core's own names, which no author should use
SPACE["space"]["node_types"]["Torso"]["sly"] = {}
SPACE["space"]["parameters"]["wind"] = {"type": "real", "default": 0}
LIMITS = CheckLimits(seconds_per_robot=600, seconds_to_load=600, steps_per_run=300)  # no time limit: it is not exact

BROKEN = {
    "two roots in a piece": ("nodes|l1|frames", {"root": True}),
    "no root": ("nodes|torso|frames", {}),
    "an end with nothing": ("edges|e2|graph|ends|foot", ...),
    "an end at a node that is not there": ("edges|e2|graph|ends|foot|node", "f9"),
    "a parameter out of range": ("parameters|scale", 9),
    "a feature of the wrong type": ("nodes|l0|features|length", "long"),
    "a feature that is not there": ("nodes|l0|features|width", 1),
    "an unknown schema": ("nodes|l0|paint", {}),
    "a joint that starts outside its limits": ("edges|e3|joints|initial|hinge", 3),
    "a joint that is not there": ("edges|e3|joints|initial", {"knee": 0}),
    "a component of nothing": ("components|parts|left_leg", [{"node": "l9"}]),
    "another space": ("space|name", "other"),
    "another hash": ("space|hash", "sha256:" + "0" * 64),
    "a check that refuses": ("nodes|l0|odd|number", 7),
    "a check that fails": ("nodes|l0|odd|number", 8),
    "a rule that refuses": ("nodes|l0|odd|by", -1),
    "a rule that fails": ("nodes|l0|odd|by", 0),
    "a rule that asks for what is not there": ("nodes|l0|odd|asks", "l9"),
    "a rule that never ends": ("nodes|l0|odd|turns", 10**9),
    "a rule that calls too deep": ("nodes|l0|odd|depth", 1000),
    "a check on a type's value that refuses": ("nodes|l0|sly|list", [3]),
    "a tuple for a list": ("nodes|l0|sly|list", (2, 4)),
    "a list for a map": ("nodes|l0|features", []),
    "a list for a schema's data": ("nodes|l0|sly", []),
    "a rule on a type that reads a parameter": ("nodes|l0|sly|list", [4, 4, 4]),
    "a rule on a type that reads a material": ("nodes|l0|sly|densest", 10),
    "a rule on a type that reads the robot": ("nodes|l0|sly|most", 5),
    "a rule on a type that reads a parameter by way of a material": ("parameters|wind", 9),
    "a field that its type fixes": ("nodes|l0|sly|own_id", "l0"),
}
FINE = {  # valid, and the same types as one above or as each other, but for one thing
    "a list": ("nodes|l0|sly|list", [2, 4]),
    "the same list elsewhere": ("nodes|l1", {"type": "Knee", "features": {"length": 0.05}, "sly": {"list": [2, 4]}}),
    "a list, and another scale": ("nodes|l0|sly|list", [2, 4], "parameters|scale", 1.6),
    "another list": ("nodes|l0|sly|list", [4, 2]),
    "whole numbers": ("parameters|scale", 1),
    "the same numbers with a point": ("parameters|scale", 1.0),
    "another scale": ("parameters|scale", 1.9),
    "another length": ("nodes|l0|features|length", 0.06),
    "the same length on another part": ("nodes|l1|features|length", 0.06),
    "as large as it may be": ("nodes|l0|sly|most", 6),
    "a place": ("nodes|l0|sly|place", "here"),
    "the same place elsewhere": ("nodes|l1", {"type": "Knee", "features": {"length": 0.05}, "sly": {"place": "here"}}),
    "wide knees": ("parameters|knee_radius", 0.009),
    "no heavy material": ("nodes|l0|sly|densest", 1500, "parameters|scale", 1.2),
    "a limit of its own": ("edges|e2|joint_limits", {"range": {"hinge": [-0.1, 0.1]}}),
    "the same limit on another join": ("edges|e4|joint_limits", {"range": {"hinge": [-0.1, 0.1]}}),
}


def places(v, at=()):
    """The place of every value in some JSON."""
    for k, x in v.items() if isinstance(v, dict) else enumerate(v) if isinstance(v, list) else ():
        yield (*at, k)
        yield from places(x, (*at, k))


def changed(data, rng):
    """`data` with one value, anywhere in it, taken out, moved a little, or replaced by another one of it or by something odd."""
    data = copy.deepcopy(data)
    *way, last = rng.choice([p for p in places(data) if p != ("space",)])
    holder = data
    for k in way:
        holder = holder[k]
    v, how = holder[last], rng.random()
    if isinstance(v, (int, float)) and not isinstance(v, bool) and how < 0.7:
        holder[last] = v * rng.uniform(0.8, 1.2)
    elif how < 0.25:
        del holder[last]
    elif how < 0.8:
        other = data
        for k in rng.choice([p for p in places(data) if p[-1] == last or how < 0.4]):
            other = other[k]
        holder[last] = copy.deepcopy(other)
    else:
        holder[last] = rng.choice([0, 1, -1, 7, 2.5, 1e9, True, "", "in", "l0", "Knee", [], {}, None])
    return data


def robots(m):
    """name → a robot's JSON: valid ones, each known fault, and random changes."""
    rng, out = random.Random(1), {}
    ref = {"name": m.space.id, "hash": m.space_hash}
    plain = {**copy.deepcopy(EXAMPLE["robots"]["walker"]), "space": ref}
    out["the example"] = plain
    for i in range(4):
        out[f"valid {i}"] = time_rules.walker(m, rng)
    out["long legs"] = time_rules.legs(m, 12, rng)
    for how in time_rules.BROKEN:
        out[how] = time_rules.broken(m, how, rng)
    for how, (path, value) in BROKEN.items():
        out[how] = edit(plain, path, value)
    for how, (path, value, *more) in FINE.items():
        out[how] = edit(edit(plain, path, value), *more) if more else edit(plain, path, value)
    for how in ("as large as it may be", "wide knees"):  # the same types in a larger robot
        larger = out[how + ", larger"] = edit(out[how], "nodes|more", {"type": "Knee"})
        larger["edges"]["e5"] = edit(larger["edges"]["e4"], "graph|ends|knee|node", "more")
        larger["edges"]["e4"] = {"type": "knee_knee", "graph": {"ends": {"upper": {"node": "r0", "port": "out"}, "lower": {"node": "more", "port": "in"}}}}
    out["no heavy material, heavier"] = edit(out["no heavy material"], "parameters|scale", 1.9)
    out["two things"] = edit(out["a rule that refuses"], "nodes|torso|frames", {})
    for i in range(100):
        out[f"changed {i}"] = changed(rng.choice([plain, out["valid 0"]]), rng)
    return out


def outcome(f):
    """What `f` gives: every value of a robot, or every problem, or why it was not finished and what it had found."""
    try:
        r = f()
    except cdrf.ValidationError as e:
        return "invalid", [(p.pointer, p.message) for p in e.problems]
    except NotFinished as e:
        return "not finished", [(s.pointer, s.reason, s.step, s.robot) for s in e.stops], [(p.pointer, p.message) for p in e.problems]
    return "valid", repr(time_rules.values(r)) if isinstance(r, cdrf.Element) else ""


def opened(settings):
    return cdrf.read(SPACE, extra=MADE, settings=Settings(settings.speed, LIMITS, settings.diagnostics))


@pytest.fixture(scope="module")
def wanted():
    """name → (the robot's JSON, its outcome the slow way, the same when it is read without checks)."""
    m = opened(REFERENCE)
    return {name: (r, outcome(lambda: m.robot(r)), outcome(lambda: m.robot(r, check=False))) for name, r in robots(m).items()}


def test_the_robots_try_everything(wanted):
    """Or the comparison would show little."""
    for name in BROKEN | dict.fromkeys(time_rules.BROKEN):
        assert wanted[name][1][0] == ("not finished" if name in ("a rule that never ends", "a rule that calls too deep") else "invalid"), name
    for name in ("the example", "valid 0", "valid 1", "valid 2", "valid 3", "long legs", *FINE):
        assert wanted[name][1][0] == "valid", (name, wanted[name][1])
    assert wanted["as large as it may be, larger"][1][0] == wanted["no heavy material, heavier"][1][0] == "invalid"
    assert wanted["wide knees, larger"][1][0] == "valid" != wanted["wide knees, larger"][1][1] != wanted["wide knees"][1][1]
    assert sum(unchecked[0] == "valid" and checked[0] == "invalid" for _, checked, unchecked in wanted.values()) >= 10
    found = [w for name, (_, w, _) in wanted.items() if name.startswith("changed")]
    assert sum(w[0] == "valid" for w in found) >= 20 and sum(w[0] == "invalid" for w in found) >= 20
    assert sum(len(w[1]) > 1 for w in found if w[0] == "invalid") >= 5


@pytest.mark.parametrize("name", SETTINGS)
def test_the_same_robots(name, wanted):
    """Each twice, and once more without checks, in mixed order, so that what is kept of one robot is there for any other."""
    m, order = opened(SETTINGS[name]), [(robot, check) for robot in wanted for check in (True, True, False)]
    random.Random(2).shuffle(order)
    for robot, check in order:
        r, checked, unchecked = wanted[robot]
        assert outcome(lambda: m.robot(r, check=check)) == (checked if check else unchecked), (robot, check)


@pytest.mark.parametrize("name", SETTINGS)
def test_the_same_runs_are_stopped(name, wanted):
    """Whether a limit is hit does not depend on which modules were loaded before: loading has steps of its own."""
    reference, m, reasons = opened(REFERENCE), opened(SETTINGS[name]), set()
    r = edit(wanted["the example"][0], "nodes|l0|odd", {"turns": 4000, "depth": 9})
    given = [{"steps_per_run": n} for n in (1, 2, 3, 4, 5, 6, 8, 12, 300)] + [{"call_depth": n} for n in (1, 2, 5, 10, 20)] + [
        {"module_bytes": n} for n in (100, 1000, 3000, 10_000)] + [{"modules": 3}]
    given = [CheckLimits(seconds_per_robot=600, **g) for g in given]
    want = [outcome(lambda: reference.robot(r, check_limits=g)) for g in given]
    for i in random.Random(3).sample([*range(len(given))] * 2, 2 * len(given)):
        assert outcome(lambda: m.robot(r, check_limits=given[i])) == want[i], given[i]
        reasons.add(want[i][1][0][1] if want[i][0] == "not finished" else want[i][0])
    assert {"valid", "too many steps", "calls nested too deeply", "too many Starlark modules"} < reasons


@pytest.mark.parametrize("name", ["the defaults", "with a profiler"])  # nothing is remembered before there is a robot
def test_the_same_spaces(name):
    rng, kinds = random.Random(4), set()
    for _ in range(25):
        data = changed(SPACE["space"], rng)
        data = {**SPACE, "space": data}
        want, got = (outcome(lambda: cdrf.read(data, extra=MADE, settings=Settings(s.speed, LIMITS, s.diagnostics)))
                     for s in (REFERENCE, SETTINGS[name]))
        assert got == want
        kinds.add(got[0])
    assert kinds >= {"valid", "invalid"}
