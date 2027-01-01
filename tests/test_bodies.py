"""The body schemas: shapes, visual, collision, mass, materials, contact and rigid_body."""
import hashlib
import json
import math

import cdrf
import numpy as np
import pytest
import trimesh
from cdrf import inertia as M
from cdrf.frames import Tf

from newform import EXAMPLE, ROOT, edit, pinned, problems, read, schema, using
from test_frames import from4

FIXTURES = ROOT / "tests" / "fixtures"
REFERENCE = json.loads((FIXTURES / "reference" / "bodies.json").read_text())["robots"]
RELATIVE = 1e-12  # of the largest entry: the masses, inertias, sizes and poses of format 4.0
BODIES = ("shapes", "visual", "collision", "mass", "materials", "contact", "rigid_body")
G, N, T = "robots|walker", "robots|walker|nodes", "space|node_types"
KNEE, FLAT, PLASTIC = f"{T}|Knee", f"{T}|Foot/Flat", "space|material_types|plastic"


def close(a, b, tol=RELATIVE):
    a, b = np.asarray(a, float), np.asarray(b, float)
    return a.shape == b.shape and np.abs(a - b).max() <= tol * max(np.abs(b).max(), 1e-300)


def solid(shape):
    """A shape's kind and what is said of it."""
    (kind, v), = ((k, v) for k, v in shape.items() if k != "pose" and v is not None)
    return kind, v


def size(shape):
    kind, v = solid(shape)
    return {"box": lambda: v["size"], "ellipsoid": lambda: v["radii"], "sphere": lambda: [v["radius"]],
            "mesh": lambda: v["scale"]}.get(kind, lambda: [v["radius"], v["length"]])()


def same_body(node, want):
    """Whether a node has the mass, and the shapes drawn and collided, that format 4.0 gave it."""
    inertial = node.field("rigid_body.inertial", default=None)
    if want is None:
        return inertial is None and node.field("shapes.geometry", default={}) == {}
    assert all(close(inertial[k], want["mass"][k]) for k in ("mass", "com")), node.id
    assert close(inertial["inertia"], want["mass"]["inertia"]), node.id
    geometry = node.field("shapes.geometry")
    for schema in ("collision", "visual"):
        there = node.field(f"{schema}.shapes", default={})
        assert len(there) == len(want[schema] or []), (node.id, schema)
        for name, w in zip(there, want[schema] or []):
            shape, tf = geometry[name], cdrf.pose_tf(geometry[name]["pose"])
            assert solid(shape)[0] == w["kind"] and close(size(shape), w["size"]) and tf.close(Tf(w["R"], tuple(w["p"])), 1e-12)
    return True


# --- the same bodies as format 4.0 -------------------------------------------------------------------------------------
SCALED = edit(edit(EXAMPLE, f"{G}|parameters|scale", 1.7), f"{G}|parameters|knee_radius", 0.0085)
for node, length in {"l0": 0.031, "l1": 0.077, "r0": 0.025}.items():
    SCALED = edit(SCALED, f"{N}|{node}|features", {"length": length})


@pytest.mark.parametrize("name, data", [("as written", EXAMPLE), ("scaled", SCALED)])
def test_walkers_bodies_are_those_of_format_4(name, data):
    nodes = read(data).robots["walker"].elements("nodes")
    assert {n.id for n in nodes} == set(REFERENCE[name])
    for n in nodes:
        want = REFERENCE[name][n.id]
        assert same_body(n, want)
        (surface,), (w,) = n.field("contact.surfaces").values(), want["collision"]
        assert {k: v for k, v in surface["friction"].items() if v is not None} == w["friction"]
        assert surface["restitution"] == w["restitution"]
        if want["visual"]:
            (look,) = n.field("visual.shapes").values()
            assert look["color"] == want["visual"][0]["color"]


def with_bodies(path, root):
    """A format 4.0 file in the new form, bodies included. Its shapes get the names c0, c1, … and v0, v1, …"""
    data, old = from4(path, root), json.loads(path.read_text())
    space = old["space"] if "space" in old else json.loads((path.parent / old["graphs"]["robot"]["space"]["path"]).read_text())["space"]
    data["space"]["schemas"].update({s: {"version": "1.0"} for s in BODIES})
    data["space"]["files"] = {f"meshes/{f.name}": "sha256:" + hashlib.sha256(f.read_bytes()).hexdigest()
                              for f in (path.parent / "meshes").glob("*")}
    for name, t in space["node_types"].items():
        body, new = t.get("body"), data["space"]["node_types"][name]
        if not body:
            continue
        geometry, new["rigid_body"] = {}, {}
        for schema, letter in (("collision", "c"), ("visual", "v")):
            for i, s in enumerate(body.get(schema, [])):
                shape = {k: v for k, v in s.items() if k not in ("frame", "density", "color")}
                if "mesh" in shape:
                    shape["mesh"] = {"file": shape["mesh"]["path"], "scale": body.get("scale", [1, 1, 1])}
                geometry[f"{letter}{i}"] = {"pose": s.get("frame", {}), **shape}
                new.setdefault(schema, {"shapes": {}})["shapes"][f"{letter}{i}"] = {"color": s["color"]} if "color" in s else {}
                if "density" in s:
                    new["rigid_body"]["density"] = s["density"]
        new["shapes"] = {"geometry": geometry}
        if "inertial" in body:
            i = body["inertial"]
            new["mass"] = {"total": i["mass"], "com": i.get("com", [0, 0, 0]), "inertia": i["inertia"]}
    return data


@pytest.mark.parametrize("name, file", [("chain", "chain.cdrf"), ("fourbar", "fourbar.cdrf"), ("palm", "palm/robot.cdrf")])
def test_the_prototypes_bodies_are_the_same(name, file):
    path = FIXTURES / file
    data = with_bodies(path, {"chain": "t", "fourbar": "g", "palm": "b"}[name])
    if name == "palm":
        palm = data["space"]["node_types"]["Palm"]  # 4.0's uniform-density scaling, written out
        palm["mass"] = {"total": "${0.05 * pow(s, 3)}", "com": ["${0.02 * s}", 0, 0],
                        "inertia": {k: "${%s * pow(s, 5)}" % v for k, v in palm["mass"]["inertia"].items()}}
        data["robots"]["robot"]["nodes"]["x"] = {"type": "Block", "frames": {"root": True}}
    (robot,) = read(data, base=path.parent).robots.values()
    assert all(same_body(n, REFERENCE[name][n.id]) for n in robot.elements("nodes"))


# --- shapes ------------------------------------------------------------------------------------------------------------
def shape(value):
    return edit(EXAMPLE, f"{KNEE}|shapes|geometry|link", value)


@pytest.mark.parametrize("value, want", [
    ({}, "and this has none"),
    ({"sphere": {"radius": 0.01}, "box": {"size": [1, 1, 1]}}, "this has box and sphere"),
    ({"sphere": {"radius": 0}}, "sphere.radius must be more than 0"),
    ({"box": {"size": [1, "${-length}", 1]}}, "box.size must be more than 0"),
    ({"capsule": {"radius": 0.01}}, "capsule/length: required, but missing"),
    ({"mesh": {"file": "meshes/none.stl"}}, "'meshes/none.stl' is not in the space's files table"),
    ({"cone": {"radius": 1}}, "Shape has no entry 'cone'"),
])
def test_a_shape_that_is_refused(value, want):
    assert want in problems(shape(value))


@pytest.mark.parametrize("schema", ["visual", "collision", "materials", "contact"])
def test_a_schema_names_only_shapes_the_part_has(schema):
    entry = {"material": "plastic"} if schema == "materials" else {}
    assert "there is no shape 'toe'" in problems(edit(EXAMPLE, f"{KNEE}|{schema}", {"shapes": {"toe": entry}}))


@pytest.mark.parametrize("schemas, blocks", [
    (("shapes",), {"shapes": {"geometry": {"a": {"sphere": {"radius": 1}}}}}),
    (("shapes", "visual"), {"shapes": {"geometry": {"a": {"sphere": {"radius": 1}}}}, "visual": {"shapes": {"a": {"color": [1, 0, 0, 1]}}}}),
    (("shapes", "collision"), {"shapes": {"geometry": {"a": {"sphere": {"radius": 1}}}}, "collision": {"shapes": {"a": {}}}}),
    (("mass",), {"mass": {"total": 0.2, "com": [0, 0, 1]}}),
    (("shapes", "materials"), {"shapes": {"geometry": {"a": {"sphere": {"radius": 1}}}}, "materials": {"shapes": {"a": {"material": "steel"}}}}),
])
def test_each_is_usable_with_no_more_than_it_builds_on(schemas, blocks):
    space = {"name": "t/one", "schemas": {s: {"version": "1.0"} for s in ("graph", "frames", *schemas)}, "node_types": {"A": blocks}}
    if "materials" in schemas:
        space["material_types"] = {"steel": {"materials": {"density": 7800}}}
    robot = {"nodes": {n: {"type": "A", "frames": {"root": True}} for n in "ab"}}
    r = read({"cdrf": "5.0", "space": space, "robots": {"r": robot}}).robots["r"]
    if "collision" in schemas:
        assert cdrf.collision_pairs(r) == [("a", "b")]
    if "mass" in schemas:
        assert r.element("nodes", "a").field("mass.total") == 0.2


# --- mass --------------------------------------------------------------------------------------------------------------
ROUND = {"ixx": 1, "iyy": 1, "izz": 1}


@pytest.mark.parametrize("inertia, fine", [
    (ROUND, True),
    ({"ixx": 1, "iyy": 1, "izz": 2}, True),             # a flat disc: the limit
    ({"ixx": 1, "iyy": 1, "izz": 2.00001}, True),       # and as a CAD program rounds it
    ({"ixx": 1, "iyy": 1, "izz": 2.1}, False),
    ({"ixx": 0, "iyy": 0, "izz": 0}, True),
    ({"ixx": 0, "iyy": 0, "izz": 0, "ixy": 1}, False),
    ({**ROUND, "ixy": 0.4}, True),                      # principal moments 0.6, 1, 1.4
    ({**ROUND, "ixy": 0.51}, False),                    # 0.49, 1, 1.51
    ({"ixx": 1.5, "iyy": 1.5, "izz": 1, "ixy": 0.6}, False),
    ({"ixx": 0, "iyy": 1, "izz": 1, "iyz": 0.003}, False),  # a slender rod, off its own axes
    ({"ixx": 1, "iyy": 1, "izz": 2.00008}, False),
    ({"ixx": 0, "iyy": 0, "izz": 0, "ixz": 1}, False),
    ({"ixx": 0, "iyy": 0, "izz": 0, "iyz": 1}, False),
    ({**ROUND, "ixz": 0.51}, False),
    ({**ROUND, "iyz": 0.51}, False),
    ({**ROUND, "ixy": 0.3, "ixz": 0.3, "iyz": 0.3}, False),  # only the three together are too much: 0.7, 0.7, 1.6
    ({**ROUND, "ixy": -0.6, "ixz": -0.6, "iyz": -0.6}, False),  # too much two ways at once, which a determinant alone misses
])
def test_an_inertia_some_real_body_has(inertia, fine):
    for size in (1, 1e-7):  # a small part is held to the same rule
        block = {"total": 1, "inertia": {k: v * size for k, v in inertia.items()}}
        assert ("no real body" not in problems(edit(EXAMPLE, f"{KNEE}|mass", block))) == fine
        i = np.array(M.tensor(**inertia))
        moments = np.linalg.eigvalsh(i)
        assert (moments[2] <= moments[0] + moments[1] + 2e-5) == fine


def test_a_mass_with_no_shape_and_a_point_mass():
    data = edit(EXAMPLE, FLAT, {"graph": {"ports": {"in": {"type": "foot_in"}}}, "frames": {"ports": {"in": {}}}, "mass": {"total": 0.3, "com": [0, 0, 1]},
                                "rigid_body": {}})
    foot = read(data).robots["walker"].element("nodes", "f0")
    assert foot.field("rigid_body.inertial") == {"mass": 0.3, "com": [0, 0, 1], "inertia": [[0, 0, 0]] * 3}


def test_a_stated_mass_comes_before_the_shapes():
    data = edit(EXAMPLE, f"{KNEE}|mass", {"total": {"$free": {"min": 0.01, "max": 1, "default": 0.5}}, "inertia": ROUND})
    data = edit(data, f"{N}|l0|mass", {"total": 0.25})
    r = read(data).robots["walker"]
    assert [r.element("nodes", n).field("rigid_body.inertial")["mass"] for n in ("l0", "l1")] == [0.25, 0.5]
    assert r.element("nodes", "l1").field("rigid_body.inertial")["inertia"] == M.tensor(1, 1, 1)


# --- a rigid body's mass from its shapes -------------------------------------------------------------------------------
def test_combined_shapes_use_the_parallel_axis_rule():
    data = edit(EXAMPLE, f"{FLAT}|shapes", {"geometry": {
        "a": {"pose": {"xyz": [0.1, 0, 0]}, "sphere": {"radius": 0.01}},
        "b": {"pose": {"xyz": [-0.1, 0, 0], "rpy": [0, math.pi / 2, 0]}, "cylinder": {"radius": 0.01, "length": 0.05}}}})
    data = edit(data, "space|material_types|lead", {"materials": {"density": 2000}})
    data = edit(edit(data, f"{FLAT}|collision", {"shapes": {"a": {}, "b": {}}}), f"{FLAT}|contact")
    data = edit(data, f"{FLAT}|materials", {"shapes": {"a": {"material": "plastic"}, "b": {"material": "lead"}}})
    got = read(data).robots["walker"].element("nodes", "f0").field("rigid_body.inertial")
    s = trimesh.creation.icosphere(6, 0.01)
    s.apply_translation([0.1, 0, 0])
    c = trimesh.creation.cylinder(0.01, 0.05, sections=512, transform=trimesh.transformations.compose_matrix(
        angles=[0, math.pi / 2, 0], translate=[-0.1, 0, 0]))
    s.density, c.density = 1000, 2000
    want = M.combine([M.MassProps(x.mass, tuple(x.center_mass), x.moment_inertia.tolist()) for x in (s, c)])
    assert close(got["mass"], want.mass, 2e-3) and close(got["com"], want.com, 2e-3) and close(got["inertia"], want.inertia, 2e-3)


def inertial(data, node="l0"):
    return read(data).robots["walker"].element("nodes", node).field("rigid_body.inertial")


def test_where_a_density_comes_from():
    plain, heavy = inertial(EXAMPLE), inertial(edit(EXAMPLE, f"{KNEE}|rigid_body|density", "${2000 + 0 * length}"))
    assert close(heavy["mass"], 2 * plain["mass"]) and close(heavy["inertia"], 2 * np.array(plain["inertia"]))
    bare = edit(edit(EXAMPLE, f"{KNEE}|materials"), f"{KNEE}|rigid_body|density", 1000)
    assert inertial(bare) == plain, "a density of its own needs no material"
    free = edit(EXAMPLE, f"{KNEE}|rigid_body|density", {"$free": {"min": 500, "max": 3000, "default": 1000}})
    free = edit(free, f"{N}|l0|rigid_body", {"density": 3000})
    assert close(inertial(free)["mass"], 3 * plain["mass"]) and inertial(free, "r0") == plain


def test_the_drawn_shapes_can_be_the_solid_ones():
    data = edit(EXAMPLE, f"{KNEE}|shapes|geometry|drawn", {"box": {"size": [0.1, 0.1, 0.1]}})
    data = edit(edit(data, f"{KNEE}|visual", {"shapes": {"drawn": {}}}), f"{KNEE}|rigid_body", {"density": 1000, "solid": "visual"})
    assert close(inertial(data)["mass"], 1.0)


@pytest.mark.parametrize("path, value, want", [
    (f"{PLASTIC}|materials", {}, "no density for shape 'link'"),
    (f"{KNEE}|materials", {}, "no density for shape 'link'"),
    (f"{KNEE}|collision", {}, "has no collision shape to work one out from"),
    (f"{PLASTIC}|materials|density", 0, "a rigid body has a mass of more than 0"),
    (f"{KNEE}|mass", {"total": 0}, "a rigid body has a mass of more than 0"),
    (f"{KNEE}|materials|shapes|link|material", "steel", "there is no 'steel' in material_types"),
    (f"{PLASTIC}|materials|density", -1, "outside 0"),
    (f"{KNEE}|rigid_body|inertial", {}, "is worked out, so a file cannot set it"),
])
def test_a_rigid_body_that_is_refused(path, value, want):
    assert want in problems(edit(EXAMPLE, path, value))


def test_a_part_that_is_not_said_to_be_rigid_needs_no_mass():
    data = edit(edit(EXAMPLE, f"{KNEE}|rigid_body"), f"{KNEE}|materials")
    assert problems(data) == ""
    assert read(data).robots["walker"].element("nodes", "l0").field("rigid_body.inertial", default=None) is None


@pytest.mark.parametrize("path, value, mass", [
    (f"{KNEE}|shapes|geometry|link", {"sphere": {"radius": "${0.001 * len(graph.nodes())}"}}, 1000 * 4 / 3 * math.pi * 0.006 ** 3),
    (f"{PLASTIC}|materials|density", "${1000 + len(graph.nodes()) * scale}", 1.003 * REFERENCE["as written"]["l0"]["mass"]["mass"]),
])
def test_a_mass_that_depends_on_the_robot_waits_for_one(path, value, mass):
    data = edit(edit(EXAMPLE, path, value), f"{G}|parameters|scale", 0.5)
    assert problems({k: v for k, v in data.items() if k != "robots"}) == ""
    assert close(inertial(data)["mass"], mass)


def test_a_material_has_the_robots_parameters():
    data = edit(edit(EXAMPLE, f"{PLASTIC}|materials|density", "${1000 * scale}"), f"{PLASTIC}|contact|surface|margin", "${0.1 * scale}")
    half = read(edit(data, f"{G}|parameters|scale", 0.5)).robots["walker"].element("nodes", "f0")
    assert close(half.field("rigid_body.inertial")["mass"], 0.00048) and half.field("contact.surfaces")["sole"]["margin"] == 0.05
    assert inertial(data, "f0")["mass"] == inertial(EXAMPLE, "f0")["mass"]
    wrong = edit(edit(EXAMPLE, f"{PLASTIC}|materials|density", "${1500 - 1000 * scale}"), f"{G}|parameters|scale", 2.0)
    assert "/space/material_types/plastic/materials/density: -500 is outside 0" in problems(wrong)
    held = edit(data, "space|constraints", [{"on": {"material": ["plastic"]}, "expr": "materials.density < 800"}])
    assert "/robots/walker: plastic breaks the constraint" in problems(held) and problems(edit(held, f"{G}|parameters|scale", 0.5)) == ""


# --- meshes ------------------------------------------------------------------------------------------------------------
def mesh_part(tmp_path, mesh, name="part.stl", **more):
    """The walker with a mesh for its knees: `more` goes in `rigid_body`, but for `scale`, `pose` and `convex`."""
    mesh.export(tmp_path / name)
    data = edit(EXAMPLE, "space|files", {name: "sha256:" + hashlib.sha256((tmp_path / name).read_bytes()).hexdigest()})
    data = edit(data, f"{KNEE}|shapes|geometry|link", {"mesh": {"file": name, **({"scale": more.pop("scale")} if "scale" in more else {})},
                                                       "pose": more.pop("pose", {})})
    data = edit(data, f"{KNEE}|collision|shapes|link", {"convex": more.pop("convex", "hull")})
    return edit(data, f"{KNEE}|rigid_body", more)


def bent():
    """An L of two boxes, closed and not convex."""
    v2 = [(0, 0), (3, 0), (3, 1), (1, 1), (1, 2), (0, 2)]
    v = [(x, y, z) for z in (0, 1) for x, y in v2]
    cap = [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 5)]
    f = [(a, c, b) for a, b, c in cap] + [(a + 6, b + 6, c + 6) for a, b, c in cap]
    f += [t for i in range(6) for j in [(i + 1) % 6] for t in ((i, j, j + 6), (i, j + 6, i + 6))]
    m = trimesh.Trimesh(v, f, process=False)
    assert m.is_watertight and math.isclose(m.volume, 4)
    m.apply_scale(0.01)
    return m


@pytest.mark.parametrize("more, volume", [
    ({}, 5e-6), ({"convex": "exact"}, 4e-6), ({"convex": "decompose"}, 4e-6), ({"solid": "visual"}, 4e-6),
    ({"convex": "exact", "scale": [2, 1, 3]}, 24e-6), ({"convex": "exact", "scale": [-1, 1, 1]}, 4e-6)])
def test_what_is_filled_in_a_mesh(tmp_path, more, volume):
    pose = {"xyz": [0.1, 0.2, 0.3], "rpy": [0.4, 0.5, 0.6]}
    got = read(mesh_part(tmp_path, bent(), density=1000, pose=pose, **more), base=tmp_path).robots["walker"].element("nodes", "l0")
    got = got.field("rigid_body.inertial")
    want = trimesh.load_mesh(tmp_path / "part.stl")
    want = want.convex_hull if volume == 5e-6 else want
    v = want.vertices * more.get("scale", [1, 1, 1])
    want = trimesh.Trimesh(v, want.faces if min(more.get("scale", [1])) > 0 else want.faces[:, ::-1], process=False)
    tf = cdrf.pose_tf(pose)
    want.apply_transform(np.vstack([np.column_stack([tf.R, tf.p]), [0, 0, 0, 1]]))
    want.density = 1000
    assert close(got["mass"], 1000 * volume, 1e-6)
    assert close(got["com"], want.center_mass, 1e-6) and close(got["inertia"], want.moment_inertia, 1e-5)


def test_a_mesh_with_no_inside(tmp_path):
    flat = trimesh.Trimesh([(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1)], [(0, 1, 2), (0, 1, 3)], process=False)
    opened = mesh_part(tmp_path, flat, convex="exact")
    assert "can't be filled ('link')" in problems(opened, base=tmp_path)
    assert problems(mesh_part(tmp_path, flat), base=tmp_path) == "", "its hull is closed"
    (tmp_path / "part.stl").write_bytes(b"solid x\nendsolid x\n")
    broken = edit(opened, "space|files|part.stl", "sha256:" + hashlib.sha256(b"solid x\nendsolid x\n").hexdigest())
    assert "can't be filled ('link')" in problems(broken, base=tmp_path)


def turned(mesh, faces):
    f = mesh.faces.copy()
    f[faces] = f[faces][:, ::-1]
    return trimesh.Trimesh(mesh.vertices, f, process=False)


def test_a_mesh_that_only_seems_to_have_an_inside(tmp_path):
    box = trimesh.creation.box(extents=[0.1, 0.2, 0.3])
    wrong = [turned(box, [i]) for i in range(12)] + [turned(box, slice(None)), trimesh.Trimesh(box.vertices, box.faces[1:], process=False)]
    for mesh in wrong:
        assert "can't be filled ('link')" in problems(mesh_part(tmp_path, mesh, density=1000, convex="exact"), base=tmp_path)
        assert close(read(mesh_part(tmp_path, mesh, density=1000), base=tmp_path).robots["walker"].element("nodes", "l0")
                     .field("rigid_body.inertial")["mass"], 6, 1e-6), "its hull is right either way"


@pytest.mark.parametrize("convex", ["hull", "exact"])
@pytest.mark.parametrize("corner", ["{v}//{n}", "{v}/{n}", "{v}/{n}/{n}"])
def test_an_obj_with_a_corner_for_each_side(tmp_path, corner, convex):
    """A mesh worked out by hand, not by the library that reads it: a stretched, mirrored and turned box."""
    v = [(x, y, z) for x in (0, 1) for y in (0, 1) for z in (0, 1)]
    quads = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    text = ["mtllib part.mtl", "usemtl paint", *("v %d %d %d" % p for p in v)]
    text += [f"vn {n[0]} {n[1]} {n[2]}" for n in ((-1, 0, 0), (1, 0, 0), (0, -1, 0), (0, 1, 0), (0, 0, -1), (0, 0, 1))]
    text += [f"vt 0.{n} 0.5" for n in range(1, 7)]
    text += ["f " + " ".join(corner.format(v=i + 1, n=n + 1) for i in q) for n, q in enumerate(quads)]
    pose, scale = {"xyz": [0.1, 0.2, 0.3], "rpy": [0.4, 0.5, 0.6]}, [-0.1, 0.2, 0.3]
    data = mesh_part(tmp_path, trimesh.creation.box(), "part.obj", density=1000, convex=convex, pose=pose, scale=scale)
    (tmp_path / "part.obj").write_text("\n".join(text) + "\n")
    data = edit(data, "space|files|part.obj", "sha256:" + hashlib.sha256((tmp_path / "part.obj").read_bytes()).hexdigest())
    got = read(data, base=tmp_path).robots["walker"].element("nodes", "l0").field("rigid_body.inertial")
    box = M.primitive("box", {"size": [0.1, 0.2, 0.3]}, 1000)
    want = M.transformed(M.MassProps(box.mass, (-0.05, 0.1, 0.15), box.inertia), cdrf.pose_tf(pose))
    assert close(got["mass"], 6, 1e-9) and close(got["com"], want.com, 1e-9) and close(got["inertia"], want.inertia, 1e-9)


def test_a_mesh_is_not_squashed_flat(tmp_path):
    assert "a mesh's scale is not 0" in problems(mesh_part(tmp_path, bent(), scale=[1, 0, 1], density=1000), base=tmp_path)


def test_a_size_beyond_all_numbers_is_reported():
    assert "got inf" in problems(shape({"sphere": {"radius": 1e103}})) or "got nan" in problems(shape({"sphere": {"radius": 1e103}}))


def test_a_mesh_read_without_its_folder(tmp_path):
    data = pinned(mesh_part(tmp_path, bent()), base=tmp_path)
    model = cdrf.read(data)
    assert any("without a folder" in n for n in model.notes)
    with pytest.raises(cdrf.Unavailable, match="needs the file part.stl"):
        model.robots["walker"].element("nodes", "l0").field("rigid_body.inertial")
    assert cdrf.needs_robot(model, ["rigid_body.inertial"]) == []


# --- contact -----------------------------------------------------------------------------------------------------------
def test_a_shapes_own_surface_comes_before_its_materials():
    data = edit(EXAMPLE, f"{PLASTIC}|contact|surface", {"friction": {"static": 1, "dynamic": 1, "rolling": 0.1}, "stiffness": "${1000 * scale}"})
    data = edit(data, f"{FLAT}|contact|shapes|sole", {"friction": {"dynamic": 0.5}, "margin": 0.001})
    r = read(data).robots["walker"]
    sole, link = (r.element("nodes", n).field("contact.surfaces")[s] for n, s in (("f0", "sole"), ("l0", "link")))
    assert sole == {"friction": {"static": None, "dynamic": 0.5, "torsional": None, "rolling": None}, "restitution": None,
                    "stiffness": 1000, "damping": None, "margin": 0.001}, "friction is taken whole, the rest one by one"
    assert link["friction"]["rolling"] == 0.1 and link["margin"] is None
    bare = edit(edit(EXAMPLE, f"{FLAT}|materials"), f"{FLAT}|rigid_body|density", 1000)
    assert read(bare).robots["walker"].element("nodes", "f0").field("contact.surfaces")["sole"]["friction"]["static"] == 1.5
    assert "outside 0" in problems(edit(EXAMPLE, f"{PLASTIC}|contact|surface|restitution", "${1 + 1}"))


# --- collision ---------------------------------------------------------------------------------------------------------
def pairs(data):
    return {frozenset(p) for p in cdrf.collision_pairs(read(data).robots["walker"])}


ALL = {frozenset((a, b)) for i, a in enumerate(EXAMPLE["robots"]["walker"]["nodes"]) for b in list(EXAMPLE["robots"]["walker"]["nodes"])[:i]}
JOINED = {frozenset(e) for e in (("torso", "l0"), ("l0", "l1"), ("l1", "f0"), ("torso", "r0"), ("r0", "f1"))}


def test_what_is_checked_against_what():
    assert pairs(EXAMPLE) == ALL - JOINED
    assert pairs(edit(EXAMPLE, "space|edge_types|knee_knee|collision", {"collide": True})) == ALL - JOINED | {frozenset(("l0", "l1"))}
    no_shape = edit(edit(EXAMPLE, f"{FLAT}|collision", {}), f"{FLAT}|mass", {"total": 1})
    assert pairs(no_shape) == {p for p in ALL - JOINED if "f0" not in p}
    knees = edit(EXAMPLE, "space|collision", {"exclude": [{"node_types": [["Knee"], ["Knee", "Foot/Ball"]]}]})
    assert ALL - JOINED - pairs(knees) == {frozenset(p) for p in (("l0", "r0"), ("l1", "r0"), ("l0", "f1"), ("l1", "f1"))}


def test_a_robots_own_pairs():
    """Two feet of one type, and only one of them is let off: what a pair of types can't say (from modular-robot)."""
    own = edit(EXAMPLE, f"{G}|collision", {"exclude": [{"nodes": ["torso", "f0"]}, {"nodes": ["r0", "l0"]}]})
    assert ALL - JOINED - pairs(own) == {frozenset(("torso", "f0")), frozenset(("l0", "r0"))}
    assert cdrf.space_hash(own["space"]) == cdrf.space_hash(EXAMPLE["space"])
    # any set of pairs to check can be stated, by leaving out the others, and read back
    for wanted in (set(), {frozenset(("f0", "f1"))}, ALL - JOINED - {frozenset(("l1", "f1"))}):
        left_out = [{"nodes": sorted(p)} for p in sorted(ALL - JOINED - wanted, key=sorted)]
        assert pairs(edit(EXAMPLE, f"{G}|collision", {"exclude": left_out})) == wanted


@pytest.mark.parametrize("pair, want", [(["l0", "l0"], "an entry is listed twice"), (["l0", "x"], "there is no 'x' in nodes"),
                                        (["l0"], "expected a list of 2")])
def test_a_pair_that_is_refused(pair, want):
    assert want in problems(edit(EXAMPLE, f"{G}|collision", {"exclude": [{"nodes": pair}]}))


def grouped(knee_in, foot_in, **groups):
    data = edit(EXAMPLE, "space|collision", {"groups": {n: {"collides_with": g} for n, g in groups.items()}})
    data = edit(data, f"{KNEE}|collision|shapes|link|group", knee_in)
    return edit(data, f"{FLAT}|collision|shapes|sole|group", foot_in)


def test_groups():
    foot, knee_foot = frozenset(("torso", "f0")), frozenset(("l0", "f0"))
    apart = pairs(grouped("knee", "foot", knee=["world"], foot=["world"]))
    assert knee_foot not in apart and foot in apart, "a shape in no group collides with everything"
    assert frozenset(("l0", "r0")) not in apart, "a group collides with itself only if it says so"
    assert frozenset(("l0", "r0")) in pairs(grouped("knee", "foot", knee=["knee"], foot=[]))
    for one_way in ({"knee": ["foot"], "foot": []}, {"knee": [], "foot": ["knee"]}):
        assert knee_foot in pairs(grouped("knee", "foot", **one_way))
    assert "group 'legs', which is not one of the space's" in problems(grouped("legs", "foot", foot=[]))
    assert "collides with 'legs', which is not a group" in problems(grouped("foot", "foot", foot=["legs"]))
    for name in ("world", "default"):
        assert f"cannot be called '{name}'" in problems(grouped("foot", "foot", foot=[], **{name: []}))


def test_a_robots_own_pointer_to_a_material():
    floor = schema("floor", star="""
def soft(x):
    return ["floor %s" % x.element("material_types", x.field("floor.of")["material"]).field("materials.density")]
""", builds_on={"graph": "1.0", "materials": "1.0"}, value_types={"Of": {"class": {"material": "ref<materials.material_types>"}}},
                   on={"robot": {"of": {"type": "Of", "optional": True}}}, rules=[{"on": "robot", "check": "soft"}])
    data = edit(edit(EXAMPLE, f"{PLASTIC}|materials|density", "${1000 * scale}"), f"{G}|parameters|scale", 0.5)
    data = using(edit(data, f"{G}|floor", {"of": {"material": "plastic"}}), floor, beside=True)
    assert "floor 500" in problems(data, (floor,))


# --- files -------------------------------------------------------------------------------------------------------------
def test_a_texture_is_a_listed_file():
    assert "'a.png' is not in the space's files table" in problems(edit(EXAMPLE, f"{KNEE}|visual|shapes|link|texture", "a.png"))
