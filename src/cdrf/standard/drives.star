"""The drives schema's checks, and the function constraints and expressions call as drives.all."""

load("joints", joints="all")

def gains_have_a_target(v):
    """Gains come with position or velocity control, and an action range has its lowest value first."""
    said = []
    if v["gains"] != None and v["control"] not in ("position", "velocity"):
        said.append("gains need control 'position' or 'velocity'")
    if v["action_range"] != None and v["action_range"][0] > v["action_range"][1]:
        said.append("action_range is [lowest, highest]")
    return said

def one_drive_a_joint(x):
    """No joint has two drives."""
    by, said = {}, []
    for name, drive in x.field("drives.drives", default={}).items():
        joint = drive["joint"]
        if joint in by:
            said.append("drives '%s' and '%s' both drive joint '%s'" % (by[joint], name, joint))
        by[joint] = name
    return said

# --- functions ---

def all(x, control=None):
    """Every drive of the robot, optionally with one sort of control, in the order of joints.all."""
    if control not in (None, "torque", "position", "velocity"):
        fail("there is no control '%s'" % control)
    robot, found = x.robot(), []
    for j in joints(x):
        e = robot.element("nodes", j["node"]) if j["edge"] == None else robot.element("edges", j["edge"])
        for name, drive in e.type().field("drives.drives", default={}).items():
            if drive["joint"] == j["joint"] and (control == None or drive["control"] == control):
                found.append({"edge": j["edge"], "node": j["node"], "drive": name, "joint": j["joint"], "control": drive["control"]})
    return found
