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

REFERENCE = Settings(speed=Speed(load_modules="every_run"))
SETTINGS = {
    "the defaults": Settings(),
    "with a profiler": Settings(diagnostics=Diagnostics(on_step=lambda part: None)),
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
SPACE = using(time_rules.across_a_join(), ODD)
SPACE["space"]["schemas"]["components"] = {"version": "1.0"}  # the benchmark leaves it out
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
    return cdrf.read(SPACE, extra=(ODD,), settings=Settings(settings.speed, LIMITS, settings.diagnostics))


@pytest.fixture(scope="module")
def wanted():
    """name → (the robot's JSON, its outcome the slow way)."""
    m = opened(REFERENCE)
    return {name: (r, outcome(lambda: m.robot(r))) for name, r in robots(m).items()}


def test_the_robots_try_everything(wanted):
    """Or the comparison would show little."""
    for name in BROKEN | dict.fromkeys(time_rules.BROKEN):
        assert wanted[name][1][0] == ("not finished" if name in ("a rule that never ends", "a rule that calls too deep") else "invalid"), name
    for name in ("the example", "valid 0", "valid 1", "valid 2", "valid 3", "long legs"):
        assert wanted[name][1][0] == "valid", wanted[name][1]
    found = [w for name, (_, w) in wanted.items() if name.startswith("changed")]
    assert sum(w[0] == "valid" for w in found) >= 20 and sum(w[0] == "invalid" for w in found) >= 20
    assert sum(len(w[1]) > 1 for w in found if w[0] == "invalid") >= 5


@pytest.mark.parametrize("name", SETTINGS)
def test_the_same_robots(name, wanted):
    """Each twice, in mixed order, so that what is kept of one robot is there for any other."""
    m, order = opened(SETTINGS[name]), [*wanted, *wanted]
    random.Random(2).shuffle(order)
    for robot in order:
        r, want = wanted[robot]
        assert outcome(lambda: m.robot(r)) == want, robot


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


@pytest.mark.parametrize("name", SETTINGS)
def test_the_same_spaces(name):
    rng, kinds = random.Random(4), set()
    for _ in range(25):
        data = changed(SPACE["space"], rng)
        data = {**SPACE, "space": data}
        want, got = (outcome(lambda: cdrf.read(data, extra=(ODD,), settings=Settings(s.speed, LIMITS, s.diagnostics)))
                     for s in (REFERENCE, SETTINGS[name]))
        assert got == want
        kinds.add(got[0])
    assert kinds >= {"valid", "invalid"}
