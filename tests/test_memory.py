"""A program may check thousands of robots in one process, so a check must give its memory back."""
import gc
import os
import subprocess
import sys
import weakref

import pytest

from cdrf import CheckLimits, NotFinished
from cdrf.starlark_runtime import Execution, StarlarkError
from newform import ROOT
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


GROWTH = """
import json, resource, sys
import cdrf
walker = json.load(open(sys.argv[1]))
def check(times):
    for _ in range(times):
        assert cdrf.check(walker) == []
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
before = check(10)
print(check(20) - before)
"""


@pytest.mark.skipif(sys.platform != "linux", reason="reads the peak memory in Linux's unit, kB")
def test_checking_a_robot_again_takes_no_more_memory():
    """In a process of its own, so that no other test counts. 20 checks took 280 MB more before executions were freed."""
    env = {**os.environ, "PYTHONPATH": str(ROOT / "src")}
    done = subprocess.run([sys.executable, "-c", GROWTH, str(ROOT / "examples" / "walker.cdrf")], env=env, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    assert int(done.stdout) < 40_000
