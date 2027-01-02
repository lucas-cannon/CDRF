"""The mass schema's check."""

def possible(i):
    """A real body can have this inertia: no principal moment is more than the other two together."""
    # which is to say that its second moment, half the trace less the inertia, has no negative direction
    half = (i["ixx"] + i["iyy"] + i["izz"]) / 2
    if half == 0:
        return [] if i["ixy"] == 0 and i["ixz"] == 0 and i["iyz"] == 0 else ["no real body has this inertia"]
    # as fractions of half the trace, so that one tolerance fits every size of part; it is added to each principal moment
    a, b, c = [1 + 1e-5 - i[k] / half for k in ("ixx", "iyy", "izz")]
    d, e, f = [-i[k] / half for k in ("ixy", "ixz", "iyz")]
    least = min(a, b, c, a * b - d * d, a * c - e * e, b * c - f * f,
                a * (b * c - f * f) - d * (d * c - f * e) + e * (d * f - b * e))
    return [] if least >= -1e-12 else ["no real body has this inertia: one moment is more than the other two together"]
