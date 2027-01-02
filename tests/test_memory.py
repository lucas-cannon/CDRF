"""A program may check thousands of robots in one process, so a check must give its memory back."""
import gc
import os
import subprocess
import sys
import weakref

import pytest

import cdrf
from cdrf import CheckLimits, NotFinished
from cdrf.starlark_runtime import Execution, StarlarkError
from newform import ROOT, WALKER, edit, pinned, read
from test_starlark_runtime import module

RULES = {"rules": module("def twice(x):\n    return 2 * x\ndef bad():\n    return 1 / 0\n")}


def outcome(execution, source, **callbacks):
    try:
        return execution.evaluate(source, callbacks=callbacks)
    except StarlarkError as e:
        return e.kind
    except NotFinished as e:
        return e.reason


def refuse():
    raise StarlarkError("no", "resource")


@pytest.mark.parametrize("source, result", [
    ("1 + 1", 2), ('load("rules", "twice")\ntwice(2)', 4), ("ask()", 3), ("nested()", 4),
    ('load("rules", "bad")\nbad()', "evaluation"), ('load("other", "x")\nx', "asset"), ("refuse()", "resource"), ("1 +", "syntax"),
    ("[x for x in range(100000000)]", "too many steps"),
])
def test_a_finished_execution_is_freed(source, result):
    """Python can't collect a loop that runs through the Starlark library's objects, so there must be none."""
    def run():
        execution = Execution(RULES, CheckLimits(steps_per_run=50))
        nested = lambda: execution.evaluate('load("rules", "twice")\ntwice(2)')
        assert outcome(execution, source, ask=lambda: 3, nested=nested, refuse=refuse) == result
        return weakref.ref(execution)
    gone = run()
    gc.collect()
    assert gone() is None


def test_an_open_space_keeps_one_execution_and_no_robot():
    """Its modules stay loaded, whatever became of the robots, and go with it."""
    m, robot = read({**WALKER, "robots": {}}), pinned(WALKER)["robots"]["walker"]
    kept = m._kept[1]
    gone = weakref.ref(m.robot(robot))
    with pytest.raises(cdrf.ValidationError):
        m.robot(edit(robot, "nodes|l0|type", "Elbow"))
    with pytest.raises(NotFinished):
        m.robot(robot, check_limits=CheckLimits(seconds_per_robot=1e-9))
    gc.collect()
    assert gone() is None and m._kept[1] is kept
    other = CheckLimits(steps_per_run=100)
    m.robot(robot, check_limits=other)
    first, kept = weakref.ref(kept), m._kept[1]
    gc.collect()
    assert first() is None, "a robot with other limits on loading has the modules loaded anew, in place of the old ones"
    m.robot(robot, check_limits=CheckLimits(steps_per_run=100, seconds_per_robot=60))
    assert m._kept[1] is kept, "limits on time and a cancel do not matter to what is loaded"
    last, kept = weakref.ref(kept), None
    del m
    gc.collect()
    assert last() is None


GROWTH = """
import gc, json, sys
import cdrf
walker = json.load(open(sys.argv[1]))
robot = walker["robots"]["walker"]
most = int(sys.argv[5])
space = cdrf.read({**walker, "robots": {}}, settings=cdrf.Settings(cdrf.Speed(max_remembered=most)))
def length(i):
    robot["nodes"]["l0"]["features"]["length"] = 0.03 + i * 1e-5
def anew(i):
    assert cdrf.check(walker) == []
def in_one_space(i):
    length(i)
    space.robot(robot)
def remembered(i):  # with a parameter that the torso and its joins read, so that most types are new ones
    robot["parameters"] = {"scale": 1 + i * 1e-4}
    in_one_space(i)
    memory = space._memory
    assert len(memory.kept) <= most and len(memory.kept.names) <= most and (len(memory.kept) == most or i < most)
def stopped(i):
    length(i)
    try:
        space.robot(robot, check_limits=cdrf.CheckLimits(steps_per_run=1 + i % 3, call_depth=10 + i % 5))
    except cdrf.NotFinished:
        pass
def check(f, times):
    for i in range(times):
        f(i)
    gc.collect()
    # What it has now: the peak that Linux gives starts at that of the process that started this one.
    return next(int(line.split()[1]) for line in open("/proc/self/status") if line.startswith("VmRSS"))
f, warm, times = globals()[sys.argv[2]], int(sys.argv[3]), int(sys.argv[4])
before = check(f, warm)
print(check(f, times) - before)
"""


@pytest.mark.skipif(sys.platform != "linux", reason="reads the memory where Linux gives it, in kB")
@pytest.mark.parametrize("how, file, warm, times, types, most", [
    ("anew", "examples/walker.cdrf", 10, 20, 5000, 40_000),
    ("in_one_space", "tests/fixtures/walker_graph.cdrf", 100, 1024, 5000, 10_000),
    ("remembered", "examples/walker.cdrf", 100, 400, 100, 2_000),  # its 400 robots would leave some 10 MB
    ("stopped", "tests/fixtures/walker_graph.cdrf", 100, 300, 5000, 10_000),
])
def test_checking_more_robots_takes_no_more_memory(how, file, warm, times, types, most):
    """In a process of its own, so that no other test counts. 20 checks took 280 MB more before executions were freed."""
    env = {**os.environ, "PYTHONPATH": str(ROOT / "src")}
    done = subprocess.run([sys.executable, "-c", GROWTH, str(ROOT / file), how, str(warm), str(times), str(types)], env=env, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    print(done.stdout)
    assert int(done.stdout) < most
