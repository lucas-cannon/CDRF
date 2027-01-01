"""How long format 4.0 took for the same walkers, alone and in one batch. Format 4.0 last ran at commit e4b2991:

    mkdir /tmp/format4 && git archive e4b2991 | tar -x -C /tmp/format4
    PYTHONPATH=/tmp/format4/src python benchmarks/time_format4.py /tmp/format4
"""
import copy
import json
import random
import statistics
import sys
import time
from pathlib import Path

import cdrf

data = json.loads((Path(sys.argv[1]) / "examples" / "walker.cdrf").read_text())


def walkers(n: int) -> dict:
    rng, out = random.Random(0), {}
    for i in range(n):
        g = copy.deepcopy(data["graphs"]["walker"])
        g["parameters"]["scale"] = rng.uniform(0.5, 2)
        g["shared"]["Knee"]["radius"] = rng.uniform(0.004, 0.01)
        for k in ("l0", "l1", "r0"):
            g["nodes"][k]["features"] = {"length": rng.uniform(0.02, 0.08)}
        g["edges"]["e3"]["initial"] = [rng.uniform(-1, 1)]
        out[f"w{i}"] = g
    return {"cdrf": "4.0", "space": data["space"], "graphs": out}


def spin() -> float:
    """How fast the processor is now, as `time_rules.py` tells it. Times of two runs compare only when it is the same in both."""
    t = time.perf_counter()
    sum(range(30000))
    return time.perf_counter() - t


if __name__ == "__main__":
    end = time.monotonic() + 20  # past the first seconds, when a laptop's clock is twice as fast
    while time.monotonic() < end:
        sum(range(10000))

    print("| robots at once | read, ms a robot | resolve and check, ms a robot | `spin`, us |\n| --- | --- | --- | --- |")
    for n, times in ((1, 40), (64, 5), (1024, 3)):
        raw, reading, resolving, clock = walkers(n), [], [], []
        for _ in range(times):
            t = time.perf_counter()
            doc = cdrf.read(raw)
            t1 = time.perf_counter()
            cdrf.resolve_many(doc)
            t2 = time.perf_counter()
            reading.append((t1 - t) * 1e3 / n), resolving.append((t2 - t1) * 1e3 / n)
            clock.append(spin())
        print(f"| {n} | {statistics.median(reading):.2f} | {statistics.median(resolving):.2f} | {statistics.median(clock) * 1e6:.0f} |", flush=True)
