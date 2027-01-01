"""The drives and sensors schemas."""
import json

import pytest

import cdrf
from newform import EXAMPLE, ROOT, edit, problems, read

WANT = json.loads((ROOT / "tests" / "fixtures" / "reference" / "joints.json").read_text())["walker"]
E, KNEES = "robots|walker|edges", "space|edge_types|knee_knee"
DRIVE, TIP = f"{KNEES}|drives|drives|motor", "space|node_types|Knee|sensors|sensors|tip"


def walker(data=EXAMPLE):
    return read(data).robots["walker"]


def test_walkers_drives_are_those_of_format_4():
    """Format 4.0 kept a drive on a part and let joints name it; here each joint has its own, pointing at it. Numbers are equal to the last bit."""
    robot = walker()
    for id, old in WANT["edges"].items():
        e, (joint,) = robot.element("edges", id), old["joints"]
        (name, drive), = e.field("drives.drives").items()
        node, main = joint["driver"]
        got = {k: drive[k] for k in ("control", "gear", "action_range", "time_constant", "gains")}
        got |= {k: e.field(f"joint_limits.{k}")[drive["joint"]] for k in ("effort", "velocity")}
        assert got == WANT["drives"][node][main], id
        assert e.field("graph.ends")[drive["end"]]["node"] == node, "mounted in the part that held it"
    assert walker().element("nodes", "torso").field("drives.drives", default={}) == {}, "the joints to the world are passive"


def test_walkers_sensors_are_those_of_format_4():
    found = {n.id: n.field("sensors.sensors", default={}) for n in walker().elements("nodes")}
    assert {n for n, s in found.items() if s} == set(WANT["sensors"])
    for n, sensors in WANT["sensors"].items():
        for name, old in sensors.items():
            new = found[n][name]
            assert (new["kind"], new["noise"], new["pose"]["xyz"]) == (old["kind"], old["noise"], old["xyz"])
            assert cdrf.pose_tf(new["pose"]).R == old["R"]


@pytest.mark.parametrize("path, value, message", [
    (f"{DRIVE}|joint", "elbow", "there is no joint 'elbow' (there is hinge)"),
    (f"{DRIVE}|joint", ..., "joint: required, but missing"),
    (f"{DRIVE}|end", "knee", "there is no end 'knee'"),
    (f"{DRIVE}|control", "muscle", "is not one of torque, position, velocity"),
    (f"{DRIVE}|gains", {"kp": 1}, "gains need control 'position' or 'velocity'"),
    (f"{DRIVE}|action_range", [1, -1], "action_range is [lowest, highest]"),
    (f"{DRIVE}|time_constant", -1, "is outside 0"),
    (f"{DRIVE}|effort", 3, "Drive has no entry 'effort'"),
    (f"{KNEES}|drives|drives|second", {"joint": "hinge"}, "drives 'motor' and 'second' both drive joint 'hinge'"),
    ("space|node_types|Torso|drives", {"drives": {"push": {"joint": "x", "end": "torso"}}}, "there is no end 'torso'"),
    ("space|node_types|Torso|drives", {"drives": {"a": {"joint": "x"}, "b": {"joint": "x"}}}, "drives 'a' and 'b' both drive joint 'x'"),
    ("space|constraints", [{"expr": "drives.all(control='postion') == []"}], "there is no control 'postion'"),
    (f"{TIP}|kind", "camera", "a sensor has 'camera' settings when it is a camera"),
    (f"{TIP}|camera", {"fov": 1, "resolution": [64, 48]}, "a sensor has 'camera' settings when it is a camera"),
    (f"{TIP}|max_range", 1, "only a rangefinder has a max_range"),
    (f"{TIP}|noise", -1, "is outside 0"),
])
def test_what_is_refused(path, value, message):
    assert message in problems(edit(EXAMPLE, path, value))


def test_a_joint_may_be_driven_without_saying_how():
    e = walker(edit(EXAMPLE, DRIVE, {"joint": "hinge"})).element("edges", "e1")
    assert e.field("drives.drives") == {"motor": {"joint": "hinge", "end": None, "control": None, "gear": 1, "action_range": None,
                                                  "time_constant": 0, "gains": None}}


def test_position_control_and_a_camera():
    data = edit(EXAMPLE, DRIVE, {"joint": "hinge", "control": "position", "gains": {"kp": 5, "kd": 0.1}})
    data = edit(data, "space|node_types|Torso|sensors", {"sensors": {"eye": {"kind": "camera", "camera": {"fov": 1.2, "resolution": [64, 48]}}}})
    robot = walker(data)
    assert robot.element("edges", "e1").field("drives.drives")["motor"]["gains"] == {"kp": 5, "ki": None, "kd": 0.1}
    assert robot.element("nodes", "torso").field("sensors.sensors")["eye"]["camera"]["resolution"] == [64, 48]


@pytest.mark.parametrize("expr", [
    "len(drives.all()) == 5 and len(drives.all(control='torque')) == 5 and drives.all(control='position') == []",
    "len(joints.all()) - len(drives.all()) == 3",
    "drives.all()[1] == {'edge': 'e1', 'node': None, 'drive': 'motor', 'joint': 'hinge', 'control': 'torque'}",
])
def test_counting_drives(expr):
    assert problems(edit(EXAMPLE, "space|constraints", [{"expr": expr}])) == ""


def test_a_driven_joint_to_the_world():
    rail = {"drives": {"push": {"joint": "x", "control": "torque"}}}
    data = edit(edit(EXAMPLE, "space|node_types|Torso|drives", rail), "space|constraints", [
        {"expr": "drives.all()[-1] == {'edge': None, 'node': 'torso', 'drive': 'push', 'joint': 'x', 'control': 'torque'}"}])
    assert problems(data) == ""
    loose = edit(edit(data, "robots|walker|nodes|torso|frames|anchor"), "space|constraints", [{"expr": "len(drives.all()) == 5"}])
    assert problems(loose) == "", "a torso that is not anchored has no joint there to drive"
