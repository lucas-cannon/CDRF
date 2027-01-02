"""The collision schema's rules: a group that is named is there."""

def groups_are_known(x):
    """A group collides only with groups there are, and none is called 'default' or 'world', which are always there."""
    groups = x.field("collision.groups", default={})
    problems = ["a group cannot be called '%s': that one is always there" % g for g in groups if g in ("default", "world")]
    for name, group in groups.items():
        problems += ["group '%s' collides with '%s', which is not a group" % (name, other)
                     for other in group["collides_with"] if other not in groups and other not in ("default", "world")]
    return problems

def group_is_known(x):
    """Every shape that collides is in one of the space's groups or in 'default'."""
    groups = x.space().field("collision.groups", default={})
    return ["shape '%s' is in group '%s', which is not one of the space's" % (name, shape["group"])
            for name, shape in x.field("collision.shapes").items() if shape["group"] != "default" and shape["group"] not in groups]
