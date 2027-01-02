"""What can go wrong while a file is read, and where in the file it is."""
from __future__ import annotations

import json
import math
from typing import Optional


class Problem(str):
    """One failure: a message, with `pointer` the JSON Pointer (RFC 6901) of the offending value."""

    def __new__(cls, pointer: str, message: str):
        self = super().__new__(cls, f"{pointer or '/'}: {message}")
        self.pointer, self.message = pointer, message
        return self


class ValidationError(ValueError):
    """A file that breaks the rules of the spec. `problems` lists every failure found."""

    def __init__(self, problems):
        self.problems = list(dict.fromkeys(problems))
        super().__init__("\n".join(self.problems))


class Stop(str):
    """Why one robot, or the loading of a space, was not finished, as text.

    - `pointer`: the JSON Pointer of the robot, or `/space`; `robot`: the robot's name, or `None`.
    - `reason`: such as `"out of time"`; `step`: where, such as `"rigid_body.inertial"`, or `""`.
    """

    def __new__(cls, pointer: str, reason: str, step: str = "", robot: Optional[str] = None):
        self = super().__new__(cls, (f"{pointer}: " if pointer else "") + f"not finished: {reason}" + (f" in {step}" if step else ""))
        self.pointer, self.reason, self.step, self.robot = pointer, reason, step, robot
        return self


class NotFinished(Exception):
    """A robot, or the loading of a space, hit a limit or was cancelled (SPEC §3.1). It says nothing about whether the file
    is valid, so it is no `ValueError` and no `ValidationError`: what to do with it is the caller's to decide.

    - `stops`: a `Stop` for each robot that was not finished, or the one of the space.
    - `reason`, `step`: those of the first.
    - `robots`: the names of the robots; empty when it was the space.
    - `problems`: every problem found so far. There may be more.
    """

    def __init__(self, stops, problems=()):
        super().__init__(stops, problems)
        self.stops, self.problems = list(stops), list(dict.fromkeys(problems))
        self.reason, self.step = self.stops[0].reason, self.stops[0].step

    def __str__(self):
        return "\n".join([*self.stops, *self.problems])

    @property
    def robots(self) -> list[str]:
        return [s.robot for s in self.stops if s.robot is not None]


class RememberedDiffers(Exception):
    """With `Diagnostics.verify_remembered`: something remembered of a type came out otherwise when it was worked out again. That
    is a fault in a schema, whose Python must give the same result for the same input (SPEC §14.4), not in the robot."""


class Bad(ValueError):
    """One value is wrong. Collected into a `ValidationError` while a file is read."""

    def __init__(self, pointer: str, message: str):
        self.problem = Problem(pointer, message)
        super().__init__(self.problem)


class Missing(ValueError):
    """A value was asked for that the file doesn't state, and no fallback was given."""


class NeedsRobot(ValueError):
    """A value of a type depends on the robot, and there is no robot yet."""


class Unavailable(ValueError):
    """A value needs a schema outside the set the file is read against (SPEC §14.6)."""

    def __init__(self, what: str, schema: str, why: str = "which is not in the set this file is read against"):
        super().__init__(f"{what} needs schema '{schema}', {why}")
        self.what, self.schema = what, schema


class NoFolder(Unavailable):
    """A value needs the contents of a file, and the JSON was given without the folder it is in."""

    def __init__(self, what: str, path: str):
        ValueError.__init__(self, f"{what} needs the file {path}, and the JSON was given without a folder")
        self.what, self.schema = what, ""


def pointer(*parts) -> str:
    """A JSON Pointer from path parts, escaping `~` and `/`."""
    return "".join("/" + str(p).replace("~", "~0").replace("/", "~1") for p in parts)


DEPTH = 100          # how deep a file's data may nest
WHOLE = 2**53 - 1    # the largest whole number every JSON reader, and the space hash, keeps exact


def _once(pairs):
    out = dict(pairs)
    if len(out) != len(pairs):
        seen = set()
        twice = next(k for k, _ in pairs if k in seen or seen.add(k))
        raise ValueError(f"the name {twice!r} is given twice in one object")
    return out


def loads(data: bytes | str):
    """Parsed JSON; raises `ValueError` also for a name given twice in one object."""
    try:
        return json.loads(data.decode("utf-8") if isinstance(data, bytes) else data, object_pairs_hook=_once)
    except RecursionError:
        raise ValueError("nested too deeply") from None
    except UnicodeDecodeError as e:
        raise ValueError(f"not UTF-8: {e}") from None


def unusable(v, at: str = "", depth: int = 0) -> list[Problem]:
    """What JSON data holds that no part of a file may: a number that is not finite or not exact, text that is not
    Unicode or holds a NUL, or data nested too deeply."""
    if isinstance(v, str):
        if "\0" in v or not v.isascii() and any("\ud800" <= c <= "\udfff" for c in v):
            return [Problem(at, "text holds a NUL or half of a character")]
    elif isinstance(v, bool) or v is None:
        pass
    elif isinstance(v, int):
        if abs(v) > WHOLE:
            return [Problem(at, "a whole number is at most 2^53 - 1")]
    elif isinstance(v, float):
        if not math.isfinite(v):
            return [Problem(at, "a number must be finite")]
    elif depth > DEPTH:
        return [Problem(at, "nested too deeply")]
    elif isinstance(v, dict):
        out = []
        for k, x in v.items():
            if not isinstance(k, str):
                out.append(Problem(at, f"a name is text, not {k!r}"))
            else:
                out += unusable(k, at) + unusable(x, at + pointer(k), depth + 1)
        return out
    elif isinstance(v, (list, tuple)):
        return [p for i, x in enumerate(v) for p in unusable(x, f"{at}/{i}", depth + 1)]
    else:
        return [Problem(at, f"not JSON data: {type(v).__name__}")]
    return []


def table(v) -> dict:
    """`v` when it is an object, else an empty one: its wrong shape is reported where it is checked."""
    return v if isinstance(v, dict) else {}
