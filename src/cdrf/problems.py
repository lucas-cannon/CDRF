"""What can go wrong while a file is read, and where in the file it is."""
from __future__ import annotations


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


def pointer(*parts) -> str:
    """A JSON Pointer from path parts, escaping `~` and `/`."""
    return "".join("/" + str(p).replace("~", "~0").replace("/", "~1") for p in parts)
