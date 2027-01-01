"""The hook that tells of each part of the work, and the profiler in `benchmarks` that listens to it."""
import sys
import time

import pytest

import cdrf
from cdrf import CheckLimits, Diagnostics, NotFinished, Settings, Speed
from newform import EXAMPLE, ROOT, edit, pinned, read, schema, using

sys.path.insert(0, str(ROOT / "benchmarks"))
import profiler  # noqa: E402

ROBOT = pinned(EXAMPLE)["robots"]["walker"]
BROKEN = edit(ROBOT, "nodes|l1|features|length", 9)
BARE = edit(EXAMPLE, "robots", {})
SPEEDS = [Speed("once"), Speed("every_run")]


class Ticks:
    """A clock that goes on by one each time it is read."""
    def __init__(self):
        self.now = 0

    def __call__(self):
        self.now += 1
        return self.now


def listening(on_step, data=BARE, extra=(), speed=Speed(), **options):
    return read(data, extra, settings=Settings(speed=speed, diagnostics=Diagnostics(on_step=on_step), **options))


@pytest.mark.parametrize("value", [3, "print"])
def test_the_hook_is_a_function(value):
    with pytest.raises(ValueError, match="on_step"):
        Diagnostics(on_step=value)


@pytest.mark.parametrize("speed", SPEEDS, ids=str)
def test_every_part_that_begins_ends(speed):
    told = []
    m = listening(told.append, speed=speed)
    limits = CheckLimits(steps_per_run=1)
    for robot, error, given in ((ROBOT, None, None), (BROKEN, cdrf.ValidationError, None), (ROBOT, NotFinished, limits)):
        told.clear()
        if error is None:
            m.robot(robot, check_limits=given)
        else:
            with pytest.raises(error):
                m.robot(robot, check_limits=given)
        open_ = 0
        for i, part in enumerate(told):
            open_ += -1 if part is None else 1
            assert (open_ == 0) == (i == len(told) - 1), "one part, the robot, holds all the others"
        assert told[0] == ("robot", "", "the robot's data", "")
    with pytest.raises(cdrf.ValidationError):
        told.clear()
        listening(told.append, edit(BARE, "space|colour", 1))
    assert told.count(None) * 2 == len(told), "a space that is refused leaves none open either"


@pytest.mark.parametrize("speed", SPEEDS, ids=str)
def test_the_times_add_up_to_the_total(speed):
    clock = Ticks()
    p = profiler.Profile(clock)
    m = listening(p, speed=speed)
    p.clear()
    before = clock.now
    m.robot(ROBOT)
    assert sum(p.spent.values()) == clock.now - before - 1  # all from the first reading of the clock to the last
    assert set(p.spent) == set(p.calls) and not p.stack
    assert (profiler.LOADING in {group for group, *_ in p.spent}) == (speed.load_modules == "every_run")


def test_the_times_add_up_to_what_a_clock_outside_says():
    p = profiler.Profile()
    m, missed = listening(p), []
    for _ in range(10):
        p.clear()
        t = time.perf_counter()
        m.robot(ROBOT)
        t = time.perf_counter() - t
        assert sum(p.spent.values()) <= t
        missed.append(1 - sum(p.spent.values()) / t)
    assert min(missed) < 0.02  # the best of ten, as a busy machine may stop it between the two clocks


def test_a_schema_nobody_thought_of_has_its_own_rows(tmp_path):
    paint = profiler.made_up_schema(tmp_path)
    data = using(EXAMPLE, paint)
    data["space"]["node_types"]["Knee"]["paint"] = {"coat": {"layers": 2}}
    p = profiler.Profile()
    m = listening(p, {**data, "robots": {}}, (paint,))
    _, calls = p.by(lambda group, schema, name, whose: (group, name) if schema == "paint" else None)
    assert calls["checks on values", "some_paint"], "a value without expressions is checked with the space"
    p.clear()
    m.robot(pinned(data, (paint,))["robots"]["walker"])
    _, calls = p.by(lambda group, schema, name, whose: (group, name, whose) if schema == "paint" else None)
    assert set(calls) == {(profiler.VALUES, "", "node_types"), (profiler.PYTHON, "area", "node_types"),
                          ("rules", "can_be_painted", "rule on node_types")}


def test_what_python_waits_for_is_not_its_own():
    """A schema's Python that reads a value is not charged for working it out, nor for the core's answer."""
    class Code:
        @staticmethod
        def slow(x):
            time.sleep(0.02)
            return 1.0

        @staticmethod
        def asks(x):
            return x.robot.element("nodes", x.id).field("made.slow")
    made = schema("made", code=Code, builds_on={"graph": "1.0"}, on={"graph.nodes": {
        "asks": {"type": "real", "derive": "asks"}, "slow": {"type": "real", "derive": "slow"}}})
    data = using(EXAMPLE, made)
    p = profiler.Profile()
    listening(p, {**data, "robots": {}}, (made,)).robot(pinned(data, (made,))["robots"]["walker"])
    spent, _ = p.by(lambda group, schema, name, whose: name if group == profiler.PYTHON else None)
    assert spent["slow"] >= 0.02 * len(ROBOT["nodes"]) > 20 * spent["asks"]
