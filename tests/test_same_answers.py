"""Settings change how long an answer takes, and never the answer: the same problems, in the same order, and the same values.

Every setting that could go wrong is compared with the slow way, which loads modules for every run and remembers nothing. A new
setting under `speed` belongs in `SETTINGS`.
"""
import copy
import json
import random
import re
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
    "nothing remembered": Settings(speed=Speed(remember="nothing")),
    "checks remembered": Settings(speed=Speed(remember="checks")),
    "results remembered": Settings(speed=Speed(remember="results")),
    "everything remembered, modules loaded every run": Settings(speed=Speed(load_modules="every_run", remember="everything")),
    "few types remembered": Settings(speed=Speed(max_remembered=3)),
    "one type remembered": Settings(speed=Speed(max_remembered=1, remember="results")),
    # Two at once, to save time: neither can hide what the other does.
    "with a profiler, and remembered when seen twice": Settings(Speed(remember_after=2), diagnostics=Diagnostics(on_step=lambda part: None)),
    "nothing continuous remembered": Settings(speed=Speed(remember_continuous=False)),
    "some types never remembered, and others by a function": Settings(speed=Speed(
        never_remember=["Torso", "plastic", "knee_knee"], should_remember=lambda kind, name, settings, times: (len(name) + times) % 2)),
    "joins not remembered": Settings(speed=Speed(remember_joins=False)),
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


class Bond:
    def twice(x):
        return 2 * x.field("bond.reach") * x.parameter("scale")


# On joins and across them: each of these would be wrong in some later robot if it were recognised by too little.
BOND = schema("bond", """
def _ends(x):
    return [x.element("nodes", end["node"]) for end in x.field("graph.ends").values()]
def _load(x):
    return x.field("bond.load", default=0)
def holds(x):
    return ["is too weak at " + n.id for n in _ends(x) if _load(x) > n.field("bond.grip", default=1)] if _load(x) else []
def reaches(x):
    return ["is too long for its load"] if _load(x) and _load(x) * sum([n.feature("length", default=0) for n in _ends(x)]) > 0.095 else []
def type_reaches(x):
    return ["reaches too far for its load"] if _load(x) and _load(x) * x.type().field("bond.twice") > 0.32 else []
def no_wind(x):
    return ["is blown apart"] if _load(x) and _load(x) * x.parameter("wind") > 2 else []
def not_in_a_crowd(x):
    return ["has too much around it"] if _load(x) and len(x.robot().elements("nodes")) > 6 else []
def not_loose(x):
    return ["joins a loose part" for n in _ends(x) if n.field("bond.loose", default=False)]
def one_name(x):
    return ["is not allowed" for end in x.field("graph.ends").values() if end["node"] == "banned" or x.id == "forbidden"]
def one_part(x):  # which may be at either end
    return ["minds the length of l0"] if x.id == "e1" and x.element("nodes", "l0").feature("length", default=0) > 0.0795 else []
def one_type(x):  # of a part that is at neither end
    return ["minds the type of f1"] if x.id == "e1" and x.element("nodes", "f1").type().id == "Foot/Flat" else []
def about_its_part(x):
    members = x.field("graph.members")
    ends = x.element("edges", members["one"]["edge"]).field("graph.ends")
    return [] if "upper" not in ends or ends["upper"]["node"] == members["part"]["node"] else ["is about another part"]
def short(x):
    return [] if x.field("bond.reach") < 0.158 else ["reaches too far"]
""", Bond, builds_on={"graph": "1.0"},
              on={"graph.node_types": {"grip": {"type": "real", "default": 1, "settable": True}}, "graph.nodes": {"loose": {"type": "bool", "default": False}},
                  "graph.edges": {"load": {"type": "real", "default": 0}},
                  "graph.edge_types": {"reach": {"type": "real", "default": 0}, "grips": {"type": "real", "default": 0}, "heavy": {"type": "real", "default": 0},
                                       "own": {"type": "real", "default": 0, "settable": True},
                                       "twice": {"type": "real", "derive": "twice"}},
                  "graph.hyperedge_types": {"spread": {"type": "real", "default": 0}}},
              rules=[{"on": "graph.edges", "check": c} for c in ("holds", "reaches", "not_loose", "no_wind", "one_name", "one_part", "one_type", "not_in_a_crowd",
                                                                 "type_reaches")]
              + [{"on": "graph.edge_types", "check": "short"}, {"on": "graph.hyperedges", "check": "about_its_part"}])
MADE = (ODD, SLY, MOVER, BOND)
SPACE = using(time_rules.across_a_join(), *MADE)
SPACE["space"]["constraints"] = [c for c in SPACE["space"]["constraints"] if "drives." not in c["expr"]]  # slow, and much like "is_tree"
SPACE["space"]["schemas"]["components"] = {"version": "1.0"}  # the benchmark leaves it out
SPACE["space"]["node_types"]["Knee"]["sly"] = {"own_id": "${str(_cdrf_ref['of'])}"}  # the core's own names, which no author should use
SPACE["space"]["node_types"]["Torso"]["sly"] = {}
SPACE["space"]["node_types"]["Knee"]["bond"] = {}
for t, bond in {"torso_knee": {"reach": "${leg.length}"}, "knee_foot": {}, "knee_knee": {
        "reach": "${upper.length + lower.length + bond.own}", "grips": "${lower.bond.grip}", "heavy": "${upper.sly.heavy}"}}.items():
    SPACE["space"]["edge_types"][t]["bond"] = bond
# A type of join whose ends have the names of another's, and take other ports.
SPACE["space"]["edge_types"]["knee_foot_too"] = json.loads(json.dumps(SPACE["space"]["edge_types"]["knee_foot"]).replace(
    '"knee"', '"upper"').replace('"foot"', '"lower"').replace("${knee.", "${upper."))
SPACE["space"]["hyperedge_types"] = {"pair": {
    "graph": {"roles": {"one": {"edge": ["knee_knee", "torso_knee"]}, "other": {"edge": ["torso_knee"]}, "part": {"node": ["Knee"]}}},
    "bond": {"spread": "${one.bond.reach - other.bond.reach + part.length}"}}}
SPACE["space"]["constraints"].append({"on": {"edge": ["knee_knee"]}, "expr": "upper.length + 2 * lower.length <= 0.235"})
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
LOAD = ("edges|e1|bond", {"load": 0.9})
PAIR = ("hyperedges|pair", {"type": "pair", "graph": {"members": {"one": {"edge": "e1"}, "other": {"edge": "e3"}, "part": {"node": "l0"}}}})
JOINED = {  # the same types joined, and what differs: valid, and what to change
    "a load": (True, LOAD),
    "a load, and a weak part": (False, LOAD, ("nodes|l0|bond", {"grip": 0.8})),
    "a load, and a weaker part that holds": (True, LOAD, ("nodes|l0|bond", {"grip": 0.95})),
    "a load, and a weak part elsewhere": (True, LOAD, ("nodes|r0|bond", {"grip": 0.8})),
    "a load, and long parts": (False, LOAD, ("nodes|l0|features|length", 0.07)),
    "a load in the wind": (False, LOAD, ("parameters|wind", 4)),
    "a load on a larger scale": (False, LOAD, ("parameters|scale", 2)),
    "a join with a setting of its own": (True, ("edges|e1|bond", {"own": 0.01})),
    "a loose part": (False, ("nodes|l1|bond", {"loose": True})),
    "a part that is not loose": (True, ("nodes|l1|bond", {"loose": False})),
    "long parts": (False, ("nodes|l0|features|length", 0.08), ("nodes|l1|features|length", 0.079)),
    "the parts a knee joins the other way round": (True, ("nodes|l0|features|length", 0.04), ("nodes|l1|features|length", 0.05)),
    "a length that a join minds": (False, ("nodes|l0|features|length", 0.0798), ("nodes|l1|features|length", 0.03)),
    "the ends swapped": (False, ("edges|e1|graph|ends|upper|port", "in"), ("edges|e1|graph|ends|lower|port", "out")),
    "the parts at the ends swapped": (False, ("edges|e1|graph|ends|upper|node", "l1"), ("edges|e1|graph|ends|lower|node", "l0")),
    "another type of join": (True, ("edges|e2", {"type": "knee_foot_too", "graph": {"ends": {
        "upper": {"node": "l1", "port": "out"}, "lower": {"node": "f0", "port": "in"}}}})),
    "another type of join where it does not fit": (False, ("edges|e1|type", "knee_foot_too")),
    "a knee where a foot belongs": (False, ("nodes|f0|type", "Knee")),
    "one part at both ends": (False, ("edges|e1|graph|ends|lower|node", "l0")),
    "a foot that a join elsewhere minds": (False, ("nodes|f1", {"type": "Foot/Flat"})),
    "a pair": (True, PAIR),
    "a pair with a longer part": (True, PAIR, ("nodes|l1|features|length", 0.045)),
    "a pair with another part": (False, PAIR, ("hyperedges|pair|graph|members|part|node", "l1")),
    "a pair with another join": (True, PAIR, ("hyperedges|pair|graph|members|one|edge", "e0")),
    "a pair with both": (True, PAIR, ("hyperedges|pair|graph|members|part|node", "l1"), ("hyperedges|pair|graph|members|one|edge", "e0")),
    "a pair of the wrong things": (False, PAIR, ("hyperedges|pair|graph|members|other|edge", "e1")),
}


def renamed(r, **names):
    """A robot with other ids for some of its nodes and edges, old=new."""
    return json.loads(re.sub(r'"(\w+)"', lambda m: f'"{names.get(m[1], m[1])}"', json.dumps(r)))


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
    for how, (_, *edits) in JOINED.items():
        out[how] = plain
        for path, value in edits:
            out[how] = edit(out[how], path, value)
    for new in ("banned", "allowed"):
        out[f"a part called {new}"] = renamed(plain, l1=new)
    for new in ("forbidden", "free"):
        out[f"a join called {new}"] = renamed(plain, e1=new)
    out["the same, by other names"] = renamed(out["a length that a join minds"], l0="l1", l1="l0")
    out["a pair whose join is the other way round"] = edit(renamed(plain, l0="l1", l1="l0"), *PAIR)
    out["joins by each other's names"] = renamed(plain, e1="e2", e2="e1")
    out["a length that a join elsewhere minds"] = renamed(out["a length that a join minds"], e1="e2", e2="e1")
    for how in ("as large as it may be", "wide knees", "a load"):  # the same types in a larger robot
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
    for name in JOINED:
        assert wanted[name][1][0] == ("valid" if JOINED[name][0] else "invalid"), (name, wanted[name][1])
    for name in ("the same, by other names", "joins by each other's names", "a part called allowed", "a join called free"):
        assert wanted[name][1][0] == "valid", (name, wanted[name][1])
    for name in ("a length that a join elsewhere minds", "a pair whose join is the other way round", "a part called banned", "a join called forbidden", "a load, larger"):
        assert wanted[name][1][0] == "invalid", name
    assert wanted["wide knees, larger"][1][0] == "valid" != wanted["wide knees, larger"][1][1] != wanted["wide knees"][1][1]
    assert sum(unchecked[0] == "valid" and checked[0] == "invalid" for _, checked, unchecked in wanted.values()) >= 10
    found = [w for name, (_, w, _) in wanted.items() if name.startswith("changed")]
    assert sum(w[0] == "valid" for w in found) >= 20 and sum(w[0] == "invalid" for w in found) >= 20
    assert sum(len(w[1]) > 1 for w in found if w[0] == "invalid") >= 5


@pytest.mark.parametrize("name", SETTINGS)
def test_the_same_robots(name, wanted):
    """Each twice, and once more without checks, in mixed order. The second time all others have been read, so that what is kept
    of any is there."""
    m, rng = opened(SETTINGS[name]), random.Random(2)
    first, again = [(robot, check) for robot in wanted for check in (True, False)], [(robot, True) for robot in wanted]
    for robot, check in rng.sample(first, len(first)) + rng.sample(again, len(again)):
        r, checked, unchecked = wanted[robot]
        assert outcome(lambda: m.robot(r, check=check)) == (checked if check else unchecked), (robot, check)


@pytest.fixture(scope="module")
def stopped(wanted):
    """A robot, limits to read it under, and its outcome under each the slow way."""
    reference = opened(REFERENCE)
    r = edit(wanted["the example"][0], "nodes|l0|odd", {"turns": 4000, "depth": 9})
    given = [{"steps_per_run": n} for n in (1, 2, 3, 4, 5, 6, 8, 12, 300)] + [{"call_depth": n} for n in (1, 2, 5, 10, 20)] + [
        {"module_bytes": n} for n in (100, 1000, 3000, 10_000)] + [{"modules": 3}]
    given = [CheckLimits(seconds_per_robot=600, **g) for g in given]
    return r, given, [outcome(lambda: reference.robot(r, check_limits=g)) for g in given]


@pytest.mark.parametrize("name", SETTINGS)
def test_the_same_runs_are_stopped(name, stopped):
    """Whether a limit is hit does not depend on which modules were loaded before: loading has steps of its own."""
    (r, given, want), m, reasons = stopped, opened(SETTINGS[name]), set()
    for i in random.Random(3).sample([*range(len(given))] * 2, 2 * len(given)):
        assert outcome(lambda: m.robot(r, check_limits=given[i])) == want[i], given[i]
        reasons.add(want[i][1][0][1] if want[i][0] == "not finished" else want[i][0])
    assert {"valid", "too many steps", "calls nested too deeply", "too many Starlark modules"} < reasons


@pytest.mark.parametrize("name", ["the defaults", "with a profiler, and remembered when seen twice"])  # nothing is remembered before there is a robot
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
