"""The limits a joint has in the end (SPEC §27)."""
from __future__ import annotations

ROUNDING = 1e-9  # rad or m: stops and a range that meet in one value still do after a zero offset is taken off


def limits(x) -> dict[str, list[float]]:
    """The derived field `joint_limits.limits`: for each joint with stops or a range, the values both allow, as it reads."""
    offsets = x.field("joints.zero_offset", default={})
    out = {j: [lo - offsets.get(j, 0.0), hi - offsets.get(j, 0.0)] for j, (lo, hi) in x.field("joint_limits.stops", default={}).items()}
    for j, (lo, hi) in x.field("joint_limits.range", default={}).items():
        out[j] = [max(lo, out[j][0]), min(hi, out[j][1])] if j in out else [lo, hi]
    return {j: [hi, hi] if 0 < lo - hi <= ROUNDING else [lo, hi] for j, (lo, hi) in out.items()}
