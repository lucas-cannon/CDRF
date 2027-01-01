"""The frames schema: poses, anchors, and the layout of a robot at rest."""
import json
import math
import random
from types import SimpleNamespace

import cdrf
import pytest
from cdrf.core import matches
from cdrf.frames import Tf, rpy_matrix, rpy_of

from newform import EXAMPLE, ROOT, edit, pinned, problems, read, schema, using

FIXTURES = ROOT / "tests" / "fixtures"
REFERENCE = json.loads((FIXTURES / "reference" / "walker_layout.json").read_text())["robots"]
GOLDEN = json.loads((FIXTURES / "prototype_golden.json").read_text())
TOLERANCE = 1e-12  # metres, and entries of a rotation matrix
N, T, G = "robots|walker|nodes", "space|node_types", "robots|walker"


def walker(data=EXAMPLE, **options):
    return read(data, **options).robots["walker"]


def same(tf, other, tol=TOLERANCE):
    return tf.close(other if isinstance(other, Tf) else Tf(other["R"], tuple(other["p"])), tol)


def rooted(data, node):
    """A copy whose one-piece robot has `node` as its root."""
    for n, raw in data["robots"]["walker"]["nodes"].items():
        if "root" in raw.get("frames", {}):
            data = edit(data, f"{N}|{n}|frames|root")
    return edit(data, f"{N}|{node}|frames|root", True)


# --- the same poses as format 4.0 --------------------------------------------------------------------------------------
SCALED = edit(EXAMPLE, f"{G}|parameters|scale", 1.7)
for node, length in {"l0": 0.031, "l1": 0.077, "r0": 0.0125}.items():
    SCALED = edit(SCALED, f"{N}|{node}|features", {"length": length})


@pytest.mark.parametrize("name, data", [("as written", EXAMPLE), ("scaled", SCALED),
                                        ("from a foot", rooted(edit(EXAMPLE, f"{N}|torso|frames|anchor"), "f0"))])
def test_walker_lays_out_as_it_did_in_format_4(name, data):
    lay, want = cdrf.layout(walker(data)), REFERENCE[name]
    assert lay.roots == [want["base"]] and lay.order == want["order"] and lay.loops == []
    assert {n: e for n, (_, e) in lay.tree.items()} == want["tree"]
    assert set(lay.pose) == set(want["pose"])
    for n, pose in want["pose"].items():
        assert same(lay.pose[n], pose), n


def from4(path, root):
    """The graph and frames of a format 4.0 file in the new form, with one node marked as the root. Its `mate` is the child's end in the join's frame."""
    old = json.loads(path.read_text())
    (name, graph), = old["graphs"].items()
    space = old["space"] if "space" in old else json.loads((path.parent / graph["space"]["path"]).read_text())["space"]
    shared = graph.get("shared", {})
    features = lambda t: {f: {k: v for k, v in d.items() if k != "shared"} for f, d in t.get("features", {}).items()
                          if d["type"] != "anchor" and "default" in d}
    end = lambda e, side: {"port_type": [f"{e[side]}.{p}" for p in space["node_types"][e[side]]["ports"]
                                       if matches(e[f"{side}_port"], p)]}
    return {"cdrf": "5.0", "space": {
        "name": space["name"], "schemas": {"graph": {"version": "1.0"}, "frames": {"version": "1.0"}},
        "parameters": space.get("parameters", {}),
        "node_types": {i: {"features": features(t), "graph": {"ports": {p: {"type": f"{i}.{p}"} for p in t["ports"]}}, "frames": {"ports": t["ports"]}}
                       for i, t in space["node_types"].items()},
        "edge_types": {i: {"graph": {"ends": {s: end(e, s) for s in ("parent", "child")}},
                           **({"frames": {"ends": {"child": e["mate"]}}} if "mate" in e else {})}
                       for i, e in space["edge_types"].items()}},
        "robots": {name: {
            "parameters": graph.get("parameters", {}),
            "nodes": {i: {"type": n["type"], "features": {**n.get("features", {}), **shared.get(n["type"], {})},
                          **({"frames": {"root": True}} if i == root else {})}
                      for i, n in graph["nodes"].items()},
            "edges": {i: {"type": e["type"], "graph": {"ends": {s: {"node": e[s], "port": e[f"{s}_port"]} for s in ("parent", "child")}}}
                      for i, e in graph["edges"].items()}}}}


@pytest.mark.parametrize("name, file", [("chain", "chain.cdrf"), ("fourbar", "fourbar.cdrf"), ("palm", "palm/robot.cdrf")])
def test_the_prototypes_robots_lay_out_the_same(name, file):
    want = GOLDEN[name]
    (robot,) = read(from4(FIXTURES / file, want["order"][0])).robots.values()
    lay = cdrf.layout(robot)
    assert lay.order == want["order"] and lay.loops == [f"e{i}" for i in want["leftover"]]
    for n, node in want["nodes"].items():
        assert same(lay.pose[n], node["pose"]), n


# --- roots -------------------------------------------------------------------------------------------------------------
LEFT, RIGHT = {"xyz": [0.1, 0.2, 0.3], "rpy": [0, 0, math.pi / 2]}, {"xyz": [-1, 0, 0]}
FINGERS = edit(EXAMPLE, f"{G}|edges|e3")  # the right leg comes off, and stands on its own
FINGERS = edit(FINGERS, "space|constraints", [{"expr": "len(frames.roots()) == 2 and frames.depth() == 3 and frames.depth('r0') == 0"}])
FINGERS = edit(edit(FINGERS, f"{N}|torso|frames|anchor", LEFT), f"{N}|r0|frames", {"root": True, "anchor": RIGHT})


def test_a_robot_with_several_roots():
    lay = cdrf.layout(walker(FINGERS))
    assert lay.roots == ["torso", "r0"] and lay.order == ["torso", "l0", "l1", "f0", "r0", "f1"]
    assert lay.tree == {"l0": ("torso", "e0"), "l1": ("l0", "e1"), "f0": ("l1", "e2"), "f1": ("r0", "e4")}
    whole = cdrf.layout(walker())
    for n in ("torso", "l0", "l1", "f0"):
        assert same(lay.pose[n], cdrf.pose_tf({"rpy": LEFT["rpy"], "xyz": LEFT["xyz"]}) * whole.pose[n])
    assert same(lay.pose["l0"], Tf(rpy_matrix(0, math.pi / 2, math.pi / 2), (0.1, 0.23, 0.3))), "worked out by hand"
    assert lay.pose["r0"].p == (-1, 0, 0) and same(lay.pose["f1"], Tf(p=(-0.95, 0, 0)))


def test_the_marks_alone_say_where_each_piece_starts():
    def roots(data):
        return cdrf.layout(walker(edit(data, "space|constraints", []))).roots
    assert roots(edit(FINGERS, f"{N}|torso|frames|anchor")) == ["torso", "r0"], "in the order of nodes, anchored or not"
    assert roots(edit(edit(FINGERS, f"{N}|torso|frames|root", False), f"{N}|f0|frames", {"root": True})) == ["f0", "r0"], "an anchor makes no root"
    loose = edit(edit(FINGERS, f"{N}|torso|frames|anchor"), f"{N}|r0|frames|anchor")
    lay = cdrf.layout(walker(edit(loose, "space|constraints", [])))
    assert lay.roots == ["torso", "r0"] and all(same(lay.pose[n], Tf()) for n in lay.roots), "a loose piece starts at the origin"
    both = edit(EXAMPLE, f"{N}|f1|frames", {"anchor": RIGHT})
    assert roots(both) == ["torso"] and same(cdrf.layout(walker(both)).pose["f1"], cdrf.layout(walker()).pose["f1"])


@pytest.mark.parametrize("data, message", [
    (edit(EXAMPLE, f"{N}|torso|frames|root"), "/robots/walker: no root is marked in the piece of torso, l0, l1, f0, r0, …:"),
    (edit(EXAMPLE, f"{N}|torso|frames|root", False), "no root is marked in the piece of torso"),
    (edit(EXAMPLE, f"{N}|f0|frames", {"root": True}), "/robots/walker: torso, f0 are marked as roots, and are in one piece: a piece has one root"),
    (edit(FINGERS, f"{N}|r0|frames|root"), "no root is marked in the piece of r0, f1:"),
    (edit(edit(FINGERS, f"{N}|r0|frames|root"), f"{N}|l0|frames", {"root": True}), "no root is marked in the piece of r0, f1:"),
    (edit(edit(FINGERS, f"{N}|r0|frames|root"), f"{N}|l0|frames", {"root": True}), "torso, l0 are marked as roots"),
    (edit(EXAMPLE, f"{T}|Torso|frames|root", True), "Torso/frames: unknown entry 'root'"),
    (edit(EXAMPLE, f"{N}|torso|frames|root", 1), "expected bool"),
])
def test_every_piece_marks_one_root(data, message):
    assert message in problems(data)


def test_a_place_that_no_root_gives_is_said_to_be_missing():
    """An expression that reads the layout is worked out before the rule on roots."""
    data = edit(EXAMPLE, f"{T}|Knee|frames|ports|in", {})
    lost = edit(edit(data, f"{N}|torso|frames|root"), "space|constraints", [{"expr": "frames.position('f0')[2] < 0"}])
    assert "node 'f0' has no place: its piece of the robot marks no root" in problems(lost)


def test_a_robot_with_nothing_in_it():
    empty = edit(edit(edit(EXAMPLE, N, {}), f"{G}|edges", {}), f"{G}|components")
    empty = edit(empty, "space|constraints", [{"expr": "frames.depth() == 0 and frames.roots() == []"}])
    assert cdrf.layout(walker(empty)) == cdrf.Layout([], [], {}, [], {})


def test_an_anchor_on_a_type_holds_every_node_of_it():
    data = edit(EXAMPLE, f"{N}|torso|frames|anchor")
    data = edit(data, f"{T}|Torso|frames|anchor", {"xyz": [0, 0, "${scale}"]})
    assert walker(data).element("nodes", "torso").field("frames.anchor") == {"xyz": [0, 0, 1], "rpy": [0, 0, 0]}
    own = walker(edit(data, f"{N}|torso|frames|anchor", {"xyz": [2, 0, 0]}))
    assert own.element("nodes", "torso").field("frames.anchor")["xyz"] == [2, 0, 0], "a node's own comes before its type's"
    with pytest.raises(cdrf.Missing):
        own.element("nodes", "l0").field("frames.anchor")


# --- how a join sits ---------------------------------------------------------------------------------------------------
def test_neither_end_of_a_join_comes_first():
    """The same place, said from either end, or half from each."""
    tilt = 0.3
    ends = [{"lower": {"xyz": [0.01, 0, 0], "rpy": [0, tilt, 0]}},
            {"upper": {"xyz": [-0.01 * math.cos(tilt), 0, -0.01 * math.sin(tilt)], "rpy": [0, -tilt, 0]}},
            {"upper": {"xyz": [-0.01, 0, 0]}, "lower": {"rpy": [0, tilt, 0]}}]
    poses = [cdrf.layout(walker(edit(EXAMPLE, "space|edge_types|knee_knee|frames", {"ends": e}))).pose for e in ends]
    for pose in poses[1:]:
        assert all(same(pose[n], poses[0][n]) for n in pose)
    step = cdrf.layout(walker()).pose["l0"].inverse() * poses[0]["l1"]
    assert same(step, Tf(rpy_matrix(0, tilt, 0), (0.06, 0, 0)))


def test_every_join_holds_whichever_node_is_the_root():
    rng = random.Random(4)
    data = EXAMPLE
    for t, ports in (("Torso", ("slot0", "slot1")), ("Knee", ("in", "out")), ("Foot/Flat", ("in",)), ("Foot/Ball", ("in",))):
        for p in ports:
            data = edit(data, f"{T}|{t}|frames|ports|{p}", {k: [rng.uniform(-1, 1) for _ in range(3)] for k in ("xyz", "rpy")})
    data = edit(data, "space|edge_types|knee_foot|frames", {"ends": {"knee": {"rpy": [1, 2, 3]}, "foot": {"xyz": [1, 0, 0]}}})
    data = edit(data, f"{N}|torso|frames|anchor")
    want = cdrf.layout(walker(data)).pose
    for root in want:
        pose = cdrf.layout(walker(rooted(data, root))).pose
        assert same(pose[root], Tf())
        assert all(same(want[root] * pose[n], want[n]) for n in pose)


# --- what is refused ---------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("data, message", [
    (edit(EXAMPLE, f"{T}|Knee|frames|ports|out"), "/space/node_types/Knee: port 'out' has no pose in frames.ports"),
    (edit(EXAMPLE, f"{T}|Knee|frames"), "/space/node_types/Knee: port 'in' has no pose in frames.ports"),
    (edit(EXAMPLE, f"{T}|Knee|frames|ports|side", {}), "there is no port 'side'"),
    (edit(EXAMPLE, "space|edge_types|knee_knee|frames", {"ends": {"middle": {}}}), "there is no end 'middle'"),
    (edit(EXAMPLE, f"{T}|Knee|frames|ports|out|quat", [0, 0, 0, 1]), "Pose has no entry 'quat'"),
    (edit(EXAMPLE, f"{T}|Knee|frames|ports|out|xyz", [0, 0]), "expected a list of 3"),
    (edit(EXAMPLE, f"{N}|torso|frames|anchor|xyz", ["${scale}", 0, 0]), "only the data on the space's types holds expressions"),
    (edit(EXAMPLE, f"{N}|torso|frames|ports", {}), "is fixed by the type 'Torso'"),
    (edit(EXAMPLE, f"{G}|frames", {"layout": []}), "is worked out, so a file cannot set it"),
    (edit(EXAMPLE, f"{T}|Knee|frames|ports|out|xyz", ["${frames.depth()}", 0, 0]), "depends on itself"),
    (edit(EXAMPLE, f"{G}|edges|e1|graph|ends|lower"), "end 'lower' is not attached"),
    (edit(EXAMPLE, f"{G}|edges|e1|graph|ends|lower|node", "zz"), "there is no 'zz' in nodes"),
    (edit(EXAMPLE, "space|schemas|graph"), "schema 'frames' builds on 'graph', which the file does not name"),
])
def test_what_is_refused(data, message):
    assert message in problems(data)


def test_a_port_known_only_in_a_robot_has_a_pose_there():
    data = edit(EXAMPLE, f"{T}|Knee|frames|ports", {"in": {"xyz": ["${0 * len(graph.nodes())}", 0, 0]}})
    assert "/robots/walker/nodes/l0: port 'out' has no pose" in problems(data)
    data = edit(EXAMPLE, f"{T}|Knee|frames|ports|in", {"xyz": ["${0 * len(graph.nodes())}", 0, 0]})
    said = problems(edit(data, f"{T}|Unused", {"graph": {"ports": {"q": {"type": "q"}}}}))
    assert said == "/space/node_types/Unused: port 'q' has no pose in frames.ports", "a type that waits hides no other"


def test_a_pose_may_read_the_graph():
    data = edit(EXAMPLE, f"{T}|Knee|frames|ports|out|xyz", ["${0.01 * len(graph.nodes(['Knee']))}", 0, 0])
    assert walker(data).element("nodes", "l0").field("frames.ports")["out"]["xyz"] == [0.03, 0, 0]


# --- the functions -----------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("expr", [
    "[n.id for n in frames.roots()] == ['torso']",
    "frames.parent('torso') == None and frames.parent('f0').id == 'l1'",
    "[n.id for n in frames.children('torso')] == ['l0', 'r0'] and frames.children('f0') == []",
    "[n.id for n in frames.subtree('l0')] == ['l0', 'l1', 'f0'] and len(frames.subtree('torso')) == 6",
    "frames.depth() == 3 and frames.depth('r0') == 1 and frames.depth('torso') == 0",
    "sum([n.feature('length', default=0) for n in frames.subtree('l0')]) == 0.09",
    "max([frames.depth(n.id) for n in graph.nodes()]) == frames.depth()",
    "[n.id for n in graph.nodes() if not frames.children(n.id)] == ['f0', 'f1']",
    "abs(frames.position('f0')[2] + 0.09) < 1e-12",
    "abs(frames.position('f0', [0.01, 0, 0])[2] + 0.1) < 1e-12 and frames.position('torso', point=[1, 2, 3]) == [1, 2, 3]",
])
def test_functions(expr):
    assert problems(edit(EXAMPLE, "space|constraints", [{"expr": expr}])) == ""


@pytest.mark.parametrize("function", ["parent", "children", "subtree", "depth", "position"])
def test_a_function_refuses_a_node_there_is_not(function):
    assert "zz" in problems(edit(EXAMPLE, "space|constraints", [{"expr": f"frames.{function}('zz') == None"}]))


def test_a_loop_is_measured_along_the_tree():
    data = edit(from4(FIXTURES / "fourbar.cdrf", "g"), "space|constraints", [
        {"expr": "[n.id for n in frames.children('g')] == ['crank', 'rocker'] and frames.depth() == 2 and not graph.is_tree()"}])
    assert problems(data) == ""


# --- what other schemas build on ---------------------------------------------------------------------------------------
AIM = schema("aim", builds_on={"graph": "1.0", "frames": "1.0"}, on={"graph.node_types": {"along": "frames.Direction"}})


@pytest.mark.parametrize("along, message", [
    ([0, "${-1}", 0], ""), ([0.6, 0, 0.8], ""), ([1, 1, 0], "/space/node_types/Knee/aim/along: a direction has length 1, and this has 1.41"),
    ([0, 0, 0], "has length 1, and this has 0"), ([1, 0], "expected a list of 3"), ([1.000002, 0, 0], "has length 1")])
def test_a_direction_has_length_1(along, message):
    said = problems(edit(using(EXAMPLE, AIM), f"{T}|Knee|aim", {"along": along}), (AIM,))
    assert message in said and bool(said) == bool(message)


def test_a_schema_can_turn_a_join_even_one_with_no_pose_written():
    """What a joint's zero offset needs (`frames.Ends`): the change is in the layout once, and nobody writes it twice."""
    def turn(ends, x, at):
        by = x.field("offset.by", default=0)
        return {**ends, "leg": {"xyz": [0, 0, 0], "rpy": [0, 0, by]}} if by else None
    offset = schema("offset", code=SimpleNamespace(turn=turn), builds_on={"graph": "1.0", "frames": "1.0"}, changes={"frames.Ends": "turn"},
                    on={"graph.edge_types": {"by": "real"}})
    data = edit(edit(using(EXAMPLE, offset), "space|edge_types|torso_knee|offset", {"by": 0.5}), "space|edge_types|torso_knee|frames", {})
    was, now = cdrf.layout(walker()).pose, cdrf.layout(walker(data, extra=(offset,))).pose
    assert same(was["l0"].inverse() * now["l0"], Tf(rpy_matrix(0, 0, 0.5)))
    assert same(now["l0"].inverse() * now["f0"], was["l0"].inverse() * was["f0"])


def test_a_change_to_every_pose_is_not_made_again_to_the_layout():
    double = schema("double", code=SimpleNamespace(f=lambda v, x, at: {**v, "xyz": [2 * c for c in v["xyz"]]}),
                    builds_on={"graph": "1.0", "frames": "1.0"}, changes={"frames.Pose": "f"})
    was, now = cdrf.layout(walker()).pose, cdrf.layout(walker(using(EXAMPLE, double), extra=(double,))).pose
    assert all(same(now[n], Tf(was[n].R, tuple(2 * c for c in was[n].p))) for n in was)


# --- value checks (§14.3), and rotations -------------------------------------------------------------------------------
@pytest.mark.parametrize("star, message", [
    ("def f(v):\n    return []", ""), ("def f(v):\n    return ['a', 'b']", "at: a; b"), ("def f(v):\n    return True", "must return a list of strings"),
    ("def f(v):\n    return 1 / 0", "check odd.f failed")])
def test_a_value_types_check(star, message):
    odd = schema("odd", star, builds_on={"graph": "1.0"}, value_types={"V": {"is": "real", "check": "f"}}, on={"graph.node_types": {"at": "V"}})
    said = problems(edit(using(EXAMPLE, odd), f"{T}|Knee|odd", {"at": 1}), (odd,))
    assert message in said and bool(said) == bool(message)


def test_a_check_of_a_class_runs_on_every_value_and_again_after_a_change():
    span = schema("span", "def f(v):\n    return [] if v['lo'] <= v['hi'] else ['upside down']", builds_on={"graph": "1.0"},
                  value_types={"Span": {"class": {"lo": "real", "hi": {"type": "real", "default": 0}, "by": {"type": "real", "optional": True}},
                                        "check": "f"}},
                  on={"graph.node_types": {"all": "list<Span>"}})
    data = edit(using(EXAMPLE, span), f"{T}|Knee|span", {"all": [{"lo": -1}, {"lo": -2, "hi": "${length}"}]})
    assert problems(data, (span,)) == ""
    assert "/space/node_types/Knee/span/all/1: upside down" in problems(edit(data, f"{T}|Knee|span|all|1|lo", 2), (span,))

    def change(name, f):
        return schema(name, code=SimpleNamespace(f=f), builds_on={"graph": "1.0", "span": "1.0"}, changes={"span.Span": "f"})
    lift, flip = change("lift", lambda v, x, at: {**v, "hi": v["hi"] + 1}), change("flip", lambda v, x, at: {**v, "lo": 9})
    knee = read(using(data, lift), extra=(span, lift)).space.element("node_types", "Knee")
    assert knee.field("span.all")[0] == {"lo": -1, "hi": 1, "by": None}, "an optional entry left out may be handed back as None"
    assert "after the change by schema 'flip': upside down" in problems(using(data, flip), (span, flip))


def test_what_is_worked_out_is_not_changed():
    move = schema("move", code=SimpleNamespace(f=lambda v, x, at: {**v, "position": [9, 9, 9]}),
                  builds_on={"graph": "1.0", "frames": "1.0"}, changes={"frames.Placed": "f"})
    assert cdrf.layout(walker(using(EXAMPLE, move), extra=(move,))).pose == cdrf.layout(walker()).pose


def test_minus_zero_acts_as_the_zero_it_hashes_as():
    data = edit(EXAMPLE, "space|constraints", [{"on": {"node": ["Torso"]}, "expr": "atan2(frames.ports['slot0']['xyz'][1], -1) > 0"}])
    for zero in (0.0, -0.0, "${-0.0}"):
        assert problems(edit(data, f"{T}|Torso|frames|ports|slot0|xyz", [-1, zero, 0])) == ""


def test_names_a_definition_can_not_use():
    with pytest.raises(cdrf.SchemaError, match="'_f' is private"):
        schema("odd", "def _f(v):\n    return []", value_types={"V": {"is": "real", "check": "_f"}})
    with pytest.raises(cdrf.SchemaError, match="its Python has no function 'f'"):
        schema("odd", code=SimpleNamespace(), on={"robot": {"a": {"type": "real", "derive": "f"}}}).code


def test_a_check_needs_its_function():
    with pytest.raises(cdrf.SchemaError, match="has no function 'g'"):
        schema("odd", "def f(v):\n    return []", value_types={"V": {"is": "real", "check": "g"}})


def test_a_rotation_goes_to_rpy_and_back_at_any_pitch():
    rng = random.Random(1)
    near = [s * math.pi / 2 + d for s in (1, -1) for d in (0, 1e-13, 1e-9, -1e-7, 1e-4)]
    for pitch in near + [rng.uniform(-4, 4) for _ in range(50)]:
        R = rpy_matrix(rng.uniform(-4, 4), pitch, rng.uniform(-4, 4))
        assert Tf(rpy_matrix(*rpy_of(R))).close(Tf(R), 1e-14 * 10)


def test_the_example_names_its_own_hash():
    assert EXAMPLE["robots"] == pinned(EXAMPLE)["robots"]
