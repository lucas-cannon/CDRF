"""The settings a space is read with: the limits, what hitting one means, and reading a robot without its checks."""
import json
import time

import pytest

import cdrf
from cdrf import CheckLimits, NotFinished, Settings, Speed
from cdrf.cli import main
from cdrf.convert import mjcf
from newform import EXAMPLE, WALKER, edit, pinned, problems, read, schema, using

LENGTH = "nodes|l0|features|length"


class Slow:
    """A schema's Python that takes as long as a node says."""
    @staticmethod
    def wait(x):
        time.sleep(x.field("slow.for", default=0))
        return 1.0


SLOW = schema("slow", builds_on={"graph": "1.0"}, code=Slow, on={"graph.nodes": {
    "for": {"type": "real", "default": 0}, "waited": {"type": "real", "derive": "wait"}}})
STAR = """
def spin(x):
    return ["spun" for _ in range(x.field("busy.turns", default=0)) if False]
def deep(n):
    return 0 if n == 0 else 1 + deep(n - 1)
def dive(x):
    deep(x.field("busy.depth", default=0))
    return []
"""
BUSY = schema("busy", STAR, builds_on={"graph": "1.0"}, on={"graph.nodes": {
    "turns": {"type": "integer", "default": 0}, "depth": {"type": "integer", "default": 0}}},
    rules=[{"on": "graph.nodes", "check": "spin"}, {"on": "graph.nodes", "check": "dive"}])
BOTH = (SLOW, BUSY)
ROOMY = using(WALKER, *BOTH)


def limits(load_modules="once", **given):
    return Settings(speed=Speed(load_modules=load_modules), check_limits=CheckLimits(**given))


def robot(data):
    return pinned(data, BOTH)["robots"]["walker"]


@pytest.fixture(scope="module", params=["once", "every_run"])
def space(request):
    """The limits are the same, whichever way a run starts."""
    return read(ROOMY, BOTH, settings=limits(request.param, seconds_per_robot=0.5, steps_per_run=200))


# --- the settings ----------------------------------------------------------------------------------------------------
def test_every_setting_has_a_default():
    assert read(WALKER).settings == Settings() == Settings(speed=cdrf.Speed(), check_limits=CheckLimits(), diagnostics=cdrf.Diagnostics())
    d = CheckLimits()
    assert (d.seconds_per_robot, d.steps_per_run, d.seconds_to_load, d.cancelled) == (5, 10_000, 30, None)
    assert (d.call_depth, d.module_bytes, d.modules) == (64, 1_000_000, 128)
    assert Speed().load_modules == "once" and cdrf.Diagnostics().on_step is None


@pytest.mark.parametrize("name, value", [
    ("seconds_per_robot", 0), ("seconds_per_robot", float("inf")), ("seconds_to_load", float("nan")), ("seconds_to_load", "30"),
    ("steps_per_run", 1.5), ("call_depth", 0), ("module_bytes", -1), ("modules", True), ("cancelled", 3)])
def test_a_limit_is_a_positive_number(name, value):
    with pytest.raises(ValueError, match=name):
        CheckLimits(**{name: value})


@pytest.mark.parametrize("value", ["always", None, True])
def test_modules_are_loaded_one_way_or_the_other(value):
    with pytest.raises(ValueError, match="load_modules must be 'once' or 'every_run'"):
        Speed(load_modules=value)


def test_settings_are_not_in_the_hash():
    assert read(WALKER, settings=limits("every_run", seconds_per_robot=60)).space_hash == read(WALKER).space_hash


# --- each limit ------------------------------------------------------------------------------------------------------
def test_not_finished_is_no_verdict():
    assert not issubclass(NotFinished, ValueError) and not issubclass(NotFinished, cdrf.ValidationError)


@pytest.mark.parametrize("path, value, reason, step", [
    ("nodes|l0|slow|for", 0.6, "out of time", "slow.waited"),
    ("nodes|l0|busy|turns", 10**9, "too many steps", "busy.spin"),
    ("nodes|l0|busy|depth", 1000, "calls nested too deeply", "busy.dive"),
])
def test_a_robot_that_hits_a_limit(space, path, value, reason, step):
    with pytest.raises(NotFinished) as e:
        space.robot(robot(edit(ROOMY, f"robots|walker|{path}", value)), "a")
    assert (e.value.reason, e.value.step, e.value.robots, e.value.problems) == (reason, step, ["a"], [])
    assert str(e.value) == f"/robots/a: not finished: {reason} in {step}"
    assert space.robot(robot(ROOMY)).checked, "the next robot starts again"


def test_the_time_is_for_the_whole_robot_and_python_counts(space):
    slow = ROOMY
    for n in ("torso", "l0", "l1", "f0", "f1"):
        slow = edit(slow, f"robots|walker|nodes|{n}|slow|for", 0.15)  # each is well within it
    with pytest.raises(NotFinished, match="out of time in slow.waited"):
        space.robot(robot(slow))
    assert space.robot(robot(slow), check_limits=CheckLimits(seconds_per_robot=30))
    with pytest.raises(NotFinished):
        space.robot(robot(slow))  # the other limits were for that robot only


def test_the_work_limit_is_for_each_run(space):
    """Many elements share one run of a rule, and are tried one at a time when it is too much for one."""
    one = edit(ROOMY, "robots|walker|nodes|l0|busy|turns", 60_000)
    several = one
    for n in ("torso", "l1", "f0", "f1"):
        several = edit(several, f"robots|walker|nodes|{n}|busy|turns", 60_000)
    tight = CheckLimits(steps_per_run=400)
    with pytest.raises(NotFinished, match="too many steps in busy.spin"):
        space.robot(robot(edit(one, "robots|walker|nodes|l0|busy|turns", 600_000)), check_limits=tight)
    assert space.robot(robot(several), check_limits=tight)


def test_cancelling_a_robot(space):
    asked = []
    with pytest.raises(NotFinished) as e:
        space.robot(robot(ROOMY), check_limits=CheckLimits(cancelled=lambda: asked.append(1) or len(asked) > 20))
    assert e.value.reason == "cancelled" and e.value.step not in ("", "the robot's data")


def test_the_problems_found_so_far_come_with_it(space):
    bad = edit(edit(ROOMY, "robots|walker|nodes|l0|graph", {"colour": 1}), "robots|walker|nodes|l1|slow|for", 0.6)
    bad = robot(bad)
    bad["space"] = {**bad["space"], "name": "other"}
    with pytest.raises(NotFinished) as e:
        space.robot(bad)
    assert ["/robots/robot/space/name" in e.value.problems[0], "unknown entry 'colour'" in e.value.problems[1]] == [True, True]
    assert "unknown entry 'colour'" in str(e.value)


def test_a_schema_cannot_hide_it():
    class Hides:
        @staticmethod
        def hide(x):
            try:
                return x.field("slow.waited")
            except Exception:
                return 2.0
    hides = schema("hides", builds_on={"graph": "1.0", "slow": "1.0"}, code=Hides,
                   on={"graph.nodes": {"v": {"type": "real", "derive": "hide"}}})
    slow = edit(using(ROOMY, hides), "robots|walker|nodes|l0|slow|for", 0.3)
    with pytest.raises(NotFinished, match="out of time"):
        read(slow, (*BOTH, hides), settings=limits(seconds_per_robot=0.2))


def test_a_value_asked_for_later_is_work_of_its_own():
    m = read(ROOMY, BOTH, settings=limits(seconds_per_robot=0.5))
    l0 = m.robots["walker"].element("nodes", "l0")
    l0._values.clear()
    l0.raw = {**l0.raw, "slow": {"for": 0.6}}
    with pytest.raises(NotFinished) as e:
        l0.field("slow.waited")
    assert str(e.value) == "not finished: out of time in slow.waited"
    l0.raw = {**l0.raw, "slow": {"for": 0}}
    l0._values.clear()
    assert l0.field("slow.waited") == 1


# --- loading a space --------------------------------------------------------------------------------------------------
def of_types(star, **fields):
    return schema("big", star, builds_on={"graph": "1.0"}, on={"graph.node_types": {"n": {"type": "integer", "default": 0}, **fields}},
                  rules=[{"on": "graph.node_types", "check": "rule", "always": True}])


SPIN = of_types("def rule(x):\n    return [1 for _ in range(1000000000) if False]\n")


@pytest.mark.parametrize("given, reason", [
    ({"seconds_to_load": 0.2, "steps_per_run": 10**9}, "out of time in big.rule"), ({}, "too many steps in big.rule"),
    ({"module_bytes": 20}, "is too large in "), ({"modules": 1}, "too many Starlark modules in "),
    ({"cancelled": lambda: True}, "cancelled in the space's files"), ({"seconds_to_load": 1e-9}, "out of time in the space's files")])
def test_loading_a_space_has_limits(given, reason):
    with pytest.raises(NotFinished, match=reason) as e:
        read(using(WALKER, SPIN), (SPIN,), settings=limits(**given))
    assert e.value.robots == [] and str(e.value).startswith("/space: not finished: ")


def test_loading_and_a_robot_have_their_own_time():
    assert read(WALKER, settings=limits(seconds_per_robot=60, seconds_to_load=60)).robots
    with pytest.raises(NotFinished) as e:
        read(WALKER, settings=limits(seconds_per_robot=1e-9))
    assert e.value.robots == ["walker"]


def test_check_has_no_answer_either():
    with pytest.raises(NotFinished):
        cdrf.check(pinned(WALKER), settings=limits(seconds_per_robot=1e-9))


# --- a file of several robots ------------------------------------------------------------------------------------------
def several():
    """One robot that is out of steps, beside an invalid one on each side and a valid one."""
    good = ROOMY["robots"]["walker"]
    bad = edit(good, LENGTH, 9)
    return {**ROOMY, "robots": {"bad": bad, "stuck": edit(good, "nodes|l0|busy|turns", 10**9), "good": good, "worse": bad}}


def test_one_that_runs_out_does_not_stop_the_others():
    with pytest.raises(NotFinished) as e:
        read(several(), BOTH)
    assert e.value.robots == ["stuck"]
    assert [p.pointer.split("/")[2] for p in e.value.problems] == ["bad", "worse"]
    alone = {**several(), "robots": {k: r for k, r in several()["robots"].items() if k != "stuck"}}
    assert "\n".join(e.value.problems) == problems(alone, BOTH), "the others have the problems they always had"


def test_a_cancel_stops_the_whole_read():
    called = []

    def cancelled():
        called.append(1)
        return len(called) > before
    before = 10**9
    data = {**WALKER, "robots": {n: WALKER["robots"]["walker"] for n in "abc"}}
    read(data, settings=limits(cancelled=cancelled))
    before, called[:] = len(called) * 2 // 3, []
    with pytest.raises(NotFinished) as e:
        read(data, settings=limits(cancelled=cancelled))
    assert e.value.robots in (["a", "b", "c"], ["b", "c"]) and {s.reason for s in e.value.stops} == {"cancelled"}
    assert len(called) == before + 1, "nothing more was done"


# --- the command line ---------------------------------------------------------------------------------------------------
@pytest.fixture
def on_disk(tmp_path):
    """A file that brings the schema `busy` itself, as the command line has only what a file brings."""
    def f(robots):
        definition = {**BUSY.raw, "starlark": "busy.star"}
        (tmp_path / "busy.json").write_text(json.dumps(definition))
        (tmp_path / "busy.star").write_text(STAR)
        data = using(WALKER, BUSY, file="busy.json")
        data["space"]["files"] = {"busy.json": "sha256:" + "0" * 64, "busy.star": "sha256:" + "0" * 64}
        path = tmp_path / "f.cdrf"
        path.write_text(json.dumps(data))
        cdrf.update_files(path)
        data = json.loads(path.read_text())
        ref = {"name": data["space"]["name"], "hash": cdrf.space_hash(data["space"], base=tmp_path)}
        good = {**data["robots"]["walker"], "space": ref}
        made = {"good": good, "bad": edit(good, LENGTH, 9), "stuck": edit(good, "nodes|l0|busy|turns", 10**9)}
        path.write_text(json.dumps({**data, "robots": {r: made[r] for r in robots}}))
        return str(path)
    return f


@pytest.mark.parametrize("robots, code", [
    (["good"], 0), (["good", "bad"], 1), (["good", "stuck"], 3), (["bad", "stuck", "good"], 3)])
def test_check_exits_with(on_disk, capsys, robots, code):
    assert main(["check", on_disk(robots)]) == code
    out = capsys.readouterr().out
    assert ("/robots/bad/nodes/l0/features/length: 9 is outside" in out) == ("bad" in robots)
    assert ("/robots/stuck: not finished: too many steps in busy.spin" in out) == ("stuck" in robots)


def test_a_wrong_command_exits_with_2():
    with pytest.raises(SystemExit) as e:
        main(["chekc", "f"])
    assert e.value.code == 2


@pytest.mark.parametrize("command", [["inspect"], ["convert", "--to", "mjcf"]])
def test_the_other_commands_exit_with_3(on_disk, capsys, command):
    path = on_disk(["good", "stuck"])
    assert main([command[0], path, *command[1:]]) == 3
    assert "cdrf: /robots/stuck: not finished: too many steps in busy.spin" in capsys.readouterr().err


def test_hash_exits_with_3(on_disk, capsys, monkeypatch):
    """It runs no Starlark and reads no robot, so that nothing in it is under a limit today."""
    def stopped(*args, **options):
        raise NotFinished([cdrf.Stop("/space", "out of time", "the space's files")])
    monkeypatch.setattr("cdrf.cli.space_hash", stopped)
    assert main(["hash", on_disk(["good"])]) == 3 and "not finished" in capsys.readouterr().err


# --- without checks -----------------------------------------------------------------------------------------------------
REFUSED = [
    ("rule", edit(EXAMPLE, "robots|walker|nodes|torso|frames"), "no root is marked"),
    ("constraint", edit(WALKER, "space|constraints", [{"expr": "False", "description": "never"}]), "breaks the constraint never"),
]


@pytest.mark.parametrize("what, data, message", REFUSED, ids=[w for w, *_ in REFUSED])
def test_rules_and_constraints_are_skipped(what, data, message):
    assert message in problems(data)
    m = read({**data, "robots": {}})
    r = m.robot(pinned(data)["robots"]["walker"], check=False)
    assert r.checked is False
    with pytest.raises(cdrf.ValidationError, match=message):
        m.robot(pinned(data)["robots"]["walker"])


def test_a_node_joined_to_no_root_gets_no_pose():
    data = edit(EXAMPLE, "robots|walker|nodes|torso|frames")
    r = read({**data, "robots": {}}).robot(pinned(data)["robots"]["walker"], check=False)
    assert cdrf.layout(r).pose == {}


def test_the_check_of_a_value_type_is_skipped():
    """A direction has length 1: `frames` checks it, and here a robot sets one."""
    points = schema("points", builds_on={"graph": "1.0", "frames": "1.0"},
                    on={"graph.nodes": {"to": {"type": "frames.Direction", "optional": True}}})
    m = read(using(EXAMPLE, points), (points,))
    bad = edit(pinned(using(EXAMPLE, points), (points,))["robots"]["walker"], "nodes|l0|points", {"to": [2, 0, 0]})
    with pytest.raises(cdrf.ValidationError, match="a direction has length 1"):
        m.robot(bad)
    assert m.robot(bad, check=False).element("nodes", "l0").field("points.to") == [2, 0, 0]


@pytest.mark.parametrize("path, value, message", [
    (LENGTH, "long", "expected real"), (LENGTH, 9, "9 is outside"), ("nodes|l0|type", "Elbow", "there is no type 'Elbow'"),
    ("edges|e0|graph", ..., "required, but missing"), ("colour", 1, "unknown entry 'colour'")])
def test_a_value_that_cannot_be_read_is_still_refused(path, value, message):
    with pytest.raises(cdrf.ValidationError, match=message):
        read(WALKER).robot(edit(pinned(WALKER)["robots"]["walker"], path, value), check=False)


def test_python_that_meets_a_value_its_check_refuses():
    class Divides:
        @staticmethod
        def inverse(x):
            return 1 / x.field("part.size", default=1)
    part = schema("part", "def positive(v):\n    return [] if v > 0 else ['must be positive']\n", Divides, builds_on={"graph": "1.0"},
                  value_types={"Size": {"is": "real", "check": "positive"}},
                  on={"graph.nodes": {"size": {"type": "Size", "default": 1}, "inverse": {"type": "real", "derive": "inverse"}}})
    data = using(WALKER, part)
    m, bad = read(data, (part,)), edit(pinned(data, (part,))["robots"]["walker"], "nodes|l0|part", {"size": 0})
    with pytest.raises(cdrf.ValidationError, match="must be positive"):
        m.robot(bad)
    with pytest.raises(cdrf.ValidationError, match="part.inverse failed: ZeroDivisionError"):
        m.robot(bad, check=False)


def test_an_unchecked_robot_has_the_values_of_a_checked_one():
    m = read(EXAMPLE)
    checked, free = m.robots["walker"], m.robot(pinned(EXAMPLE)["robots"]["walker"], "walker", check=False)
    assert (checked.checked, free.checked) == (True, False)

    def values(r):
        out = {}
        for e in [r, *(x for s in m.types_of for x in r.elements(s))]:
            for holder in (e, e.type):
                for s in m.schemas.values():
                    for f in s.on.get(holder.section, {}) if holder else ():
                        out[e.section, e.id, holder.section, s.name, f] = holder.field(f"{s.name}.{f}", default=None)
        return out
    assert values(free) == values(checked)
    assert mjcf.convert(free).xml == mjcf.convert(checked).xml


def test_limits_hold_without_checks_too(space):
    slow = robot(edit(ROOMY, "robots|walker|nodes|l0|slow|for", 0.6))
    with pytest.raises(NotFinished, match="out of time in slow.waited"):
        space.robot(slow, check=False)


def test_a_skipped_check_counts_for_no_other_robot():
    data = REFUSED[0][1]
    m, r = read({**data, "robots": {}}), pinned(data)["robots"]["walker"]
    m.robot(r, check=False)
    with pytest.raises(cdrf.ValidationError, match="no root is marked"):
        m.robot(r)
