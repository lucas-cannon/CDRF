"""What is remembered of configured types: which, how much of them, and when it is not used. That no answer changes by it is
tested in `test_same_answers.py`."""
import copy
import itertools
from collections import Counter

import pytest

import cdrf
from cdrf import CheckLimits, Diagnostics, NotFinished, RememberedDiffers, Settings, Speed, ValidationError
from newform import EXAMPLE, edit, pinned, read, schema, using

BARE = edit(EXAMPLE, "robots", {})
ROBOT = pinned(EXAMPLE)["robots"]["walker"]
NODES, TYPES = len(ROBOT["nodes"]), ("node_types", "edge_types", "material_types")


class Work:
    """A space, and the parts of the work done to read a robot in it."""
    def __init__(self, data=BARE, extra=(), verify=False, **speed):
        self.told = []
        self.m = read(data, extra, settings=Settings(Speed(**speed), diagnostics=Diagnostics(self.told.append, verify)))

    def __call__(self, robot=ROBOT, **options) -> Counter:
        """(sort, schema, name) → how often, of what was done on types."""
        self.told.clear()
        self.m.robot(robot, **options)
        return Counter(part[:3] for part in self.told if part and part[0] != "answer" and (part[3] in TYPES or part[0] == "check"))

    def knees(self, robot=ROBOT, **options) -> int:
        """Of how many nodes the mass is worked out anew."""
        return self(robot, **options)["python", "rigid_body", "inertial"]

    @property
    def kept(self) -> list:
        """(type, what the robot sets on it) of each that is kept, the one used longest ago first."""
        return [base[1:] for base, _ in self.m._memory.kept]


def lengths(*of, **parameters):
    """The walker with other lengths of its three knees."""
    r = copy.deepcopy(ROBOT)
    for n, length in zip(("l0", "l1", "r0"), of):
        r["nodes"][n]["features"] = {"length": length}
    return {**r, "parameters": parameters}


# --- how much is remembered ------------------------------------------------------------------------------------------
def test_everything_remembered_leaves_nothing_to_do_on_a_type():
    work = Work()
    assert work()["python", "rigid_body", "inertial"] == NODES
    assert not work()
    assert not work(edit(ROBOT, "nodes|torso|frames|anchor", {})), "the same settings, written again"


def sorts(done):
    return {sort for sort, *_ in done}


def test_each_level_holds_the_one_before():
    first, again = {}, {}
    for level in ("nothing", "checks", "results", "everything"):
        work = Work(remember=level)
        first[level], again[level] = work(), work()
    assert all(f.keys() == first["nothing"].keys() for f in first.values())
    assert again["nothing"] == first["nothing"] and {"rule", "check", "constraint", "python", "value"} <= sorts(first["nothing"])
    assert sorts(again["checks"]) & {"rule", "check", "constraint"} == set()
    assert again["checks"]["python", "rigid_body", "inertial"] == NODES
    assert again["results"]["python", "rigid_body", "inertial"] == 0 and again["results"]["value", "shapes", "geometry"] > 0
    assert again["everything"].keys() == set()
    done = [sum(again[level].values()) for level in again]
    assert done == sorted(done, reverse=True) and len(set(done)) == 4


def test_the_node_itself_is_no_part_of_it():
    """Its id, what it is joined to, and the robot's name."""
    work = Work()
    work(lengths(0.03, 0.04, 0.06))
    other = copy.deepcopy(ROBOT)
    other["nodes"] = {k: v for k, v in reversed(lengths(0.06, 0.03, 0.04)["nodes"].items())}
    assert not work(other, name="other")


def test_a_setting_or_a_parameter_that_is_read_makes_another():
    work = Work()
    work()
    assert work.knees(lengths(0.05, 0.04, 0.033)) == 1
    assert work.knees(edit(ROBOT, "parameters", {"scale": 1.0, "knee_radius": 0.006})) == 0, "a default is a value like any other"
    made = work(edit(ROBOT, "parameters", {"knee_radius": 0.007}))
    assert made["python", "rigid_body", "inertial"] == 3, "only the knees read it"


def test_a_part_whose_mass_comes_from_its_material_is_another_with_another_density():
    data = edit(BARE, "space|material_types|plastic|materials|density", "${1000 * scale}")
    work = Work(data)
    light, heavy = ({**pinned(data)["robots"], **ROBOT, "space": {"name": work.m.space.id, "hash": work.m.space_hash},
                     "parameters": {"scale": s}} for s in (1.0, 2.0))
    mass = [[n.field("rigid_body.inertial")["mass"] for n in work.m.robot(r).elements("nodes")] for r in (light, heavy, light, heavy)]
    assert mass[0] == mass[2] and mass[1] == mass[3]
    assert all(b > a * 1.5 for a, b in zip(*mass[:2]))


def test_what_a_remembered_material_read_counts_for_a_new_part():
    """The ball's mass is worked out from a density that was remembered, which still depends on the scale."""
    data = edit(BARE, "space|material_types|plastic|materials|density", "${1000 * scale}")
    masses = {}
    for warm in (False, True):
        m = read(data, settings=Settings(Speed(remember="everything" if warm else "nothing")))
        robot = {**ROBOT, "space": {"name": m.space.id, "hash": m.space_hash}}
        ball = edit(robot, "nodes|f1|features|pattern", "plain")
        masses[warm] = [m.robot({**r, "parameters": {"scale": s}}).element("nodes", "f1").field("rigid_body.inertial")["mass"]
                        for r, s in ((robot, 1.0), (ball, 1.0), (ball, 2.0), (robot, 2.0))]
    assert masses[True] == masses[False] and len(set(masses[True])) == 2


def test_a_robot_that_changes_a_value_it_was_given_changes_no_other():
    m = read(BARE)
    a, b = m.robot(ROBOT), m.robot(ROBOT)
    a.element("nodes", "l0").field("graph.ports").clear()
    assert b.element("nodes", "l0").field("graph.ports") and m.robot(ROBOT).element("nodes", "l0").field("graph.ports")
    assert b.element("nodes", "l0").type.instance is b.element("nodes", "l0")


# --- what is never used ----------------------------------------------------------------------------------------------
@pytest.mark.parametrize("path, value", [("nodes|f1|frames", {"root": True}), ("nodes|l0|features|length", 9)])
def test_an_invalid_robot_leaves_nothing(path, value):
    work = Work()
    for _ in range(2):
        with pytest.raises(ValidationError):
            work(edit(ROBOT, path, value))
    assert not work.kept and work.knees() == NODES


def test_nor_does_one_that_was_not_finished():
    work = Work()
    for limits in (CheckLimits(steps_per_run=1), CheckLimits(cancelled=lambda: len(work.told) > 900)):
        with pytest.raises(NotFinished):
            work(check_limits=limits)
    assert not work.kept and work.knees() == NODES


ODD = schema("odd", "def even(v):\n    return [] if v % 2 == 0 else ['is odd']\n"
                    "def small(x):\n    return [] if x.field('odd.number') < 10 else ['is large']\n",
             builds_on={"graph": "1.0"}, value_types={"Even": {"is": "integer", "check": "even"}},
             on={"graph.node_types": {"number": {"type": "Even", "default": 0, "settable": True}}},
             rules=[{"on": "graph.node_types", "check": "small"}])


@pytest.mark.parametrize("level", ["checks", "results", "everything"])
@pytest.mark.parametrize("number, why", [(3, "is odd"), (20, "is large")])
def test_a_check_that_was_skipped_is_not_remembered_as_passed(level, number, why):
    data = using(EXAMPLE, ODD)
    robot = edit(pinned(data, (ODD,))["robots"]["walker"], "nodes|l0|odd|number", number)
    work = Work({**data, "robots": {}}, (ODD,), remember=level)
    for _ in range(2):
        work(robot, check=False)
        with pytest.raises(ValidationError, match=why):
            work(robot)


def test_an_unchecked_robot_leaves_values_for_others_like_it():
    work = Work()
    assert work.knees(check=False) == NODES and work.knees(check=False) == 0
    assert work.knees() == NODES, "a checked one starts anew"
    assert work.knees() == 0 and not work(check=False), "and what it leaves serves both"
    work = Work(remember="checks")
    work(check=False)
    assert not work.kept, "there is nothing in it"


def test_what_passed_under_wider_limits_is_not_used_under_narrower_ones():
    work = Work()
    narrow, wide = CheckLimits(steps_per_run=500), CheckLimits(steps_per_run=20_000, seconds_per_robot=60)
    work()
    assert work.knees(check_limits=wide) == 0
    assert work.knees(check_limits=narrow) == NODES
    assert work.knees(check_limits=narrow) == work.knees() == 0


def test_what_could_not_be_worked_out_is_tried_again():
    """A value that needs a schema's missing Python, and the rule that reads it, were not checked, so they did not pass."""
    made = schema("made", star="def fine(x):\n    return [] if x.field('made.lost') > 0 else ['is not']\n", builds_on={"graph": "1.0"},
                  on={"graph.node_types": {"lost": {"type": "real", "derive": "lost"}, "there": {"type": "real", "default": 1}}},
                  rules=[{"on": "graph.node_types", "check": "fine"}])
    data = edit(using(EXAMPLE, made), "space|node_types|Knee|made", {})
    work = Work({**data, "robots": {}}, (made,))
    robot = pinned(data, (made,))["robots"]["walker"]
    for again in (False, True, True):
        done = work(robot)
        assert done["value", "made", "lost"] >= NODES and done["rule", "made", "fine"] > 0
        assert (done["value", "made", "there"] == 0) == again
        with pytest.raises(cdrf.Unavailable):
            work.m.robot(robot).element("nodes", "l0").field("made.lost")


# --- what is worth keeping -------------------------------------------------------------------------------------------
def test_the_one_used_longest_ago_goes():
    work = Work(max_remembered=12)
    work()
    assert len(work.kept) == 11  # the torso, three knees, two feet, the plastic, and three types of edge, one as two
    for i in range(30):
        assert work.knees(lengths(0.05, 0.04, 0.03 + i * 1e-4)) == 1
        memory = work.m._memory
        assert len(memory.kept) <= 12 and sum(n for _, n in memory._names.values()) == len(memory.kept)
        assert {base for base, _ in memory.kept} == memory._names.keys()
    assert work.knees(lengths(0.05, 0.04, 0.03)) == 1, "the first was dropped, while those in every robot stayed"


def test_few_places_for_many_types():
    work = Work(max_remembered=1)
    for _ in range(3):
        assert work.knees() >= NODES - 1
        assert len(work.kept) == 1


def test_a_type_is_kept_when_seen_often_enough():
    work = Work(remember_after=3)
    assert [work.knees() for _ in range(4)] == [NODES, NODES, NODES, 0]
    assert not work.m._memory._times
    work = Work(remember_after=2, max_remembered=5)
    for i in range(20):
        work(lengths(0.05, 0.04, 0.03 + i * 1e-4))
        assert len(work.m._memory._times) <= 5, "counting takes no more places than keeping"


def test_types_that_are_never_remembered():
    work = Work(never_remember=["Knee", "plastic"])
    work()
    assert {name for name, _ in work.kept}.isdisjoint({"Knee", "plastic"}) and len(work.kept) >= 5
    assert work.knees() == 3


def test_a_function_says_which_are_worth_it():
    asked = []

    def only_knees(kind, name, settings, times):
        asked.append((kind, name, copy.deepcopy(settings), times))
        settings.clear()  # its own copy
        return name == "Knee" and times >= 2
    work = Work(should_remember=only_knees, never_remember=["Torso"])
    assert [work.knees() for _ in range(3)] == [NODES, NODES, NODES - 3]
    assert ("node", "Knee", {"features": {"length": 0.05}}, 1) in asked and ("node", "Knee", {}, 2) in asked
    assert ("edge", "torso_knee", {"joints": {"initial": {"hinge": -0.5}}}, 3) in asked
    assert {kind for kind, *_ in asked} == {"node", "edge", "material"}
    assert not any(name == "Torso" for _, name, *_ in asked), "the list comes first"
    assert not any(name == "Knee" and times > 2 for _, name, _, times in asked), "nor is it asked about one that is kept"
    asked.clear()
    Work(should_remember=only_knees, remember_after=2)()
    assert not asked, "nor about one that was not seen often enough"


def test_continuous_values_may_be_left_out():
    work, plain = Work(remember_continuous=False), edit(ROBOT, "parameters", {})
    work(plain)
    assert {(name, said) for name, said in work.kept if name in ("Knee", "torso_knee")} == {("Knee", ""), ("torso_knee", "")}
    assert ("Foot/Ball", '{"features": {"pattern": "spotted"}}') in work.kept, "a choice from a list is not continuous"
    assert work.knees(plain) == 2
    work = Work(remember_continuous=False)
    work(edit(ROBOT, "parameters", {"knee_radius": 0.006}))
    assert ("Knee", "") not in work.kept
    assert {"Foot/Flat", "Torso"} <= {name for name, _ in work.kept}, "they do not read the parameter that the robot sets"
    work(edit(ROBOT, "nodes|torso|frames|anchor", {"xyz": [0, 0, 1]}))
    assert [said for name, said in work.kept if name == "Torso"] == ['{"frames": {"anchor": {}}}'], "only a place that is given holds numbers"


@pytest.mark.parametrize("declared, kept", [
    ({"type": "real", "default": 1}, False), ({"type": "real", "default": 1, "values": [1, 2]}, True),
    ({"type": "integer", "default": 1}, True)])
def test_a_number_is_continuous_when_it_has_no_list(declared, kept):
    data = edit(BARE, "space|node_types|Foot/Flat|features", {"size": declared})
    work = Work(data, remember_continuous=False)
    ref = {"name": work.m.space.id, "hash": work.m.space_hash}
    work({**edit(ROBOT, "nodes|f0|features", {"size": 2}), "space": ref})
    assert any(name == "Foot/Flat" for name, _ in work.kept) == kept


def test_a_robot_that_reads_more_parameters_than_another():
    """The same type and settings may read a parameter in one robot and not in the next."""
    class Code:
        def far(x):
            return x.parameter("b") if x.parameter("a") > 1 else 0.0
    made = schema("made", code=Code, builds_on={"graph": "1.0"}, on={"graph.node_types": {"far": {"type": "real", "derive": "far"}}})
    data = edit(using(EXAMPLE, made), "space|parameters", {**EXAMPLE["space"]["parameters"], "a": {"type": "real", "default": 0},
                                                         "b": {"type": "real", "default": 0}})
    robot, m = pinned(data, (made,))["robots"]["walker"], read({**data, "robots": {}}, (made,))
    for _ in range(2):
        for a, b in itertools.product((0, 2, 3), (4, 5)):
            r = m.robot({**robot, "parameters": {"a": a, "b": b}})
            assert r.element("nodes", "l0").field("made.far") == (b if a > 1 else 0)


def test_a_setting_says_what_a_type_reads():
    """What is the same in two configured types is kept once, so what is not must be told apart."""
    class Code:
        def parts(x):
            return len(x.robot.elements("nodes")) if x.field("made.looks") else 0
        def scaled(x):
            return x.parameter("a") if x.field("made.looks") else 0.0
    made = schema("made", code=Code, builds_on={"graph": "1.0"}, star="""
def few(x):
    return ["is in too large a robot"] if x.field("made.looks") and len(x.robot().elements("nodes")) > 6 else []
""", on={"graph.node_types": {"looks": {"type": "bool", "default": False, "settable": True}, "parts": {"type": "integer", "derive": "parts"},
                              "scaled": {"type": "real", "derive": "scaled"}}}, rules=[{"on": "graph.node_types", "check": "few"}])
    data = edit(using(EXAMPLE, made), "space|parameters", {**EXAMPLE["space"]["parameters"], "a": {"type": "real", "default": 0}})
    for t in data["space"]["node_types"]:
        data = edit(data, f"space|node_types|{t}|made", {})
    robot, m = pinned(data, (made,))["robots"]["walker"], read({**data, "robots": {}}, (made,))
    assert len(robot["nodes"]) == 6
    looks = edit(robot, "nodes|l0|made", {"looks": True})
    for a in (1, 2, 1, 3):
        for r, parts in ((robot, 0), (looks, 6)):
            knee = m.robot({**r, "parameters": {"a": a}}).element("nodes", "l0")
            assert (knee.field("made.parts"), knee.field("made.scaled")) == (parts, a if parts else 0)
    more = copy.deepcopy({**looks, "parameters": {"a": 1}})
    more["nodes"]["f9"] = {"type": "Foot/Flat", "frames": {"root": True}}
    with pytest.raises(ValidationError, match="too large a robot"):
        m.robot(more)


@pytest.mark.parametrize("given", [
    {"remember": "all"}, {"remember": None}, {"max_remembered": 0}, {"max_remembered": 2.5}, {"remember_after": 0}, {"remember_after": True},
    {"remember_continuous": 1}, {"never_remember": "Knee"}, {"never_remember": [3]}, {"never_remember": None}, {"should_remember": "Knee"}])
def test_settings_that_cannot_be(given):
    with pytest.raises(ValueError, match=next(iter(given))):
        Speed(**given)


def test_the_settings_by_default():
    assert Speed() == Speed("once", "everything", 5000, 1, True, [], None)
    assert Diagnostics().verify_remembered is False
    with pytest.raises(ValueError, match="verify_remembered"):
        Diagnostics(verify_remembered=1)


# --- verifying -------------------------------------------------------------------------------------------------------
def clocked(**definition):
    """A space with a schema whose Python reads a clock: a number that goes up at each call."""
    clock = itertools.count()

    class Code:
        def now(x):
            return next(clock) // NODES  # the same throughout one robot

        def late(value, x):
            return None
    return schema("clock", code=Code, star="def early(x):\n    return [] if x.field('clock.now') < 3 else ['is late']\n",
                  builds_on={"graph": "1.0"}, on={"graph.node_types": {"now": {"type": "integer", "derive": "now"}}}, **definition)


@pytest.mark.parametrize("level", ["results", "everything"])
def test_python_that_reads_a_clock_is_caught(level):
    made = clocked()
    data = using(EXAMPLE, made)
    robot = pinned(data, (made,))["robots"]["walker"]
    work = Work({**data, "robots": {}}, (made,), remember=level)
    work(robot), work(robot)  # unnoticed
    work = Work({**data, "robots": {}}, (made,), verify=True, remember=level)
    work(robot)
    with pytest.raises(RememberedDiffers, match=r"/space/node_types/\w+/clock/now: was \d+ when it was remembered, and is now \d+"):
        work(robot)
    assert not issubclass(RememberedDiffers, ValueError), "it is no verdict on the robot"


@pytest.mark.parametrize("what", ["rule clock.early", "the constraint at /space/constraints/0"])
def test_what_passed_and_now_does_not_is_caught(what):
    rule = what.startswith("rule")
    made = clocked(rules=[{"on": "graph.node_types", "check": "early"}] if rule else [])
    data = edit(using(EXAMPLE, made), "space|node_types|Knee|clock", {})
    if not rule:
        data["space"]["constraints"] = [{"on": {"node": ["Knee"]}, "expr": "clock.now < 3", "description": "is late"}]
    robot = pinned(data, (made,))["robots"]["walker"]
    work = Work({**data, "robots": {}}, (made,), verify=True, remember="checks")
    with pytest.raises(RememberedDiffers, match=f"{what} passed when it was remembered, and now: .*is late"):
        for _ in range(6):
            work(robot)


def test_verifying_works_everything_out_again_and_finds_the_standard_schemas_in_order():
    work = Work(verify=True)
    first = work()
    assert work() == first and work.kept
    assert work(lengths(0.05, 0.04, 0.03))["python", "rigid_body", "inertial"] == NODES
