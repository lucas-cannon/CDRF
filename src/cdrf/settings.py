"""The settings a space is read with (SPEC §3.1). They are no part of the format, and none is in the space hash."""
from __future__ import annotations

import math
import time
from dataclasses import dataclass, field
from typing import Callable, Iterable, Optional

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


LEVELS = ("nothing", "checks", "results", "everything")  # of `Speed.remember`, each with all of the one before


@dataclass(frozen=True)
class Speed:
    """What may be reused to save time. Nothing here can change an answer: the same robots pass, with the same problems in
    the same order and the same values. Only where values depend on each other in a chain so long that Python's own limit on
    nested calls is reached (some 160 of them) may one setting refuse a robot that another reads.

    - `load_modules`: `"once"` loads each Starlark file once and keeps it while the space is open. `"every_run"` loads it
      again for each run, which is slow: it is what the tests compare the rest with.
    - `remember`: what is kept of a configured type, which is a type with one robot's settings filled in, for later robots that
      have the same one. `"nothing"`; `"checks"`: that its checks, rules and constraints passed; `"results"`: also what schemas'
      Python worked out, such as a mass; `"everything"`: all its values. Only what is safe to reuse is ever kept (`remember.py`).
    - `remember_joins`: whether to remember of a join too, such as an edge with the nodes at its ends, that its rules passed and
      what was read across it, as far as `remember` says. An answer that depends on the settings of a type is kept only when
      that type is. `False` works all of it out again in every robot.
    - `max_remembered`: how many configured types are kept, and how many answers about joins. When there are more, the one used
      longest ago goes.
    - `remember_after`: in how many valid robots one must have been seen before it is kept.
    - `remember_continuous`: when false, a type is not kept if the robot sets a continuous value on it, or a continuous
      parameter it reads. Continuous is a real number with no fixed list of values.
    - `never_remember`: names of types that are not kept.
    - `should_remember`: a function given the kind (such as `"node"`), the type's name, what the robot sets on it and in how many
      valid robots it was seen; it is kept when that answers true. It is asked last, and only about what the others let through.
    """
    load_modules: str = "once"
    remember: str = "everything"
    max_remembered: int = 5000
    remember_after: int = 1
    remember_continuous: bool = True
    never_remember: Iterable[str] = ()
    should_remember: Optional[Callable[[str, str, dict, int], bool]] = None
    remember_joins: bool = True

    def __post_init__(self):
        if self.load_modules not in ("once", "every_run"):
            raise ValueError(f"load_modules must be 'once' or 'every_run', not {self.load_modules!r}")
        if self.remember not in LEVELS:
            raise ValueError(f"remember must be one of {', '.join(map(repr, LEVELS))}, not {self.remember!r}")
        for name in ("max_remembered", "remember_after"):
            if type(getattr(self, name)) is not int or getattr(self, name) <= 0:
                raise ValueError(f"{name} must be a positive integer")
        for name in ("remember_continuous", "remember_joins"):
            if not isinstance(getattr(self, name), bool):
                raise ValueError(f"{name} must be True or False")
        names = None if isinstance(self.never_remember, str) or not isinstance(self.never_remember, Iterable) else tuple(self.never_remember)
        if names is None or not all(isinstance(n, str) for n in names):
            raise ValueError("never_remember must be a list of names of types")
        object.__setattr__(self, "never_remember", names)
        if self.should_remember is not None and not callable(self.should_remember):
            raise ValueError("should_remember must be a function, or None")


@dataclass(frozen=True)
class Diagnostics:
    """What helps to find a fault or a slow schema.

    - `on_step`: a function told of each part of the work: a `Part` when it begins, `None` when the latest one still open
      ends. It is for a profiler, such as `benchmarks/profiler.py`, and slows the work.
    - `verify_remembered`: work everything out again even if it is remembered, and raise `RememberedDiffers` when the two are
      not the same. It is for the tests of a schema, whose Python must give the same result for the same input (§14.4).
    """
    on_step: Optional[Callable[[Optional[Part]], None]] = None
    verify_remembered: bool = False

    def __post_init__(self):
        if self.on_step is not None and not callable(self.on_step):
            raise ValueError("on_step must be a function, or None")
        if not isinstance(self.verify_remembered, bool):
            raise ValueError("verify_remembered must be True or False")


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
