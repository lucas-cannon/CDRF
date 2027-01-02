"""The settings a space is read with (SPEC §3.1). They are no part of the format, and none is in the space hash."""
from __future__ import annotations

import math
import time
from dataclasses import dataclass, field
from typing import Callable, Optional

from .problems import NotFinished, Stop

# A part of the work: what sort it is, the schema it is for, its name, and the section of the elements it is about; "" for what
# it has not. The sorts "file", "space", "robot", "value", "change", "rule", "check" and "constraint" are steps, which a
# `NotFinished` names. Inside them are "python" (a schema's), "run" (starting one of Starlark), "starlark" (the run itself),
# "load" (of a module) and "answer" (the core's, to either).
Part = tuple[str, str, str, str]

CANCELLED, OUT_OF_TIME, TOO_MUCH_WORK, TOO_DEEP = "cancelled", "out of time", "too many steps", "calls nested too deeply"


@dataclass(frozen=True)
class CheckLimits:
    """How much a robot, or the loading of a space, may take. Going over one raises `NotFinished`.

    They guard against accidents. They are not a hard ceiling on memory, nor a sandbox for hostile code.

    - `seconds_per_robot`: for everything done to read one robot, starting again for each. The clock is read between
      steps, so one long step can run past it before that is noticed.
    - `steps_per_run`: for one run of Starlark; a step is about 1,000 instructions. It starts again for each run,
      and loading a module counts as one.
    - `seconds_to_load`: for loading the space, with its files and schemas, before any robot is read.
    - `cancelled`: a function asked between steps; when it answers true, the work stops.
    - `call_depth`: how deep Starlark functions may call each other.
    - `module_bytes`: the size of one piece of Starlark source.
    - `modules`: how many Starlark files a space's schemas may bring.
    """
    seconds_per_robot: float = 5.0
    steps_per_run: int = 10_000
    seconds_to_load: float = 30.0
    cancelled: Optional[Callable[[], bool]] = None
    call_depth: int = 64
    module_bytes: int = 1_000_000
    modules: int = 128

    def __post_init__(self):
        for name in ("seconds_per_robot", "seconds_to_load"):
            v = getattr(self, name)
            if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v <= 0:
                raise ValueError(f"{name} must be a finite, positive number")
        for name in ("steps_per_run", "call_depth", "module_bytes", "modules"):
            if type(getattr(self, name)) is not int or getattr(self, name) <= 0:
                raise ValueError(f"{name} must be a positive integer")
        if self.cancelled is not None and not callable(self.cancelled):
            raise ValueError("cancelled must be a function, or None")


@dataclass(frozen=True)
class Speed:
    """What may be reused to save time. Nothing here can change an answer: the same robots pass, with the same problems in
    the same order and the same values. Only where values depend on each other in a chain so long that Python's own limit on
    nested calls is reached (some 160 of them) may one setting give up a link before another.

    - `load_modules`: `"once"` loads each Starlark file once and keeps it while the space is open. `"every_run"` loads it
      again for each run, which is slow: it is what the tests compare the rest with.
    """
    load_modules: str = "once"

    def __post_init__(self):
        if self.load_modules not in ("once", "every_run"):
            raise ValueError(f"load_modules must be 'once' or 'every_run', not {self.load_modules!r}")


@dataclass(frozen=True)
class Diagnostics:
    """What helps to find a fault or a slow schema.

    - `on_step`: a function told of each part of the work: a `Part` when it begins, `None` when the latest one still open
      ends. It is for a profiler, such as `benchmarks/profiler.py`, and slows the work.
    """
    on_step: Optional[Callable[[Optional[Part]], None]] = None

    def __post_init__(self):
        if self.on_step is not None and not callable(self.on_step):
            raise ValueError("on_step must be a function, or None")


@dataclass(frozen=True)
class Settings:
    """Everything that can be set about reading a space; fixed while it is open. Each setting has a default."""
    speed: Speed = field(default_factory=Speed)
    check_limits: CheckLimits = field(default_factory=CheckLimits)
    diagnostics: Diagnostics = field(default_factory=Diagnostics)


class Watch:
    """Keeps one piece of work, such as reading one robot, within its limits, and knows which step it is in.

    The clock starts when the first step is entered. Once the work has been stopped, every later `check` stops it again,
    whatever a schema's Python did with the error.
    """

    def __init__(self, limits: CheckLimits, seconds: Optional[float] = None, where: str = "", robot: Optional[str] = None,
                 on_step: Optional[Callable[[Optional[Part]], None]] = None):
        self.limits, self.where, self.robot, self.on_step = limits, where, robot, on_step
        self.seconds = limits.seconds_per_robot if seconds is None else seconds
        self.steps: list[Part] = []
        self._until = 0.0
        self._stopped: Optional[Stop] = None  # not the error: its traceback would keep the Starlark objects alive

    def enter(self, step: Part) -> None:
        self.tell(step)
        if not self.steps:
            self._until, self._stopped = time.monotonic() + self.seconds, None
        self.steps.append(step)

    def leave(self) -> None:
        self.steps.pop()
        self.tell()

    def tell(self, part: Optional[Part] = None) -> None:
        """Report that a part begins, or that the latest one ends, to whoever listens. Called directly for a part that is no step."""
        if self.on_step is not None:
            self.on_step(part)

    def check(self) -> None:
        """Raise `NotFinished` when the work was stopped, is cancelled or is out of time."""
        self.still()
        if self.limits.cancelled is not None and self.limits.cancelled():
            self.stop(CANCELLED)
        if time.monotonic() > self._until:
            self.stop(OUT_OF_TIME)

    def still(self) -> None:
        """Raise `NotFinished` again when the work was stopped before."""
        if self._stopped is not None:
            raise NotFinished([self._stopped])

    def stop(self, reason: str) -> None:
        _, schema, name, _ = self.steps[-1] if self.steps else ("", "", "", "")
        self._stopped = Stop(self.where, reason, f"{schema}.{name}" if schema else name, self.robot)
        self.still()

    def resume(self) -> None:
        """Go on after a limit that is for one run of Starlark only."""
        self._stopped = None
