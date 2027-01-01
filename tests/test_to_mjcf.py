"""The MJCF converter on the new form (SPEC §11): what it writes, as MuJoCo reads it, what it reports and what it refuses."""
import itertools
import json
import math
import random
import xml.etree.ElementTree as ET
from types import SimpleNamespace

import mujoco
import numpy as np
import pytest
from scipy.spatial.transform import Rotation

import cdrf
from cdrf.cli import main
from cdrf.convert import mjcf
from cdrf.standard.frames import pose_tf
from newform import EXAMPLE, ROOT, edit, pinned, read, schema, using

REFERENCE = ROOT / "tests" / "fixtures" / "reference"
TYPES, NODES, EDGES = "space|node_types", "robots|r|nodes", "robots|r|edges"
HINGE, SHAPE, MOTOR = "edges/a/joints/hinge", "nodes/a/collision/rod", "edges/a/drives/motor"


# --- robots to convert -------------------------------------------------------------------------------------------------
def arm(end="Tip", **space):
    """A torso `t` with one hinged arm `a`, which has a rigid end `e`: a `Tip` (a sensor and no body), a `Pad` (both) or a `Cap` (a body)."""
    def part(ports, **more):
        return {"graph": {"ports": {p: {"type": p} for p in ports}}, "frames": {"ports": ports}, **more}

    def solid(name, density=1000, **shape):
        return {"shapes": {"geometry": {name: shape}}, "collision": {"shapes": {name: {}}}, "rigid_body": {"density": density}}
    touch = {"sensors": {"sensors": {"touch": {"kind": "touch", "pose": {"xyz": [0.01, 0, 0]}}}}}

    def small():
        return solid("box", 500, box={"size": [0.01, 0.01, 0.002]})
    join = {"graph": {"ends": {"arm": {"port_type": ["out"]}, "end": {"port_type": ["in"]}}}}
    return {"cdrf": "5.0", "space": {
        "name": "t/arm", "schemas": {"rigid_body_sim": {"version": "1.0"}}, **space,
        "node_types": {
            "Torso": part({"s0": {"xyz": [0.02, 0, 0]}}, **solid("ball", sphere={"radius": 0.02})),
            "Arm": part({"in": {}, "out": {"xyz": [0.05, 0, 0]}},
                        **solid("rod", cylinder={"radius": 0.006, "length": 0.05}, pose={"xyz": [0.025, 0, 0], "rpy": [0, math.pi / 2, 0]})),
            "Tip": part({"in": {}}, **touch), "Cap": part({"in": {}}, **small()), "Pad": part({"in": {}}, **small(), **touch)},
        "edge_types": {
            "torso_arm": {
                "graph": {"ends": {"torso": {"port_type": ["s0"]}, "arm": {"port_type": ["in"]}}}, "frames": {},
                "joints": {"joints": {"hinge": {"type": "revolute", "axis": [0, 0, 1]}}, "moves": "arm"},
                "joint_limits": {"stops": {"hinge": [-1, 1]}, "effort": {"hinge": 3}, "velocity": {"hinge": 4}},
                "drives": {"drives": {"motor": {"joint": "hinge", "control": "torque", "gear": 2, "action_range": [-1, 1]}}}},
            "arm_end": join}},
        "robots": {"r": {
            "nodes": {"t": {"type": "Torso", "frames": {"root": True}}, "a": {"type": "Arm"}, "e": {"type": end}},
            "edges": {"a": {"type": "torso_arm", "graph": {"ends": {"torso": {"node": "t", "port": "s0"}, "arm": {"node": "a", "port": "in"}}}},
                      "e": {"type": "arm_end", "graph": {"ends": {"arm": {"node": "a", "port": "out"}, "end": {"node": "e", "port": "in"}}}}}}}}


def edits(data, changes: dict):
    for path, value in changes.items():
        data = edit(data, path, value)
    return data


HOLD = {f"{NODES}|t|frames": {"root": True, "anchor": {}}}
JOIN = "space|edge_types|torso_arm"
TILTED = {"xyz": [0.1, -0.2, 0.3], "rpy": [0.2, -0.3, 0.4]}
SERIES = {  # three joints in series, two of them offset, between tilted ports
    f"{JOIN}|joints": {"joints": {"z_first": {"type": "revolute", "axis": [0, 0.6, 0.8]}, "slide": {"type": "prismatic", "axis": [0, 0, 1]},
                                  "last": {"type": "revolute", "axis": [1, 0, 0]}},
                       "order": ["z_first", "slide", "last"], "moves": "arm", "zero_offset": {"z_first": 0.3, "slide": 0.02, "last": -0.2}},
    f"{JOIN}|joint_limits": {}, f"{JOIN}|drives": {}, f"{TYPES}|Torso|frames|ports|s0": TILTED,
    f"{TYPES}|Arm|frames|ports|in": {"xyz": [0.03, 0.02, -0.01], "rpy": [-0.1, 0.3, -0.2]},
    f"{JOIN}|frames": {"ends": {"arm": {"xyz": [0.07, -0.03, 0.05], "rpy": [0.3, 0.2, -0.4]}, "torso": {"rpy": [0.5, 0, 0.1]}}}}
HELD = {  # two joints to the world, at a tilted anchor
    f"{NODES}|t|frames": {"root": True, "anchor": TILTED},
    f"{TYPES}|Torso|joints": {"joints": {"rail": {"type": "prismatic", "axis": [1, 0, 0]}, "yaw": {"type": "revolute", "axis": [0, 0.6, 0.8]}},
                              "order": ["rail", "yaw"]}}


def rooted(data, node, **frames):
    """A copy of `data` whose robot `r` is laid out from `node`, and is loose unless `frames` has an anchor."""
    for n in data["robots"]["r"]["nodes"]:
        data = edit(data, f"{NODES}|{n}|frames", {"root": True, **frames} if n == node else {})
    return data


def converted(data, extra=(), **options):
    m = read(data, extra)
    return mjcf.convert(next(iter(m.robots.values())), **options)


def compiled(made, tmp_path):
    model = mujoco.MjModel.from_xml_path(str(mjcf.save(made, tmp_path / "robot.xml")))
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)
    return model, data


def notes(made, element, action="dropped") -> str:
    return "\n".join(r["what"] for r in made.sidecar["report"] if (r["element"], r["action"]) == (element, action))


def xml(made):
    return ET.fromstring(made.xml)


def refused(data, message, extra=(), **options):
    with pytest.raises(cdrf.ValidationError, match=message):
        converted(data, extra, **options)


# --- walker, against format 4.0 ------------------------------------------------------------------------------------------
def test_walker_is_the_file_that_format_4_wrote():
    """The same text, to the last byte; the report says the same of the same parts, in the same order."""
    made = mjcf.convert(cdrf.read(ROOT / "examples" / "walker.cdrf"))
    assert made.xml + "\n" == (REFERENCE / "walker.xml").read_text()
    old, new = json.loads((REFERENCE / "walker.xml.json").read_text()), made.sidecar
    assert [(e["what"], e["action"]) for e in new["report"]] == [(e["what"], e["action"]) for e in old["report"]]
    assert [e["element"].split("/")[1] for e in new["report"]] == [e["element"].split("/")[1] for e in old["report"]]
    assert new["target"] == "mjcf" and new["robot"] == "walker" and new["space"]["hash"] == cdrf.read(ROOT / "examples" / "walker.cdrf").space_hash
    assert new["features"]["nodes"]["f1"] == {"pattern": "spotted"}


def test_names_lead_back_to_the_file():
    made = converted(EXAMPLE)
    assert made.joints["e0/0"] == ("edges", "e0", "hinge") and made.joints["torso.anchor/2"] == ("nodes", "torso", "pitch")
    assert made.drives["e0/0"] == ("edges", "e0", "motor") and made.gears["e0/0"] == 0.93
    assert made.geoms["l0.collision0"] == ("l0", "link") and made.sensors == {f"{n}.tip": (n, "tip") for n in ("l0", "l1", "r0")}
    assert made.roots == ["torso"] and made.body_of["f0"] == "f0" and made.nodes["f0"] == ["f0"]


# --- which schemas a file has --------------------------------------------------------------------------------------------
@pytest.mark.parametrize("lacks", ["rigid_body", "joints"])
def test_a_file_lacking_a_required_schema_is_refused(lacks):
    data = arm()
    held = {"graph", "frames", "shapes", "visual", "collision", "mass", "materials", "contact", "rigid_body", "sensors", "joints"}
    data["space"]["schemas"] = {s: {"version": "1.0"} for s in held - {lacks}}
    for t in (*data["space"]["node_types"].values(), *data["space"]["edge_types"].values()):
        for s in (lacks, "joint_limits", "drives"):
            t.pop(s, None)
    assert cdrf.check(pinned(data)) == [], "the file is good, and only the converter needs more"
    refused(data, f"/?schemas/{lacks}: the MJCF converter needs schema '{lacks}', and the file does not name it")


def test_a_required_schema_that_was_not_read_is_refused():
    data = edit(arm(), "space|schemas|rigid_body", {"version": "1.0", "optional": True})
    robot = cdrf.read(pinned(data), schemas=set(cdrf.schemas.newest("rigid_body_sim")) - {"rigid_body"}).robots["r"]
    with pytest.raises(cdrf.ValidationError, match="'rigid_body', which is optional in this file and was not read"):
        mjcf.convert(robot)


PAINT = schema("paint", builds_on={"graph": "1.0"}, on={"graph.node_types": {"coats": {"type": "integer", "default": 2}}})


def test_an_optional_schema_it_does_not_know_is_reported():
    data = edit(using(arm(), PAINT, optional=True), f"{TYPES}|Arm|paint", {"coats": 3})
    for extra in ((PAINT,), ()):  # whether or not there is a definition of it
        made = mjcf.convert(cdrf.read(pinned(data, (PAINT,)), extra=extra))
        assert "does not know this schema, which is optional" in notes(made, "schemas/paint")
        assert made.xml == converted(arm()).xml
    refused(data, "schemas/paint", (PAINT,), strict=True)
    assert made.sidecar["space"]["partial_hash"].startswith("partial:") and "hash" not in made.sidecar["space"]


def test_a_required_schema_it_does_not_know_is_refused():
    refused(using(arm(), PAINT), "the file requires schema 'paint', which the MJCF converter does not know", (PAINT,))


def test_a_schema_that_changes_values_is_written_through_them():
    grow = schema("grow", code=SimpleNamespace(grow=lambda v, x, at: {**v, "radius": 2 * v["radius"]}), builds_on={"shapes": "1.0", "graph": "1.0"},
                  changes={"shapes.Sphere": "grow"})
    made = converted(using(arm(), grow), (grow,), strict=False)
    assert xml(made).find(".//geom[@name='t.collision0']").get("size") == "0.04"
    assert "only its changes" in notes(made, "schemas/grow", "default")


def test_an_optional_schema_it_knows_and_was_not_read_is_reported():
    data = edit(arm(), "space|schemas|drives", {"version": "1.0", "optional": True})
    made = mjcf.convert(cdrf.read(pinned(data), schemas=set(cdrf.schemas.newest("rigid_body_sim")) - {"drives"}).robots["r"])
    assert "was not read" in notes(made, "schemas/drives") and xml(made).find("actuator") is None


def test_what_says_nothing_to_a_simulator_is_not_reported():
    data = using(arm(), *(cdrf.standard_schemas()[s] for s in ("components", "symmetries", "limit_sweep")))
    assert not [e for e in converted(data).sidecar["report"] if e["element"].startswith("schemas/")]


# --- bodies and joints -------------------------------------------------------------------------------------------------
def test_a_jointed_arm_on_a_loose_root(tmp_path):
    made = converted(arm())
    assert made.nodes == {"t": ["t"], "a": ["a", "e"]} and made.joints == {"a/0": ("edges", "a", "hinge")}
    assert made.drives == {"a/0": ("edges", "a", "motor")} and made.gears == {"a/0": 2.0} and made.sensors == {"e.touch": ("e", "touch")}
    root, a = xml(made), xml(made).find(".//body[@name='a']")
    assert root.find("worldbody/body[@name='t']/freejoint") is not None and a.get("pos") == "0.02 0.0 0.0"
    assert a.find("joint").attrib == {"name": "a/0", "type": "hinge", "pos": "0.0 0.0 0.0", "axis": "0.0 0.0 1.0",
                                      "range": "-1.0 1.0", "actuatorfrcrange": "-3.0 3.0"}
    assert root.find("actuator/motor").attrib == {"name": "a/0", "joint": "a/0", "gear": "2.0", "ctrlrange": "-1.0 1.0"}
    assert root.find("sensor/touch").attrib == {"name": "e.touch", "site": "e.touch"}
    assert a.find("geom").get("size") == "0.006 0.025"  # MuJoCo's cylinder size is radius, half length
    assert "a velocity limit" in notes(made, HINGE)
    m, d = compiled(made, tmp_path)
    assert m.body("a").mass == pytest.approx(1000 * np.pi * 0.006 ** 2 * 0.05) and d.body("a").xipos == pytest.approx([0.045, 0, 0])
    assert m.site("e.touch").size[0] >= 0.04  # the site holds the arm, so it reads its contacts


def moves_alike(data, tmp_path, **options):
    """Every shape's place at random joint values: MuJoCo's, against that of `cdrf.poses`. Returns what was converted."""
    robot, rng = read(data).robots["r"], random.Random(3)
    made = mjcf.convert(robot, **options)
    m, d = compiled(made, tmp_path)
    for _ in range(4):
        q = {name: rng.uniform(-0.9, 0.9) for name in made.joints}
        for name, x in q.items():
            d.joint(name).qpos[0] = x
        mujoco.mj_forward(m, d)
        where = cdrf.poses(robot, {made.joints[name]: x for name, x in q.items()})
        for g, (n, shape) in made.geoms.items():
            geometry = robot.element("nodes", n).type.field("shapes.geometry")[shape]
            want = where[n] * pose_tf(geometry["pose"])
            assert d.geom(g).xpos == pytest.approx(want.p, abs=1e-12), g
            assert d.geom(g).xmat.reshape(3, 3) == pytest.approx(np.array(want.R), abs=1e-12), g
    return made


@pytest.mark.parametrize("keep", [False, True])
@pytest.mark.parametrize("root", ["t", "a", "e"])
@pytest.mark.parametrize("changes", [{}, SERIES], ids=["hinge", "series"])
def test_every_part_moves_as_the_file_says(changes, root, keep, tmp_path):
    """Whichever end an edge is entered from, with offsets, and with or without stages."""
    frames = {} if root == "a" else {"anchor": TILTED}
    made = moves_alike(rooted(edits(arm("Cap"), changes), root, **frames), tmp_path, keep_bodies=keep)
    assert made.roots == [root] and (".stage" in made.xml) == (bool(changes) and not keep)


@pytest.mark.parametrize("keep", [False, True])
def test_joints_to_the_world(keep, tmp_path):
    made = moves_alike(edits(arm("Cap"), {**SERIES, **HELD}), tmp_path, keep_bodies=keep)
    assert made.joints["t.anchor/0"] == ("nodes", "t", "rail") and made.joints["t.anchor/1"] == ("nodes", "t", "yaw")
    assert xml(made).find(".//joint[@name='t.anchor/1']").get("range") is None


def test_the_choice_of_root_changes_no_physics(tmp_path):
    """A loose robot, its root at either end of two hinges: the same joint accelerations at the same state and action."""
    def run(root):
        data = edits(arm("Pad"), {"space|edge_types|arm_end|joints": {"joints": {"wrist": {"type": "revolute", "axis": [0, 0.6, 0.8]}}, "moves": "end"},
                                  f"{JOIN}|joint_dynamics": {"damping": {"hinge": 0.01}, "armature": {"hinge": 1e-6}},
                                  f"{JOIN}|springs": {"joints": {"hinge": {"stiffness": 0.2, "rest": 0.1}}}})
        m, d = compiled(converted(rooted(data, root)), tmp_path / root)
        m.opt.gravity[:] = 0
        for name, q, qd in (("a/0", 0.4, 1.5), ("e/0", -0.6, -2.0)):
            d.joint(name).qpos[0] = q
        d.actuator("a/0").ctrl[0] = 0.01
        mujoco.mj_forward(m, d)
        return [d.joint(n).qacc[0] for n in ("a/0", "e/0")]
    assert run("t") == pytest.approx(run("e"), rel=1e-6) and run("t") == pytest.approx(run("a"), rel=1e-6)


def two_pieces(first: dict, second: dict):
    """The arm, and a second one that isn't joined to it."""
    data = arm("Cap")
    r = data["robots"]["r"]
    for n in ("t", "a", "e"):
        r["nodes"][n + "2"] = dict(r["nodes"][n])
    for e in ("a", "e"):
        ends = {k: {**x, "node": x["node"] + "2"} for k, x in r["edges"][e]["graph"]["ends"].items()}
        r["edges"][e + "2"] = {**r["edges"][e], "graph": {"ends": ends}}
    r["nodes"]["t"]["frames"], r["nodes"]["t2"]["frames"] = {"root": True, **first}, {"root": True, **second}
    return data


def test_a_robot_with_several_roots(tmp_path):
    made = moves_alike(two_pieces({"anchor": {}}, {"anchor": {"xyz": [0, 0.2, 0], "rpy": [0, 0, 1]}}), tmp_path)
    assert made.roots == ["t", "t2"] and [b.get("name") for b in xml(made).findall("worldbody/body")] == ["t", "t2"]
    m, d = compiled(made, tmp_path)
    assert (m.njnt, m.nu) == (2, 2) and d.body("t2").xpos == pytest.approx([0, 0.2, 0])
    assert notes(made, "nodes/t2", "default") == ""


def test_several_roots_may_be_loose_or_held(tmp_path):
    made = converted(two_pieces({}, {"anchor": {"xyz": [0, 0.2, 0]}}))
    assert [b.find("freejoint") is not None for b in xml(made).findall("worldbody/body")] == [True, False]
    made = converted(two_pieces({}, {}))
    assert notes(made, "nodes/t2", "default") == "starts at the world's origin, as t does"
    m, d = compiled(made, tmp_path)
    assert (m.nq, m.nv) == (16, 14)
    hits = {frozenset((m.geom(c.geom1).name, m.geom(c.geom2).name)) for c in d.contact}
    assert frozenset(("t.collision0", "t2.collision0")) in hits, "pieces collide with each other"


def test_a_loop_is_refused_naming_its_edge():
    data = edits(arm("Cap"), {f"{TYPES}|Cap|graph|ports|s0": {"type": "s0"}, f"{TYPES}|Cap|frames|ports|s0": {}, f"{TYPES}|Arm|graph|ports|in2": {"type": "in"},
                              f"{TYPES}|Arm|frames|ports|in2": {}, f"{EDGES}|loop": {
                                  "type": "torso_arm", "graph": {"ends": {"torso": {"node": "e", "port": "s0"}, "arm": {"node": "a", "port": "in2"}}}}})
    refused(data, "edges/loop: the edge closes a loop")


def test_an_anchor_that_is_not_the_roots_is_refused():
    refused(edit(arm(), f"{NODES}|e|frames", {"anchor": {}}), "nodes/e: is anchored and is not a root")


def test_a_node_called_world_is_refused():
    data = json.loads(json.dumps(arm()).replace('"t"', '"world"'))
    refused(data, "nodes/world: MuJoCo keeps the name")


def test_joints_in_series_get_stages_and_an_exclusion():
    made = converted(edits(arm(), {**SERIES, "space|solver": {"stage": {"mass": 0.01, "inertia": 1e-6}}}))
    stage = xml(made).find(".//body[@name='a/0.stage']")
    assert stage.find("inertial").get("mass") == "0.01" and stage.find("body[@name='a/1.stage']/body[@name='a']") is not None
    assert xml(made).find("contact/exclude").attrib == {"body1": "a", "body2": "t"}
    assert "stage mass" not in json.dumps(made.sidecar) and "stage mass" in json.dumps(converted(edits(arm(), SERIES)).sidecar)


@pytest.mark.parametrize("off_diagonal", [{}, {"ixy": 0.1}, {"ixz": 0.1}, {"iyz": 0.1}, {"ixy": 1e-15}])
def test_an_inertia_is_written_whole(off_diagonal, tmp_path):
    tensor = {"ixx": 2, "iyy": 3, "izz": 4, "ixy": 0, "ixz": 0, "iyz": 0, **off_diagonal}
    made = converted(edit(arm(), f"{TYPES}|Torso|mass", {"total": 1, "inertia": tensor}))
    attr, absent = ("fullinertia", "diaginertia") if off_diagonal else ("diaginertia", "fullinertia")
    inertial = xml(made).find("worldbody/body[@name='t']/inertial")
    assert [float(x) for x in inertial.get(attr).split()] == list(tensor.values())[:6 if off_diagonal else 3] and inertial.get(absent) is None
    m, _ = compiled(made, tmp_path)
    turn = Rotation.from_quat(np.roll(m.body("t").iquat, -1)).as_matrix()
    want = [[2, tensor["ixy"], tensor["ixz"]], [tensor["ixy"], 3, tensor["iyz"]], [tensor["ixz"], tensor["iyz"], 4]]
    assert turn @ np.diag(m.body("t").inertia) @ turn.T == pytest.approx(np.array(want))


@pytest.mark.parametrize("mass, told", [
    ({"total": 0.1}, True), ({"total": 1, "inertia": {"ixx": 0, "iyy": 0.01, "izz": 0.01, "ixy": 0, "ixz": 0, "iyz": 0}}, True),
    ({"total": 1, "inertia": {"ixx": 0.8, "iyy": 0.1, "izz": 0.7, "ixy": 0, "ixz": 0, "iyz": 0}}, False),
    ({"total": 1, "inertia": {"ixx": 0.45, "iyy": 0.45, "izz": 0.8, "ixy": -0.35, "ixz": 0, "iyz": 0}}, False)])
def test_an_inertia_that_mujoco_would_refuse(mass, told, tmp_path):
    """A point mass, a thin rod, and plates, one of them turned, whose inertias fit only but for a rounding."""
    made = converted(edits(arm("Cap"), {f"{TYPES}|Arm|mass": mass, "space|rigid_merging": {"merge": False}}))
    given = mass.get("inertia", dict.fromkeys(("ixx", "iyy", "izz"), 0))
    assert compiled(made, tmp_path)[0].body("a").inertia.sum() == pytest.approx(given["ixx"] + given["iyy"] + given["izz"], abs=1e-9)
    assert ("inertia of 0" in notes(made, "edges/a", "default")) == told


def test_what_has_mass_but_is_no_body_is_reported():
    assert "a stated mass" in notes(converted(edit(arm(), f"{TYPES}|Tip|mass", {"total": 5})), "nodes/e")


def test_a_hyperedge_is_reported():
    data = edit(arm(), "space|hyperedge_types", {"pair": {"graph": {"roles": {"of": {"node": ["Torso", "Arm"]}}}}})
    data = edit(data, "robots|r|hyperedges", {"h": {"type": "pair", "graph": {"members": {"of": {"node": "t"}}}}})
    assert notes(converted(data), "hyperedges/h") == "a hyperedge: the converter writes none"


def chain(n):
    data = arm("Cap")
    r = data["robots"]["r"]
    data["space"]["edge_types"]["torso_arm"]["graph"]["ends"]["torso"] = {"port_type": ["s0", "out"]}
    del r["nodes"]["e"], r["edges"]["e"]
    for i in range(n):
        r["nodes"][f"a{i}"] = {"type": "Arm"}
        r["edges"][f"a{i}"] = {"type": "torso_arm", "graph": {"ends": {"torso": {"node": f"a{i - 1}" if i else "a", "port": "out"}, "arm": {"node": f"a{i}", "port": "in"}}}}
    return data


def test_a_chain_too_long_for_mujoco_is_refused(tmp_path):
    refused(chain(600), "more than 490 bodies in a row")


def test_shapes_without_rigid_body_data_weigh_nothing():
    data = arm("Cap")
    del data["space"]["node_types"]["Cap"]["rigid_body"]
    made = converted(data)
    assert "taken to weigh nothing" in notes(made, "nodes/e", "default") and made.geoms["e.collision0"] == ("e", "box")


# --- merging -----------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("end", ["Cap", "Tip"])
@pytest.mark.parametrize("space, type, node", list(itertools.product([None, True, False], repeat=3)))
def test_who_merges(end, space, type, node):
    data = arm(end)
    del data["space"]["node_types"]["Tip"]["sensors"]
    for at, merge in (("space", space), (f"{TYPES}|{end}", type), (f"{NODES}|e", node)):
        if merge is not None:
            data = edit(data, f"{at}|rigid_merging", {"merge": merge})
    merged = next((x for x in (node, type, space) if x is not None), True)
    made = converted(data)
    assert made.nodes["a"] == (["a", "e"] if merged else ["a"]) and (made.body_of["e"] == "a") is merged
    # a space that says it of all parts says it of none that a joint moves, and of the root neither
    assert set(made.nodes) == {"t", "a"} | (set() if merged else {"e"})


def test_a_part_with_a_body_and_a_sensor_is_not_merged():
    made = converted(edit(arm("Pad"), f"{NODES}|e|rigid_merging", {"merge": True}))
    e = xml(made).find(".//body[@name='a']/body[@name='e']")
    assert made.nodes["e"] == ["e"] and e is not None and e.find("joint") is None


def test_a_part_that_weighs_a_load_is_not_merged():
    """A force sensor reads what its own node passes on, which a body merged with its neighbour can't tell."""
    data = edit(arm(), f"{TYPES}|Tip|sensors|sensors|touch|kind", "force")
    assert converted(data).body_of["e"] == "e" and converted(arm()).body_of["e"] == "a"


def test_a_part_kept_apart_has_the_same_place_and_mass(tmp_path):
    (m1, _), (m2, d2) = (compiled(converted(edit(arm("Cap"), "space|rigid_merging", {"merge": x})), tmp_path / str(x)) for x in (True, False))
    assert d2.body("e").xpos == pytest.approx([0.07, 0, 0]) and m1.body_mass.sum() == pytest.approx(m2.body_mass.sum())
    assert (m1.nq, m1.nv, m1.nu) == (m2.nq, m2.nv, m2.nu)


def test_keep_bodies(tmp_path):
    data = edits(arm("Cap"), SERIES)
    merged, kept = converted(data), converted(data, keep_bodies=True)
    assert merged.nodes["a"] == ["a", "e"] and kept.nodes == {"t": ["t"], "a": ["a"], "e": ["e"]}
    assert [j.get("name") for j in xml(kept).findall(".//body[@name='a']/joint")] == ["a/0", "a/1", "a/2"]
    (m1, _), (m2, _) = compiled(merged, tmp_path / "m"), compiled(kept, tmp_path / "k")
    assert m2.body_mass.sum() == pytest.approx(m1.body_mass.sum() - 2e-5)  # less the two stages


# --- contact and collisions ----------------------------------------------------------------------------------------------
RUBBER = {"friction": {"dynamic": 0.5, "torsional": 0.01, "rolling": 0.001}, "restitution": 0.1, "stiffness": 100, "damping": 5, "margin": 0.001}


def touching(surface):
    return edit(arm(), f"{TYPES}|Arm|contact", {"shapes": {"rod": surface}})


def test_contact_numbers_written_and_reported():
    g = xml(converted(touching(RUBBER))).find(".//geom[@name='a.collision0']").attrib
    assert (g["friction"], g["solref"], g["margin"]) == ("0.5 0.01 0.001", "-100.0 -5.0", "0.001")
    assert notes(converted(touching(RUBBER)), SHAPE, "default") == "" and "restitution" in notes(converted(touching(RUBBER)), SHAPE)
    for k in ("sliding", "torsional", "rolling", "restitution", "stiffness", "damping"):
        assert k in notes(converted(arm()), SHAPE, "default")


def test_half_a_softness_is_reported():
    made = converted(touching({"stiffness": 100}))
    assert "contact damping" in notes(made, SHAPE, "default") and "stiffness" in notes(made, SHAPE) and "solref" not in made.xml


@pytest.mark.parametrize("friction, dimensions", [({"dynamic": 1}, 3), ({"torsional": 0.05}, 4), ({"rolling": 0.01}, 6), ({"torsional": 0, "rolling": 0}, 3)])
def test_stated_friction_acts(friction, dimensions, tmp_path):
    """MuJoCo leaves torsional and rolling friction out of a contact unless it is told how many dimensions it has."""
    m, _ = compiled(converted(touching({"friction": friction})), tmp_path)
    assert m.geom("a.collision0").condim[0] == dimensions


def test_a_contacts_stiffness_is_mujocos_own():
    assert "scales both by the mass" in notes(converted(touching({"stiffness": 100, "damping": 5})), SHAPE, "emulated")


@pytest.mark.parametrize("friction, want", [
    ({"torsional": 0.01}, "1.0 0.01 0.0001"), ({"rolling": 0.002}, "1.0 0.005 0.002"), ({"static": 0.7}, "0.7 0.005 0.0001"),
    ({"dynamic": 0.5, "torsional": 0, "rolling": 0}, "0.5 0.0 0.0"), ({"static": 2, "dynamic": 0.5}, "0.5 0.005 0.0001")])
def test_friction(friction, want):
    made = converted(touching({"friction": friction}))
    assert xml(made).find(".//geom[@name='a.collision0']").get("friction") == want
    assert ("static friction" in notes(made, SHAPE)) == (len(friction) == 2)


def test_a_materials_surface_is_its_shapes():
    data = edits(arm(), {"space|material_types": {"rubber": {"contact": {"surface": RUBBER}}}, f"{TYPES}|Arm|materials": {"shapes": {"rod": {"material": "rubber"}}}})
    assert xml(converted(data)).find(".//geom[@name='a.collision0']").get("margin") == "0.001"


def test_collisions_lost_are_reported():
    asked = edit(arm(), f"{JOIN}|collision", {"collide": True})
    assert notes(converted(asked), "collision/a-t") == "collisions between a and t" and not notes(converted(arm()), "collision/a-t")
    refused(asked, "collisions between", strict=True)
    never = {"exclude": [{"node_types": [["Torso"], ["Arm"]]}]}
    assert not notes(converted(edit(asked, "space|collision", never)), "collision/a-t")


def test_a_part_merged_into_a_joined_body_is_reported():
    """The cap merges into the arm, so it can't hit the torso, which it isn't joined to."""
    made = converted(arm("Cap"))
    assert notes(made, "collision/a-t") == "collisions between e and t" and not notes(made, "collision/a-a")
    asked = edit(arm("Cap"), "space|edge_types|arm_end|collision", {"collide": True})
    assert notes(converted(asked), "collision/a-a") == "collisions between a and e"


@pytest.mark.parametrize("where", ["space", "robot"])
def test_an_exclusion_between_bodies_that_are_not_adjacent(where):
    at, pair = (("space", {"node_types": [["Torso"], ["Pad"]]}) if where == "space" else ("robots|r", {"nodes": ["t", "e"]}))
    def excluded(data):
        return [(x.get("body1"), x.get("body2")) for x in xml(converted(data)).findall("contact/exclude")]
    held, rule = edits(arm("Pad"), HOLD), {"exclude": [pair]}
    assert excluded(held) == [("a", "t")] and excluded(edit(held, f"{at}|collision", rule)) == [("a", "t"), ("e", "t")]
    assert excluded(edit(arm("Pad"), f"{at}|collision", rule)) == [], "on a loose torso, MuJoCo skips the pair itself"


@pytest.mark.parametrize("keep", [False, True])
@pytest.mark.parametrize("held, collide, double", list(itertools.product([False, True], repeat=3)))
def test_mujoco_collides_what_the_report_says(held, collide, double, keep, tmp_path):
    """The torso, grown to overlap the arm, touches it exactly when `collide` asks and nothing is reported lost."""
    joints = {"joints": {"hinge": {"type": "revolute", "axis": [0, 0, 1]}, **({"roll": {"type": "revolute", "axis": [0, 1, 0]}} if double else {})},
              "order": ["hinge", "roll"] if double else [], "moves": "arm"}
    made = converted(edits(arm("Pad"), {f"{JOIN}|collision": {"collide": collide}, f"{JOIN}|joints": joints, **(HOLD if held else {}),
                                        f"{TYPES}|Torso|shapes|geometry|ball|sphere|radius": 0.04}), keep_bodies=keep)
    m, d = compiled(made, tmp_path)
    touches = frozenset(("t.collision0", "a.collision0")) in {frozenset((m.geom(c.geom1).name, m.geom(c.geom2).name)) for c in d.contact}
    assert touches == (collide and not notes(made, "collision/a-t")) == (collide and (held or double and not keep))


def test_two_held_roots_cannot_touch(tmp_path):
    """MuJoCo never collides two bodies that are both fixed to the world. Their arms do collide, and nothing is said of either."""
    made = converted(two_pieces({"anchor": {}}, {"anchor": {}}))
    assert "collisions between t and t2" not in json.dumps(made.sidecar), "neither can move, so nothing is lost"
    m, d = compiled(made, tmp_path)
    pairs = {frozenset((m.geom(c.geom1).name, m.geom(c.geom2).name)) for c in d.contact}
    assert frozenset(("t.collision0", "t2.collision0")) not in pairs and frozenset(("a.collision0", "a2.collision0")) in pairs


def test_collision_groups_become_bits():
    groups = {"a": {"collides_with": ["world"]}, "b": {"collides_with": ["a", "b"]}, "c": {"collides_with": []}}
    data = edits(arm("Cap"), {"space|collision": {"groups": groups}, f"{TYPES}|Arm|collision|shapes|rod": {"group": "a"},
                              f"{TYPES}|Cap|collision|shapes|box": {"group": "b"}})
    made = converted(data)
    def bits(name):
        g = xml(made).find(f".//geom[@name='{name}']")
        return int(g.get("contype")), int(g.get("conaffinity"))
    table = {"world": (1, 1), "default": bits("t.collision0"), "a": bits("a.collision0"), "b": bits("e.collision0")}
    listed = {"world": [], "default": list(table), **{k: v["collides_with"] for k, v in groups.items()}}
    for x, y in itertools.combinations_with_replacement(table, 2):
        (tx, ax), (ty, ay) = table[x], table[y]
        assert bool(tx & ay or ty & ax) == (y in listed[x] or x in listed[y] or x == y == "world"), (x, y)
    refused(edit(data, "space|collision|groups", {**groups, **{f"g{i}": {"collides_with": []} for i in range(28)}}), "31 collision groups")
    most = edit(data, "space|collision|groups", {**groups, **{f"g{i}": {"collides_with": ["world"]} for i in range(26)}})
    mujoco.MjModel.from_xml_string(converted(most).xml)
    refused(edit(most, "space|collision|groups|one_more", {"collides_with": []}), "30 collision groups")


# --- drives --------------------------------------------------------------------------------------------------------------
POSITION = {"control": "position", "gains": {"kp": 5, "kd": 0.5}}
VELOCITY = {"control": "velocity", "gains": {"kp": 0.5}}
SERVOS = pytest.mark.parametrize("drive", [POSITION, VELOCITY], ids=["position", "velocity"])
STATES = pytest.mark.parametrize("u, q, qd", [(0.4, 0, 0), (0, 0.3, 0), (0, 0, 2), (-0.4, 0.3, -2)])


def driven(joint="revolute", limits=None, **drive):
    """The arm on a torso that is held, with one drive on its joint."""
    limits = {"stops": {"hinge": [-1, 1]}} if limits is None else limits
    return edits(arm(), {**HOLD, f"{TYPES}|Tip|sensors": {}, f"{JOIN}|joints|joints|hinge|type": joint, f"{JOIN}|joint_limits": limits, f"{JOIN}|joint_dynamics": {"armature": {"hinge": 0.01}, "damping": {"hinge": 0.01}},
                         f"{JOIN}|drives|drives|motor": {"joint": "hinge", **drive}})


def force(data, u, q=0.0, qd=0.0) -> float:
    m = mujoco.MjModel.from_xml_string(converted(data).xml)
    d = mujoco.MjData(m)
    d.ctrl[0], d.qpos[0], d.qvel[0] = u, q, qd
    mujoco.mj_forward(m, d)
    return d.qfrc_actuator[0]


@pytest.mark.parametrize("joint", ["revolute", "prismatic"])
@STATES
def test_a_servos_force(joint, u, q, qd):
    assert force(driven(joint, **POSITION), u, q, qd) == pytest.approx(5 * (u - q) - 0.5 * qd)
    assert force(driven(joint, control="position", gains={"kp": 5}), u, q, qd) == pytest.approx(5 * (u - q))
    assert force(driven(joint, control="position", gains={"kp": 0, "kd": 0.5}), u, q, qd) == pytest.approx(-0.5 * qd)
    assert force(driven(joint, **VELOCITY), u, q, qd) == pytest.approx(0.5 * (u - qd))
    assert force(driven(joint, control="torque", gear=3), u, q, qd) == pytest.approx(3 * u)


@SERVOS
def test_effort_and_action_range_hold_a_servo(drive):
    weak, kept = driven(limits={"effort": {"hinge": 0.2}}, **drive), driven(action_range=[-0.1, 0.2], **drive)
    assert force(weak, 1) == pytest.approx(0.2) and force(weak, -1) == pytest.approx(-0.2) and 0 < force(weak, 0.01) < 0.2
    assert force(kept, 9) == pytest.approx(force(driven(**drive), 0.2)) and force(kept, -9) == pytest.approx(force(driven(**drive), -0.1))


@pytest.mark.parametrize("drive", [POSITION, VELOCITY, {"control": "torque"}], ids=["position", "velocity", "torque"])
def test_ranges_with_equal_ends(drive):
    """MuJoCo ignores a range whose ends are equal: it would be no limit at all."""
    assert force(driven(limits={"effort": {"hinge": 0}}, **drive), 1) == pytest.approx(0, abs=1e-8)
    for at in (0.2, 0.0, -0.2):
        assert force(driven(control="torque", action_range=[at, at]), 9) == pytest.approx(at, abs=1e-8)
    assert xml(converted(driven(limits={"range": {"hinge": [0.2, 0.2]}}, **drive))).find(".//joint").get("range") == "0.199999999 0.2"


def test_a_position_drive_reaches_its_target():
    m = mujoco.MjModel.from_xml_string(converted(driven(**POSITION)).xml)
    d = mujoco.MjData(m)
    m.opt.gravity[:], d.ctrl[0] = 0, -0.4
    mujoco.mj_step(m, d, 2000)
    assert d.qpos[0] == pytest.approx(-0.4, abs=1e-3)


def test_joints_in_series_each_get_their_own_drive():
    servo = {k: {"joint": k, **POSITION} for k in ("z_first", "last")}
    data = edits(driven(**POSITION), {**SERIES, f"{JOIN}|joints|zero_offset": {}, f"{JOIN}|joint_dynamics": {"armature": {"z_first": 0.01, "last": 0.01}},
                                      f"{JOIN}|drives": {"drives": servo}})
    made = converted(data)
    assert made.drives == {"a/0": ("edges", "a", "z_first"), "a/2": ("edges", "a", "last")}
    m = mujoco.MjModel.from_xml_string(made.xml)
    d = mujoco.MjData(m)
    m.opt.gravity[:], m.opt.timestep = 0, 1e-4
    d.ctrl[:] = [0.3, -0.5]
    mujoco.mj_forward(m, d)
    assert [d.joint(n).qfrc_actuator[0] for n in ("a/0", "a/1", "a/2")] == pytest.approx([1.5, 0, -2.5])


@SERVOS
def test_a_servo_reports_nothing_but_its_gear(drive):
    made = converted(driven(action_range=[-1, 1], **drive), strict=True)
    [act] = xml(made).find("actuator")
    assert (act.tag, act.get("name"), act.get("joint")) == (drive["control"], "a/0", "a/0") and made.gears == {"a/0": 1.0}
    geared = converted(driven(gear=3, **drive))
    assert notes(geared, MOTOR) == f"gear; a {drive['control']} drive's action is its target" and geared.gears == {"a/0": 1.0}
    assert force(driven(gear=3, **drive), 0.4, 0.1, 1) == pytest.approx(force(driven(**drive), 0.4, 0.1, 1))


@pytest.mark.parametrize("drive, want", [
    ({"control": "position", "gains": {"kp": 5, "ki": 1}}, "ki; MuJoCo's position actuator has none"),
    ({"control": "velocity", "gains": {"kp": 5, "kd": 0.5, "ki": 0}}, "kd; MuJoCo's velocity actuator has none"),
    ({"control": "velocity", "gains": {"kp": 5, "kd": 0, "ki": 0}}, ""), ({**POSITION, "time_constant": 0.1}, "time_constant"),
])
def test_what_mujoco_lacks_is_reported_and_the_drive_written(drive, want):
    made = converted(driven(**drive))
    assert notes(made, MOTOR) == want and set(made.drives) == {"a/0"}
    if want:
        refused(driven(**drive), "edges/a/drives/motor", strict=True)


@pytest.mark.parametrize("drive, want", [
    ({"control": "position"}, "a position drive without kp"), ({"control": "velocity", "gains": {"kd": 2}}, "a velocity drive without kp"),
    ({}, "a drive that doesn't say its control"),
])
def test_a_drive_that_cannot_be_written_is_dropped_whole(drive, want):
    made = converted(driven(gear=3, time_constant=0.1, **drive))
    assert notes(made, MOTOR) == want and xml(made).find("actuator") is None and made.drives == made.gears == {}


def test_a_drive_on_a_joint_to_the_world():
    data = edits(arm(), {**HELD, f"{TYPES}|Torso|drives": {"drives": {"push": {"joint": "rail", "control": "torque"}}}})
    assert converted(data).drives == {"t.anchor/0": ("nodes", "t", "push"), "a/0": ("edges", "a", "motor")}


def test_a_start_that_is_not_zero_is_reported():
    assert "initial 0.5" in notes(converted(edit(arm(), f"{JOIN}|joints|initial", {"hinge": 0.5})), HINGE)
    assert "initial" not in notes(converted(edit(arm(), f"{JOIN}|joints|initial", {"hinge": 0})), HINGE)
    assert "initial 0.2" in notes(converted(driven(limits={"range": {"hinge": [0.2, 0.5]}}, control="torque")), HINGE), "0 is not allowed there"


def test_an_offset_shifts_no_target_and_no_spring():
    data = edits(driven(**POSITION), {f"{JOIN}|joints|zero_offset": {"hinge": 0.3}, f"{JOIN}|springs": {"joints": {"hinge": {"stiffness": 2, "rest": 0.1}}}})
    m = mujoco.MjModel.from_xml_string(converted(data).xml)
    d = mujoco.MjData(m)
    d.qpos[0] = d.ctrl[0] = 0.2
    mujoco.mj_forward(m, d)
    assert d.qfrc_actuator[0] == pytest.approx(0) and d.qfrc_spring[0] == pytest.approx(-0.2)
    assert m.jnt_range[0] == pytest.approx([-1.3, 0.7])  # the stops stay on the parts
    assert converted(edit(arm(), f"{JOIN}|joints|zero_offset", {"hinge": 0})).xml == converted(arm()).xml


# --- sensors, looks, meshes, settings ------------------------------------------------------------------------------------
def test_sensors(tmp_path):
    kinds = ["force", "torque", "imu", "touch", "magnetometer", "velocimeter", "frame", "rangefinder"]
    data = edit(arm(), f"{TYPES}|Arm|sensors", {"sensors": {k: {"kind": k} for k in kinds}})
    made = converted(edit(data, f"{TYPES}|Arm|sensors|sensors|force|noise", 0.1))
    assert set(made.sensors) == {"e.touch", *(f"a.{k}" for k in ("force", "torque", "imu.acc", "imu.gyro", "touch", "magnetometer", "velocimeter", "frame.pos", "frame.quat"))}
    assert "a rangefinder sensor" in notes(made, "nodes/a/sensors/rangefinder") and "noise" in notes(made, "nodes/a/sensors/force")
    assert compiled(made, tmp_path)[0].nsensor == 10


def test_a_touch_sensor_that_feels_another_part_says_so():
    made = converted(edit(arm("Cap"), f"{TYPES}|Arm|sensors", {"sensors": {"skin": {"kind": "touch"}}}))
    assert "feels what touches e too" in notes(made, "nodes/a/sensors/skin", "emulated")


def test_looks():
    data = edits(arm(), {f"{TYPES}|Arm|visual": {"shapes": {"rod": {"color": [1, 0, 0, 0.5]}}}})
    g = xml(converted(data))
    assert g.find(".//geom[@name='a.visual0']").get("rgba") == "1.0 0.0 0.0 0.5" and g.find("default/default/geom").get("group") == "3"
    assert xml(converted(arm())).find("default/default/geom").get("group") is None


def meshed(folder, kind, collider=None, name="cube", convert=True):
    import trimesh
    (folder / "meshes").mkdir(parents=True, exist_ok=True)
    path = f"meshes/{name}.{kind.partition('_')[0]}"
    trimesh.creation.box((0.02, 0.02, 0.02)).export(folder / path, file_type=kind)
    data = edits(arm("Cap"), {f"{TYPES}|Cap|shapes|geometry|box": {"mesh": {"file": path, "scale": [1, 1, 2]}}, f"{TYPES}|Cap|collision|shapes|box": collider or {},
                              "space|files": {path: "sha256:" + "0" * 64}})
    (folder / "r.cdrf").write_text(json.dumps(data))
    cdrf.update_files(folder / "r.cdrf")
    data = json.loads((folder / "r.cdrf").read_text())
    (folder / "r.cdrf").write_text(json.dumps(pinned(data, base=folder)))
    return folder / "r.cdrf"


@pytest.mark.parametrize("kind", ["stl", "stl_ascii", "obj"])
def test_meshes_are_written_beside_the_file(kind, tmp_path):
    source = meshed(tmp_path / "a & b", kind, name="cu&be")
    before = {p: p.read_bytes() for p in source.parent.rglob("*") if p.is_file()}
    made = mjcf.convert(cdrf.read(source))
    for folder in (tmp_path / "out", source.parent):  # also into the folder it came from, whose files must stay as they were
        m, _ = compiled(made, folder)
        assert m.nmesh == 1 and m.geom("e.collision0").rbound[0] == pytest.approx(math.sqrt(0.01 ** 2 * 2 + 0.02 ** 2), rel=1e-5)
    assert all(p.read_bytes() == data for p, data in before.items())
    [asset] = made.assets
    assert asset == f"meshes/cu&be.{kind}" if kind != "stl_ascii" else asset.startswith("meshes/cu&be.") and asset.endswith(".stl")


def two_meshes(folder, second, name):
    """A text STL of 2 cm on the cap, and another mesh of 10 cm on the arm."""
    import trimesh
    source = meshed(folder, "stl_ascii", name="p")
    trimesh.creation.box((0.1, 0.1, 0.1)).export(folder / name, file_type=second)
    data = json.loads(source.read_text())
    data["space"]["files"][name] = "sha256:" + "0" * 64
    data["space"]["node_types"]["Arm"]["shapes"]["geometry"]["rod"] = {"mesh": {"file": name}}
    source.write_text(json.dumps(data))
    cdrf.update_files(source)
    source.write_text(json.dumps(pinned(json.loads(source.read_text()), base=folder)))
    return source


@pytest.mark.parametrize("second, name", [("stl", "meshes/p.binary.stl"), ("stl_ascii", "meshes/p.STL"), ("stl_ascii", "meshes/q.stl")])
def test_two_meshes_stay_two(second, name, tmp_path):
    made = mjcf.convert(cdrf.read(two_meshes(tmp_path, second, name)))
    m, _ = compiled(made, tmp_path / "out")
    assert len(made.assets) == 2 and [m.geom(g).rbound[0] for g in ("e.collision0", "a.collision0")] == pytest.approx([math.sqrt(6) * 0.01, math.sqrt(3) * 0.05], rel=1e-5)


def test_meshes_that_mujoco_cannot_build(tmp_path):
    square, triangle = "v 0 0 0\nv 1 0 0\nv 1 1 0\nv 0 1 0\nf 1 2 3\nf 1 3 4\n", "v 0 0 0\nv 1 0 0\nv 1 1 0\nf 1 2 3\n"

    def made(text, looks):
        source = meshed(tmp_path, "obj")
        (tmp_path / "meshes" / "cube.obj").write_text(text)
        data = edit(json.loads(source.read_text()), f"{TYPES}|Cap|mass", {"total": 1, "inertia": {"ixx": 1, "iyy": 1, "izz": 1}})
        data = edits(data, {f"{TYPES}|Cap|visual": {"shapes": {"box": {}}}, f"{TYPES}|Cap|collision": {}} if looks else {})
        source.write_text(json.dumps(data))
        cdrf.update_files(source)
        source.write_text(json.dumps(pinned(json.loads(source.read_text()), base=tmp_path)))
        return mjcf.convert(cdrf.read(source))
    assert compiled(made(square, True), tmp_path / "out")[0].nmesh == 1
    for text, looks, message in ((square, False, "flat"), (triangle, True, "3 points")):
        with pytest.raises(cdrf.ValidationError, match=message):
            made(text, looks)


def test_text_stl_is_told_from_binary():
    import trimesh
    box = trimesh.creation.box()
    text, binary = (box.export(file_type=k) for k in ("stl_ascii", "stl"))
    assert mjcf._is_ascii(text.encode()) and mjcf._is_ascii(b"\n " + text.encode())
    assert not mjcf._is_ascii(binary) and not mjcf._is_ascii(b"solid" + binary[5:])


def test_a_mesh_mujoco_cannot_read_or_collide(tmp_path):
    with pytest.raises(cdrf.ValidationError, match="MuJoCo reads meshes in STL, OBJ and MSH files"):
        mjcf.convert(cdrf.read(meshed(tmp_path, "ply")))
    made = mjcf.convert(cdrf.read(meshed(tmp_path, "stl", {"convex": "exact"})))
    assert "MuJoCo collides the mesh's hull" in notes(made, "nodes/e/collision/box", "emulated")
    with pytest.raises(cdrf.Unavailable, match="without a folder"):
        mjcf.convert(cdrf.read(json.loads((tmp_path / "r.cdrf").read_text())).robots["r"])


def test_solver_settings(tmp_path):
    data = edit(arm(), "space|solver", {"timestep": 0.001, "integrator": "rk4", "iterations": 20})
    m, _ = compiled(converted(data), tmp_path)
    assert (m.opt.timestep, m.opt.integrator, m.opt.iterations) == (0.001, mujoco.mjtIntegrator.mjINT_RK4, 20)
    for name, want in (("semi_implicit", mujoco.mjtIntegrator.mjINT_EULER), ("implicit", mujoco.mjtIntegrator.mjINT_IMPLICIT)):
        assert compiled(converted(edit(arm(), "space|solver", {"integrator": name})), tmp_path)[0].opt.integrator == want
    assert xml(converted(arm())).find("option") is None


# --- which robot, and the command ----------------------------------------------------------------------------------------
def test_which_robot():
    m = read(arm())
    assert mjcf.convert(m).xml == mjcf.convert(m.robots["r"]).xml
    with pytest.raises(ValueError, match="holds 2 robots"):
        mjcf.convert(read(edit(arm(), "robots|r2", arm()["robots"]["r"])))
    with pytest.raises(ValueError, match="only a space"):
        mjcf.convert(read({k: v for k, v in arm().items() if k != "robots"}))


@pytest.fixture
def write(tmp_path):
    def f(data, name="w.cdrf"):
        (tmp_path / name).write_text(json.dumps(pinned(data)))
        return str(tmp_path / name)
    return f


def test_the_command(write, tmp_path, capsys):
    out = tmp_path / "new" / "walker.xml"
    assert main(["convert", str(ROOT / "examples" / "walker.cdrf"), "--to", "mjcf", "-o", str(out)]) == 0
    assert out.read_bytes() == (REFERENCE / "walker.xml").read_bytes() and "reports 8 default, 14 dropped" in capsys.readouterr().out
    assert json.loads((tmp_path / "new" / "walker.xml.json").read_text())["target"] == "mjcf"
    assert main(["convert", write(arm()), "--to", "mjcf"]) == 0
    assert (tmp_path / "w.xml").is_file() and (tmp_path / "w.xml.json").is_file()


def test_the_command_refuses(write, tmp_path, capsys):
    out = str(tmp_path / "out.xml")

    def said(data, *more):
        assert main(["convert", write(data, "x.cdrf"), "--to", "mjcf", "-o", out, *more]) == 1
        return capsys.readouterr().err
    two = edit(arm(), "robots|r2", arm()["robots"]["r"])
    assert "only a space" in said({k: v for k, v in arm().items() if k != "robots"}) and "(dropped)" in said(arm(), "--strict")
    assert "name one with --robot (r, r2)" in said(two) and "holds no robot 'z'" in said(two, "--robot", "z")
    assert not (tmp_path / "out.xml").exists()
    for name, more in (("w.cdrf", "w.cdrf"), ("w.json", "w")):  # the output, or its sidecar, would be the file itself
        source = write(arm(), name)
        before = (tmp_path / name).read_bytes()
        assert main(["convert", source, "--to", "mjcf", "-o", str(tmp_path / more)]) == 1
        assert "is a file that the robot is read from" in capsys.readouterr().err and (tmp_path / name).read_bytes() == before
    assert main(["convert", write(two, "x.cdrf"), "--to", "mjcf", "-o", out, "--robot", "r2"]) == 0
    assert json.loads((tmp_path / "out.xml.json").read_text())["robot"] == "r2"
