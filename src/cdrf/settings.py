"""The settings a space is read with (SPEC §3.1). They are no part of the format, and none is in the space hash."""
from __future__ import annotations

import math
import time
from dataclasses import dataclass, field
from typing import Callable, Optional, Union

from .problems import NotFinished, Stop

CANCELLED, OUT_OF_TIME, TOO_MUCH_WORK, TOO_DEEP = "cancelled", "out of time", "too many steps", "calls nested too deeply"


@dataclass(frozen=True)
class CheckLimits:
    """How much a robot, or the loading of a space, may take. Going over one raises `NotFinished`.

    They guard against accidents. They are not a hard ceiling on memory, nor a sandbox for hostile code.

    - `seconds_per_robot`: for everything done to read one robot, starting again for each. The clock is read between
      steps, so one long step can run past it before that is noticed.
    - `steps_per_run`: for one run of Starlark; a step is about 1,000 instructions. It starts again for each run.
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
    """What may be reused to save time. Nothing here can change an answer. There is no such setting yet."""


@dataclass(frozen=True)
class Diagnostics:
    """What helps to find a fault or a slow schema. There is no such setting yet."""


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

    def __init__(self, limits: CheckLimits, seconds: Optional[float] = None, where: str = "", robot: Optional[str] = None):
        self.limits, self.where, self.robot = limits, where, robot
        self.seconds = limits.seconds_per_robot if seconds is None else seconds
        self.steps: list[Union[str, tuple[str, str]]] = []  # a field as (schema, field), so that no text is made for each
        self._until = 0.0
        self._stopped: Optional[Stop] = None  # not the error: its traceback would keep the Starlark objects alive

    def enter(self, step: Union[str, tuple[str, str]]) -> None:
        if not self.steps:
            self._until, self._stopped = time.monotonic() + self.seconds, None
        self.steps.append(step)

    def leave(self) -> None:
        self.steps.pop()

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
        step = self.steps[-1] if self.steps else ""
        self._stopped = Stop(self.where, reason, step if isinstance(step, str) else ".".join(step), self.robot)
        self.still()

    def resume(self) -> None:
        """Go on after a limit that is for one run of Starlark only."""
        self._stopped = None
