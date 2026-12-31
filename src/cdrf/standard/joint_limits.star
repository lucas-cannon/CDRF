"""The joint_limits schema's checks."""

def low_to_high(v):
    return [] if v[0] <= v[1] else ["%s is more than %s: a range is [lowest, highest]" % (v[0], v[1])]

def stops_and_range_meet(x):
    return ["joint '%s' has no value it may take: its range and its stops do not meet" % joint
            for joint, v in x.field("joint_limits.limits", default={}).items() if v[0] > v[1]]
