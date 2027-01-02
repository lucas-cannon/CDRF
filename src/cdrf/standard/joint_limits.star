"""The joint_limits schema's checks."""

def low_to_high(v):
    """A range's lowest value is not above its highest."""
    return [] if v[0] <= v[1] else ["%s is more than %s: a range is [lowest, highest]" % (v[0], v[1])]

def stops_and_range_meet(x):
    """A joint's stops and its range have a value in common."""
    return ["joint '%s' has no value it may take: its range and its stops do not meet" % joint
            for joint, v in x.field("joint_limits.limits", default={}).items() if v[0] > v[1]]

def starts_within_its_limits(x):
    """A joint's initial value is within its limits."""
    limits, said = x.field("joint_limits.limits", default={}), []
    for joint, v in x.field("joints.initial", default={}).items():
        lo, hi = limits.get(joint, [v, v])
        if v < lo - 1e-9 or v > hi + 1e-9:
            said.append("joint '%s' starts at %s, outside its limits %s to %s" % (joint, v, lo, hi))
    return said
