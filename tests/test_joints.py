"""The joint schemas: joints, joint_limits, joint_dynamics, springs and limit_sweep. Drives and sensors are in test_drives_sensors.py."""
import json
import math
import random
import re
from types import SimpleNamespace

import cdrf
import mujoco
import numpy as np
import pytest
from cdrf.frames import Tf
from scipy.spatial.transform import Rotation

from newform import EXAMPLE, ROOT, edit, pinned, problems, read, schema, using

REFERENCE = json.loads((ROOT / "tests" / "fixtures" / "reference" / "joints.json").read_text())
TOLERANCE = 1e-12  # metres, radians, and entries of a rotation matrix
G, N, E, T = "robots|walker", "robots|walker|nodes", "robots|walker|edges", "space|edge_types"
KNEES = f"{T}|knee_knee"


def walker(data=EXAMPLE):
    return read(data).robots["walker"]


def close(a, b):
    return np.allclose(a, b, rtol=0, atol=TOLERANCE)


# --- walker, against format 4.0 --------------------------------------------------------------------------------------
def values(e):
    """The joints of an edge or node as format 4.0 resolved them, in series order. Its 'continuous' is a revolute joint with no limit."""
    joints, limits = e.field("joints.joints", default={}), e.field("joint_limits.limits", default={})
    out = []
    for j in e.field("joints.order") or joints:
        spring = e.field("springs.joints", default={}).get(j, {"stiffness": 0, "rest": 0})
        out.append({
            "type": "continuous" if joints[j]["type"] == "revolute" and j not in limits else joints[j]["type"],
            "axis": joints[j]["axis"], "limit": limits.get(j), "initial": e.field("joints.initial").get(j),
            "zero_offset": e.field("joints.zero_offset", default={}).get(j, 0),
            "dynamics": {**{k: e.field(f"joint_dynamics.{k}", default={}).get(j, 0) for k in ("damping", "friction", "armature")},
                         "stiffness": spring["stiffness"], "spring_ref": spring["rest"]}})
    return out


def test_walkers_joints_are_those_of_format_4():
    """Numbers are equal to the last bit: walker's joints hold no expression."""
    robot, want = walker(), REFERENCE["walker"]
    assert {e.id for e in robot.elements("edges")} == set(want["edges"])
    for id, old in want["edges"].items():
        e = robot.element("edges", id)
        assert values(e) == [{k: v for k, v in j.items() if k != "driver"} for j in old["joints"]], id
        assert e.field("graph.ends")[e.field("joints.moves")]["node"] == old["child"], "a positive value moves what was the child"
    assert values(robot.element("nodes", "torso")) == [{k: v for k, v in j.items() if k != "driver"} for j in want["anchors"]["torso"]]


def test_walker_moves_as_format_4s_mjcf_does():
    """Every part's place at random joint values, against the MJCF that format 4.0 wrote. Each body there has the world's
    orientation at rest, so its rotation is compared as a turn from rest."""
    robot, rng = walker(), random.Random(5)
    rest = cdrf.layout(robot).pose
    model = mujoco.MjModel.from_xml_path(str(ROOT / "tests" / "fixtures" / "reference" / "walker.xml"))
    names = {("nodes", "torso", j): f"torso.anchor/{i}" for i, j in enumerate(("x", "z", "pitch"))}
    names |= {("edges", f"e{i}", "hinge"): f"e{i}/0" for i in range(5)}
    assert {j.key for j in cdrf.robot_joints(robot)} == set(names)
    for _ in range(5):
        q, data = {k: rng.uniform(-1.4, 1.4) for k in names}, mujoco.MjData(model)
        for k, name in names.items():
            data.qpos[model.joint(name).qposadr[0]] = q[k]
        mujoco.mj_forward(model, data)
        for n, tf in cdrf.poses(robot, q).items():
            body = model.body(n).id
            assert close(tf.p, data.xpos[body]) and close(tf.R, data.xmat[body].reshape(3, 3) @ rest[n].R), n


# --- zero offsets and joints in series -------------------------------------------------------------------------------
def arm(offsets, moves="lower", **more):
    """Format 4.0's test arm: two hinges in series with zero offsets, between ports that are both tilted."""
    a = REFERENCE["arm"]
    ends = {"upper": {}, "lower": a["mate"]} if moves == "lower" else {"upper": a["mate"], "lower": {}}
    return {"cdrf": "5.0", "space": {
        "name": "t/arm", "schemas": {s: {"version": "1.0"} for s in ("graph", "frames", "joints", "joint_limits")},
        "node_types": {t: {"graph": {"ports": {"p": {}}}, "frames": {"ports": {"p": a[port]}}}
                       for t, port in (("Torso", "parent_port"), ("Arm", "child_port"))},
        "edge_types": {"shoulder": {
            "graph": {"ends": {"upper": {"node": ["Torso" if moves == "lower" else "Arm"], "port": ["p"]},
                               "lower": {"node": ["Arm" if moves == "lower" else "Torso"], "port": ["p"]}}},
            "frames": {"ends": ends},
            "joints": {"joints": {j: {"type": "revolute", "axis": axis} for j, axis in zip("ba", a["axes"])}, "order": ["b", "a"],
                       "moves": moves, "zero_offset": dict(zip("ba", offsets)), **more}}}},
        "robots": {"walker": {
            "nodes": {"t": {"type": "Torso", "frames": {"root": True, "anchor": {}}}, "a": {"type": "Arm"}},
            "edges": {"e": {"type": "shoulder", "graph": {"ends": {
                "upper": {"node": "t" if moves == "lower" else "a", "port": "p"},
                "lower": {"node": "a" if moves == "lower" else "t", "port": "p"}}}}}}}}


def by_hand(offsets, q):
    """The arm's pose in the torso, worked out with scipy alone."""
    def tf(xyz, rpy):
        out = np.eye(4)
        out[:3, :3], out[:3, 3] = Rotation.from_euler("xyz", rpy).as_matrix(), xyz
        return out
    a = REFERENCE["arm"]
    pose = tf(**a["parent_port"])
    for axis, o, v in zip(a["axes"], offsets, q):
        pose = pose @ tf((0, 0, 0), Rotation.from_rotvec(np.array(axis) * (o + v)).as_euler("xyz"))
    return pose @ tf(**a["mate"]) @ np.linalg.inv(tf(**a["child_port"]))


@pytest.mark.parametrize("moves", ["lower", "upper"])
def test_a_zero_offset_turns_the_robot_at_rest_as_in_format_4(moves):
    want, robot = REFERENCE["arm"], walker(arm(REFERENCE["arm"]["offsets"], moves))
    assert cdrf.layout(robot).pose["a"].close(Tf(want["zero"]["R"], tuple(want["zero"]["p"])), TOLERANCE)
    first, second = cdrf.robot_joints(robot)
    assert (first.name, first.held, first.moved, second.name) == ("b", "t", "a", "a"), "in the order of joints.order, not of their names"
    assert close(first.axis, want["axes_at_zero"][0]) and close(second.axis, want["axes_at_zero"][1])
    for q in ((0, 0), (0.2, -0.4), (-0.6, 0.7)):
        got = cdrf.poses(robot, {first.key: q[0], second.key: q[1]})["a"]
        pose = by_hand(want["offsets"], q)
        assert close(got.R, pose[:3, :3]) and close(got.p, pose[:3, 3])


def test_which_end_a_joint_moves_does_not_depend_on_the_root():
    data = arm((0.3, -0.2))
    nodes = data["robots"]["walker"]["nodes"]
    other = edit(data, N, {"a": {"type": "Arm", "frames": {"root": True, "anchor": {}}}, "t": {"type": "Torso"}})
    q = {("edges", "e", "b"): 0.4, ("edges", "e", "a"): -0.9}
    here, there = cdrf.poses(walker(data), q), cdrf.poses(walker(other), q)
    assert list(nodes) == ["t", "a"] and there["a"].close(Tf()) and not here["a"].close(cdrf.layout(walker(data)).pose["a"], 0.01)
    assert (there["t"].inverse() * there["a"]).close(here["a"], TOLERANCE)


def test_a_prismatic_joint_slides_from_its_offset():
    data = edit(EXAMPLE, f"{KNEES}|joints", {"moves": "lower", "joints": {"hinge": {"type": "prismatic", "axis": [1, 0, 0]}},
                                             "zero_offset": {"hinge": "${upper.length / 5}"}})
    data = edit(data, f"{KNEES}|frames", {})
    robot = walker(data)
    assert close(cdrf.layout(robot).pose["l1"].p, (0.03, 0, -0.05 - 0.01)), "the offset reads a feature of the part at an end"
    assert close(cdrf.poses(robot, {("edges", "e1", "hinge"): 0.02})["l1"].p, (0.03, 0, -0.08))
    joint = next(j for j in cdrf.robot_joints(robot) if j.id == "e1")
    assert joint.origin == (0, 0, 0) and joint.axis == (1, 0, 0)


def test_the_second_joint_turns_about_where_the_first_took_it():
    joints = {"slide": {"type": "prismatic", "axis": [1, 0, 0]}, "hinge": {"type": "revolute", "axis": [0, 0, 1]}}
    data = edit(EXAMPLE, f"{KNEES}|joints", {"moves": "lower", "joints": joints, "order": ["slide", "hinge"], "zero_offset": {"slide": 0.1}})
    slide, hinge = (j for j in cdrf.robot_joints(walker(edit(data, f"{KNEES}|frames", {}))) if j.id == "e1")
    assert (slide.origin, hinge.origin) == ((0, 0, 0), (0.1, 0, 0))


def test_a_node_without_an_anchor_has_no_joints_to_the_world():
    loose = edit(edit(EXAMPLE, f"{N}|torso|frames|anchor"), "space|constraints", [{"expr": "len(joints.all()) == 5"}])
    assert {j.section for j in cdrf.robot_joints(walker(loose))} == {"edges"}
    held = edit(EXAMPLE, "space|constraints", [{"expr": "[j['joint'] for j in joints.all()][5:] == ['x', 'z', 'pitch'] and len(joints.all(type='prismatic')) == 2"}])
    assert len(cdrf.robot_joints(walker(held))) == 8


def test_a_value_for_a_joint_there_is_not():
    with pytest.raises(ValueError, match="no joint of the layout's tree is called"):
        cdrf.poses(walker(), {("edges", "e9", "hinge"): 0.1, "hinge": 1})
    second = edit(EXAMPLE, "space|node_types|Foot/Flat|joints", {"joints": {"slide": {"type": "prismatic", "axis": [1, 0, 0]}}})
    second = walker(edit(second, f"{N}|f0|frames", {"anchor": {}}))
    assert len(cdrf.robot_joints(second)) == 9
    with pytest.raises(ValueError, match="is called .*f0"):  # anchored, but not the root: it closes a loop
        cdrf.poses(second, {("nodes", "f0", "slide"): 0.1})


def test_joints_to_the_world_are_in_the_anchors_frame():
    anchor = {"xyz": [1, 2, 3], "rpy": [0, 0, math.pi / 2]}
    robot = walker(edit(EXAMPLE, f"{N}|torso|frames|anchor", anchor))
    torso = cdrf.poses(robot, {("nodes", "torso", "x"): 0.5, ("nodes", "torso", "pitch"): 0.2})["torso"]
    assert close(torso.p, (1, 2.5, 3)), "along the anchor's x, which is the world's y"
    assert close(torso.R, (Rotation.from_euler("z", math.pi / 2) * Rotation.from_euler("y", 0.2)).as_matrix())
    loose = walker(edit(EXAMPLE, f"{N}|torso|frames|anchor"))
    with pytest.raises(ValueError):
        cdrf.poses(loose, {("nodes", "torso", "x"): 0.5})


def test_a_robot_can_not_set_joints_its_type_has_not():
    rigid = edit(EXAMPLE, KNEES, {"graph": EXAMPLE["space"]["edge_types"]["knee_knee"]["graph"]})
    assert problems(rigid) == ""
    assert problems(edit(rigid, f"{E}|e1|joints", {"initial": {}})) == "/robots/walker/edges/e1/joints: its type 'knee_knee' has no joints data"


def test_an_axis_nearly_of_length_1_still_gives_a_rotation():
    data = edit(EXAMPLE, f"{KNEES}|joints|joints|hinge|axis", [0.57735, 0.57735, 0.57735])
    R = np.array(cdrf.poses(walker(data), {("edges", "e1", "hinge"): 3})["l1"].R)
    assert close(R @ R.T, np.eye(3))


HINGE = {"hinge": {"type": "revolute", "axis": [0, 1, 0]}}
TWO = {**HINGE, "twist": {"type": "revolute", "axis": [1, 0, 0]}}


@pytest.mark.parametrize("path, value, message", [
    (f"{KNEES}|joints|moves", ..., "/edge_types/knee_knee/joints/moves: required, but missing"),
    (f"{KNEES}|joints|moves", "child", "there is no end 'child' (there is lower, upper)"),
    (f"{KNEES}|joints|joints", TWO, "joints.order must list every joint once (hinge, twist), and it has none"),
    (f"{KNEES}|joints|order", ["hinge", "hinge"], "an entry is listed twice"),
    (f"{KNEES}|joints|joints", {"hinge": {"type": "revolute", "axis": [0, 2, 0]}}, "a direction has length 1"),
    (f"{KNEES}|joints|joints", {"hinge": {"type": "continuous", "axis": [0, 1, 0]}}, "is not one of revolute, prismatic"),
    (f"{KNEES}|joints|joints", {"hinge": {"type": "revolute"}}, "axis: required, but missing"),
    (f"{KNEES}|joints|zero_offset", {"hinge": 0.1}, "needs frames data"),
    (f"{KNEES}|joints|zero_offset", {"elbow": 0.1}, "there is no joint 'elbow' (there is hinge)"),
    ("space|node_types|Torso|joints|zero_offset", {"x": 0.1}, "unknown entry 'zero_offset'"),
    (f"{E}|e1|joints", {"initial": {"knee": 0.1}}, "there is no joint 'knee'"),
    (f"{E}|e1|joints", {"zero_offset": {"hinge": 0.1}}, "is fixed by the type 'knee_knee'"),
    (f"{KNEES}|joint_limits|stops", {"hinge": [1, -1]}, "1.0 is more than -1.0"),
    (f"{KNEES}|joint_limits|effort", {"hinge": -1}, "is outside 0"),
    (f"{E}|e1|joint_limits", {"range": {"hinge": [2, 3]}}, "/robots/walker/edges/e1: joint 'hinge' has no value it may take: its range and its stops do not meet"),
    (f"{E}|e1|joint_limits", {"stops": {"hinge": [0, 1]}}, "is fixed by the type"),
    (f"{E}|e1|joints", {"initial": {"hinge": 1.6}}, "/robots/walker/edges/e1: joint 'hinge' starts at 1.6, outside its limits -1.5 to 1.5"),
    (f"{KNEES}|joints|initial", {"hinge": 99}, "starts at 99"),
    (f"{E}|e0|joint_limits", {"range": {"hinge": [-1, 0]}}, "starts at 0.5, outside its limits -1"),
    ("space|node_types|Torso|joints|order", ["x", "z"], "joints.order must list every joint once (pitch, x, z), and it has x, z"),
    ("space|node_types|Torso|joint_limits|stops", {"x": [200, 300]}, "its range and its stops do not meet"),
    ("space|node_types|Torso|joints|initial", {"x": 200}, "starts at 200"),
    ("space|constraints", [{"expr": "joints.all(type='revolut') == []"}], "there is no type of joint 'revolut'"),
    (f"{KNEES}|joint_dynamics|damping", {"hinge": -1}, "is outside 0"),
    ("space|schemas|joints", {"version": "1.0", "optional": True}, "changes other schemas' values, so it cannot be optional"),
])
def test_what_is_refused(path, value, message):
    assert message in problems(edit(EXAMPLE, path, value))


# --- limits ----------------------------------------------------------------------------------------------------------
def limited(offset=0.0, **limits):
    data = edit(EXAMPLE, f"{KNEES}|features", {"zero_offset": {"type": "real", "min": -2, "max": 2, "default": offset}})
    data = edit(edit(data, f"{KNEES}|frames", {}), f"{KNEES}|joints|zero_offset", {"hinge": "${zero_offset}"})
    return edit(data, f"{KNEES}|joint_limits", limits)


def limits_of(data, edge="e1"):
    return walker(data).element("edges", edge).field("joint_limits.limits").get("hinge")


def test_stops_stay_where_they_are_and_a_range_moves_with_the_zero():
    """modular-robot's Bounded and Unbounded joints."""
    assert limits_of(limited(0.5, stops={"hinge": [-1.5, 1.5]})) == [-2.0, 1.0]
    assert limits_of(limited(0.5, range={"hinge": [-1.5, 1.5]})) == [-1.5, 1.5]
    assert limits_of(limited(0.5, stops={"hinge": [-1.5, 1.5]}, range={"hinge": [-1.2, 1.2]})) == [-1.2, 1.0]
    assert limits_of(limited(0.5)) is None
    assert limits_of(limited(0.1, stops={"hinge": [0, 0.3]}, range={"hinge": [0.2, 0.5]})) == [pytest.approx(0.2)] * 2, "they meet in one value"
    robots = limited(0, stops={"hinge": [-1.5, 1.5]})
    assert limits_of(edit(robots, f"{E}|e1|features", {"zero_offset": -0.25})) == [-1.25, 1.75], "each robot has its own offset"


def test_a_robots_tighter_limits():
    tight = edit(limited(0.5, stops={"hinge": [-1.5, 1.5]}), f"{E}|e1|joint_limits", {"range": {"hinge": [-0.5, 2.0]}})
    assert limits_of(tight) == [-0.5, 1.0], "the stops still hold"
    e = walker(tight).element("edges", "e1")
    assert e.field("joint_limits.range") == {"hinge": [-0.5, 2.0]} and e.field("joint_limits.stops") == {"hinge": [-1.5, 1.5]}
    window = edit(limited(range={"hinge": [-1, 1]}), f"{E}|e1|joint_limits", {"range": {"hinge": [-0.123456789, 0.1]}})
    assert limits_of(window) == [-0.123456789, 0.1] and limits_of(limited(range={"hinge": [-1, 1]})) == [-1, 1]
    assert pinned(tight)["robots"]["walker"]["space"] == pinned(edit(tight, f"{E}|e1|joint_limits"))["robots"]["walker"]["space"], (
        "a robot's own limits are not in the space hash")
    torso = edit(EXAMPLE, f"{N}|torso|joint_limits", {"range": {"x": [-1, 1]}})
    assert walker(torso).element("nodes", "torso").field("joint_limits.limits") == {"x": [-1, 1]}, "it is replaced whole"


def test_an_effort_limit_on_a_joint_nothing_drives():
    passive = edit(EXAMPLE, f"{KNEES}|drives")
    e = walker(passive).element("edges", "e1")
    assert e.field("joint_limits.effort") == {"hinge": 3.4} and e.field("drives.drives", default={}) == {}


def test_constraints_read_limits():
    read_ = lambda expr: problems(edit(EXAMPLE, "space|constraints", [{"on": {"edge": ["knee_knee"]}, "expr": expr}]))
    assert read_("joint_limits.limits['hinge'][1] - joint_limits.limits['hinge'][0] == 3.0") == ""
    assert "breaks the constraint" in read_("joint_limits.limits['hinge'][1] > 2")


# --- springs, sweeps, and each schema without the others ---------------------------------------------------------------
def test_springs():
    data = edit(edit(EXAMPLE, "space|schemas|springs", {"version": "1.0"}), f"{KNEES}|springs", {"joints": {"hinge": {"stiffness": 2}}})
    assert walker(data).element("edges", "e1").field("springs.joints") == {"hinge": {"stiffness": 2, "rest": 0}}
    assert "stiffness: required, but missing" in problems(edit(data, f"{KNEES}|springs", {"joints": {"hinge": {"rest": 1}}}))


def test_how_a_limit_was_found():
    """On a robot only, so it is named beside the space, and a reader without it reads the rest."""
    data = edit(EXAMPLE, "schemas|limit_sweep", {"version": "1.0", "optional": True})
    data = edit(data, f"{E}|e1|limit_sweep", {"swept_step": 0.01, "swept_accuracy": 0.0005})
    data = edit(data, f"{E}|e2|limit_sweep", {"swept_step": 0.01})
    robot = walker(data)
    assert robot.element("edges", "e1").field("limit_sweep.swept_accuracy") == 0.0005
    assert robot.element("edges", "e2").field("limit_sweep.swept_accuracy", default=None) is None
    assert cdrf.space_hash(data["space"]) == cdrf.space_hash(EXAMPLE["space"])
    without = cdrf.read(pinned(data), schemas=set(data["space"]["schemas"])).robots["walker"]
    assert without.element("edges", "e1").field("joint_limits.limits") == {"hinge": [-1.5, 1.5]}
    with pytest.raises(cdrf.Unavailable):
        without.element("edges", "e1").field("limit_sweep.swept_step")
    assert "is outside 0" in problems(edit(data, f"{E}|e1|limit_sweep|swept_step", -1))


NEEDS = {"joints": {"graph", "frames"}, "joint_limits": {"graph", "frames", "joints"}, "joint_dynamics": {"graph", "frames", "joints"},
         "springs": {"graph", "frames", "joints"}, "drives": {"graph", "frames", "joints"}, "sensors": {"graph", "frames"}}


@pytest.mark.parametrize("name", list(NEEDS))
def test_each_schema_needs_only_what_it_builds_on(name):
    keep = NEEDS[name] | {name}
    data = edit(edit(EXAMPLE, "space|constraints", []), "space|schemas", {s: {"version": "1.0"} for s in sorted(keep)})
    del data["space"]["material_types"]
    for section in ("node_types", "edge_types"):
        for t in data["space"][section].values():
            for s in set(t) - keep - {"features"}:
                del t[s]
    for part in [*data["robots"]["walker"]["nodes"].values(), *data["robots"]["walker"]["edges"].values()]:
        for s in set(part) - keep - {"type", "features"}:
            del part[s]
    assert problems(data) == ""


def test_a_reader_may_leave_an_optional_joint_schema_out():
    data = edit(EXAMPLE, "space|schemas|joint_dynamics", {"version": "1.0", "optional": True})
    robot = cdrf.read(pinned(data), schemas=set(data["space"]["schemas"]) - {"joint_dynamics"}).robots["walker"]
    assert robot.element("edges", "e0").field("joints.initial") == {"hinge": 0.5}


def test_the_core_keeps_its_shortcut_for_values_no_schema_changes():
    file = read(EXAMPLE)
    torso, join = file.space.element("node_types", "Torso"), file.space.element("edge_types", "knee_knee")
    frames = file.schemas["frames"]
    assert file.plain(torso, file.schemas["graph"], "ports") and not file.plain(join, frames, "ends"), "joints changes frames.Ends"
    assert not file.plain(torso, frames, "ports"), "its poses hold expressions"


def test_a_changed_value_is_worked_out_for_each_robot():
    """The shortcut must not hold for a type that is changed, however deep in a field it is."""
    flip = schema("flip", builds_on={"frames": "1.0"}, changes={"frames.Direction": "f"},
                  code=SimpleNamespace(f=lambda v, x, at: [-a for a in v] if x.parameter("scale") > 1 else None))
    data = edit(using(EXAMPLE, flip), f"{G}|parameters|scale", 1.5)
    robot = read(data, (flip,)).robots["walker"]
    assert robot.element("edges", "e1").field("joints.joints")["hinge"]["axis"] == [0, -1, 0]


@pytest.mark.parametrize("type", ["frames.Direction", "Arrow", "list<Arrow>", "map<Arrow>"])
def test_which_fields_keep_the_shortcut(type):
    arrows = schema("arrows", builds_on={"graph": "1.0", "frames": "1.0"}, value_types={"Arrow": {"class": {"along": "frames.Direction"}}},
                    on={"graph.node_types": {"arrow": {"type": type, "optional": True}, "length": {"type": "real", "default": 1}}})
    flip = schema("flip", builds_on={"frames": "1.0"}, changes={"frames.Direction": "f"}, code=SimpleNamespace(f=lambda v, x, at: None))
    for others, kept in ((), True), ((flip,), False):
        file = read(using(EXAMPLE, arrows, *others), (arrows, *others))
        torso = file.space.element("node_types", "Torso")
        assert file.plain(torso, arrows, "arrow") is kept and file.plain(torso, arrows, "length")


def test_a_half_turn_and_more():
    """rpy can't say how far a joint turned, only where to; the pose is what counts."""
    for offset in (math.pi, -math.pi, 2 * math.pi, 5.0):
        robot = walker(arm((offset, 0)))
        assert close(cdrf.layout(robot).pose["a"].R, by_hand((offset, 0), (0, 0))[:3, :3])


# --- the Reference -----------------------------------------------------------------------------------------------------
PAGES = sorted((ROOT / "wiki" / "content" / "Reference").glob("2[3-9] *.md"))


@pytest.mark.parametrize("page, example", [(p.stem, b) for p in PAGES for b in re.findall(r"```json\n(.*?)```", p.read_text(), re.S)])
def test_the_examples_in_the_reference_work(page, example):
    """Each is put into walker: on the join of two knees, on a knee, on that join in the robot, or as a constraint."""
    text = example.strip().replace("{…}", "null")
    v = json.loads(text if text.startswith("{") else "{" + text + "}")
    if "expr" in v:
        data = edit(EXAMPLE, "space|constraints", [v])
    else:
        (name, block), = v.items()
        at = {"knee_knee": KNEES, "e1": f"{E}|e1", "sensors": "space|node_types|Knee"}.get(name, KNEES)
        data = edit(EXAMPLE, "schemas|limit_sweep", {"version": "1.0", "optional": True})
        for s, x in (block if name in ("knee_knee", "e1") else v).items():
            if s not in ("type", "graph"):  # those are walker's own
                data = edit(data if s == "limit_sweep" else edit(data, f"space|schemas|{s}", {"version": "1.0"}), f"{at}|{s}", x)
    assert problems(data) == ""
