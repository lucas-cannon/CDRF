"""The joints schema's rules, and the function constraints and expressions call as joints.all."""

def order_has_every_joint(x):
    """The order lists every joint once; with fewer than two joints it may be left out."""
    joints, order = x.field("joints.joints", default={}), x.field("joints.order", default=[])
    if len(joints) < 2 and not order or sorted(order) == sorted(joints):
        return []
    return ["joints.order must list every joint once (%s), and it has %s" % (", ".join(joints), ", ".join(order) or "none")]

def an_offset_has_frames_to_turn(x):
    """An edge type with a zero offset has frames data, if only an empty one, for the offset to turn."""
    if not x.field("joints.zero_offset", default={}) or x.field("frames.ends", default=None) != None:
        return []
    return ["joints.zero_offset turns frames.ends, so the type needs frames data: \"frames\": {} is enough"]

# --- functions ---

def all(x, type=None):
    """Every joint of the robot, optionally of one type: those between parts, then those between the world and an anchored node."""
    if type not in (None, "revolute", "prismatic"):
        fail("there is no type of joint '%s'" % type)
    robot, found = x.robot(), []
    held = [n for n in robot.elements("nodes") if n.field("frames.anchor", default=None) != None]
    for e in robot.elements("edges") + held:
        joints = e.type().field("joints.joints", default={})
        for name in e.type().field("joints.order", default=[]) or joints:
            if type == None or joints[name]["type"] == type:
                found.append({"edge": e.id if e.section == "edges" else None, "node": e.id if e.section == "nodes" else None,
                              "joint": name, "type": joints[name]["type"]})
    return found
