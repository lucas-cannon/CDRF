"""How long 1,024 walkers take with each thing that is reused, next to what format 4.0 took for walkers of the same kind.

    mkdir /tmp/format4 && git archive e4b2991 | tar -x -C /tmp/format4
    PYTHONPATH=src taskset -c 2 python benchmarks/time_batches.py /tmp/format4

Each case has a process and an open space of its own, as a search would, and they take turns, 64 walkers at a time. So a laptop
that changes its clock changes it for all of them, and their times compare with each other. They do not compare with those of another run.
Format 4.0 has the schemas up to joints, and remembers nothing, so it has a row in the first table only.
"""
import gc
import os
import random
import statistics
import subprocess
import sys
import time
from pathlib import Path

HERE, TURN, WALKERS = Path(__file__).resolve().parent, 64, 1024
FORMAT4 = "format 4.0, read and resolved in batches of 64"


def turns(case: str, level: str, drawn: str):
    """Wait to be asked, take a turn, and say how many milliseconds a walker took."""
    if case == FORMAT4:
        import cdrf
        from time_format4 import walkers
        every = walkers(WALKERS)
        names = list(every["graphs"])

        def turn(i):
            raw = {**every, "graphs": {n: every["graphs"][n] for n in names[i:i + TURN]}}
            t = time.perf_counter()
            cdrf.resolve_many(cdrf.read(raw))
            return (time.perf_counter() - t) * 1e3
    else:
        import time_rules as T
        m, rng = T.model(level, settings=T.Settings(speed=T.SERIES[case])), random.Random(3)
        robots = [T.DRAWN[drawn](m, rng) for _ in range(WALKERS + 10)]
        T.each(m, robots[WALKERS:])

        def turn(i):
            return sum(T.one(m, r) for r in robots[i:i + TURN])
    gc.collect()
    print("ready", flush=True)
    for line in sys.stdin:
        print(turn(int(line)) / TURN, flush=True)


def main(format4: str):
    import time_rules as T
    T.warm_up()
    for level in ("+ joints", "+ symmetries"):
        for drawn in T.DRAWN:
            cases = [*T.SERIES, *([FORMAT4] if (level, drawn) == ("+ joints", "all different") else [])]
            at = {c: str(Path(format4) / "src") if c == FORMAT4 else os.environ.get("PYTHONPATH", "") for c in cases}
            run = {c: subprocess.Popen([sys.executable, __file__, format4, c, level, drawn], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                       text=True, env={**os.environ, "PYTHONPATH": at[c]}) for c in cases}
            for p in run.values():
                assert p.stdout.readline() == "ready\n"
            took, spins = {c: [] for c in cases}, []
            for i in range(0, WALKERS, TURN):
                for c, p in run.items():
                    print(i, file=p.stdin, flush=True)
                    took[c].append(float(p.stdout.readline()))
                    spins.append(T.spin() * 1e6)
            for p in run.values():
                p.stdin.close()
                p.wait()
            T.head(f"{WALKERS} walkers, {drawn}, schemas {level}", "", "ms a walker", "least and most of the 16 turns")
            for c, t in took.items():
                T.row(c, f"{statistics.mean(t):.1f}", f"{min(t):.1f} to {max(t):.1f}")
            tenths = statistics.quantiles(spins, n=10)
            print(f"\nClock: `spin` took {statistics.median(spins):.0f} us ({tenths[0]:.0f} to {tenths[-1]:.0f} for most).", flush=True)


if __name__ == "__main__":
    turns(*sys.argv[2:]) if len(sys.argv) > 2 else main(sys.argv[1])
