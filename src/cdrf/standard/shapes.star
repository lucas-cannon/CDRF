"""The shapes schema's check."""

def one_solid(shape):
    """A shape is exactly one kind, its sizes are more than 0, and a mesh's scale is not 0."""
    kinds = [k for k, v in shape.items() if k != "pose" and v != None]
    if len(kinds) != 1:
        return ["a shape is one of box, sphere, cylinder, capsule, ellipsoid and mesh, and this has %s" % (" and ".join(kinds) or "none")]
    problems = []
    for name, v in shape[kinds[0]].items():
        if name == "scale":
            if 0 in v:
                problems.append("a mesh's scale is not 0")
        elif name != "file" and min(v if type(v) == "list" else [v]) <= 0:
            problems.append("%s.%s must be more than 0" % (kinds[0], name))
    return problems
