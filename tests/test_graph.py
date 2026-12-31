"""The graph and components schemas, on the walker in the new form."""
import cdrf
import pytest

from newform import ROOT, WALKER, edit, problems, read

E = "graphs|walker|edges"
N = "graphs|walker|nodes"
RELATION = edit(edit(WALKER, "space|hyperedge_types", {"pair": {"graph": {"roles": {
    "left": {"edge": ["torso_knee"]}, "body": {"node": ["Torso"]}}}}}),
    "graphs|walker|hyperedges", {"p": {"type": "pair", "graph": {"members": {"left": {"edge": "e0"}, "body": {"node": "torso"}}}}})


def test_the_walkers_graph_loads():
    r = cdrf.read(ROOT / "examples" / "walker5.cdrf").robots["walker"]
    assert {n.id: n.type.id for n in r.elements("nodes")} == {
        "torso": "Torso", "l0": "Knee", "l1": "Knee", "f0": "Foot/Flat", "r0": "Knee", "f1": "Foot/Ball"}
    assert r.element("edges", "e2").field("graph.ends") == {"knee": {"node": "l1", "port": "out"}, "foot": {"node": "f0", "port": "in"}}
    assert r.element("edges", "e2").type.field("graph.ends")["foot"] == {"port_type": ["foot_in"]}
    assert r.element("nodes", "torso").field("graph.ports") == {"slot0": {"type": "slot"}, "slot1": {"type": "slot"}}


def test_the_ends_of_a_join_have_no_order():
    data = edit(WALKER, f"{E}|e1|graph|ends", {"lower": {"node": "l1", "port": "in"}, "upper": {"node": "l0", "port": "out"}})
    assert read(data).robots["walker"].element("edges", "e1").field("graph.ends")["upper"] == {"node": "l0", "port": "out"}


@pytest.mark.parametrize("data, message", [
    (edit(WALKER, f"{E}|e3|graph|ends|torso|port", "slot0"), "/graphs/walker: port torso.slot0 is used twice: by e0 and e3"),
    (edit(WALKER, f"{E}|e2|graph|ends|foot|node", "r0"), "end 'foot' takes port type foot_in, and r0.in is of type 'knee_in'"),
    (edit(WALKER, f"{E}|e2|graph|ends|knee|port", "side"), "there is no port 'side' on 'l1' (there is in, out)"),
    (edit(WALKER, f"{E}|e2|graph|ends|knee|port", "in"), "end 'knee' takes port type knee_out, and l1.in is of type 'knee_in'"),
    (edit(WALKER, f"{E}|e1|graph|ends|lower"), "end 'lower' is not attached"),
    (edit(WALKER, f"{E}|e1|graph|ends|middle", {"node": "l0", "port": "in"}), "there is no end 'middle'"),
    (edit(WALKER, f"{E}|e1|graph"), "ends: required, but missing"),
    (edit(WALKER, f"{E}|e2|graph|ends|foot|node", "f9"), "there is no 'f9' in nodes"),
    (edit(WALKER, "space|edge_types|knee_knee|graph|ends|upper"), "an edge type has two ends, and this has 1"),
    (edit(WALKER, "space|edge_types|knee_knee|graph|ends|upper|port_type", ["elbow"]),
     "/space: edge type 'knee_knee': end 'upper' takes port type 'elbow', and no port has it"),
    (edit(WALKER, "space|edge_types|knee_knee|graph|ends|upper|port_type", "knee_out"), "expected a list"),
    (edit(WALKER, "space|edge_types|knee_knee|graph|ends|upper|port_type", []), "end 'upper' takes no port type"),
    (edit(WALKER, "space|edge_types|knee_knee|graph|ends|upper|port_type", ["knee_out", "knee_out"]), "listed twice"),
    (edit(WALKER, "space|edge_types|knee_knee|graph|ends|upper|node", ["Knee"]), "End has no entry 'node'"),
    (edit(WALKER, "space|node_types|Foot/Flat|graph|ports|in", {}), "/space/node_types/Foot~1Flat/graph/ports/in/type: required, but missing"),
    (edit(WALKER, f"{N}|l1|features|length", 0.011), "/graphs/walker/nodes/l1: breaks the constraint a knee is longer"),
    (edit(WALKER, f"{E}|e4"), "breaks the constraint the walker is one piece"),
    (edit(RELATION, "graphs|walker|hyperedges|p|graph|members|left", {"node": "l0"}), "role 'left' takes one edge"),
    (edit(RELATION, "graphs|walker|hyperedges|p|graph|members|left", {"edge": "e1"}), "role 'left' takes torso_knee, and 'e1' is a knee_knee"),
    (edit(RELATION, "graphs|walker|hyperedges|p|graph|members|body"), "role 'body' has no member"),
    (edit(RELATION, "space|hyperedge_types|pair|graph|roles|left", {}), "role 'left' must say either 'node' or 'edge'"),
])
def test_what_is_refused(data, message):
    assert message in problems(data)


@pytest.mark.parametrize("type", ["knee_in", "${'knee_in' if len(graph.nodes()) == 6 else 'other'}"])
def test_a_port_is_held_to_its_type_even_one_that_reads_the_robot(type):
    data = edit(WALKER, "space|node_types|Knee|graph|ports|in|type", type)
    assert problems(data) == ""
    said = problems(edit(data, f"{E}|e1|graph|ends|lower|port", "out"))
    assert "/graphs/walker/edges/e1: end 'lower' takes port type knee_in, and l1.out is of type 'knee_out'" in said
    assert "/graphs/walker: port l1.out is used twice: by e1 and e2" in said


def test_a_port_type_that_reads_the_joins_goes_round_in_a_circle():
    data = edit(WALKER, "space|node_types|Knee|graph|ports|in|type", "${'knee_in' if graph.is_tree() else 'other'}")
    assert "its value depends on itself" in problems(data)


def test_a_feature_can_pick_a_ports_type():
    data = edit(WALKER, "space|node_types|Knee|graph|ports|in|type", "${'knee_in' if length > 0.045 else 'short_in'}")
    assert "end 'lower' takes port type knee_in, and l1.in is of type 'short_in'" in problems(data)
    assert problems(edit(data, f"{N}|l1|features|length", 0.05)) == ""


def test_a_relation_has_members_that_play_its_roles():
    p = read(RELATION).robots["walker"].element("hyperedges", "p")
    assert p.field("graph.members") == {"left": {"node": None, "edge": "e0"}, "body": {"node": "torso", "edge": None}}


def test_an_expression_reads_through_an_end():
    from newform import schema, using
    s = schema("reach", builds_on={"graph": "1.0"}, on={"graph.edge_types": {"far": "real"}, "graph.hyperedge_types": {"far": "real"}})
    data = using(edit(RELATION, "space|edge_types|knee_knee|reach", {"far": "${upper.length + lower.length}"}), s)
    m = read(data, (s,))
    assert m.robots["walker"].element("edges", "e1").field("reach.far") == pytest.approx(0.09)
    with pytest.raises(cdrf.NeedsRobot, match="known only in a robot"):
        m.space.element("edge_types", "knee_knee").field("reach.far")
    assert cdrf.needs_robot(m, ["reach.far", "graph.ends"]) == ["edge_types knee_knee: reach.far"]
    assert "has no feature 'width'" in problems(edit(data, "space|edge_types|knee_knee|reach|far", "${upper.width}"), (s,))
    clash = edit(data, "space|edge_types|knee_knee|features", {"upper": {"type": "real", "default": 1}})
    assert "end 'upper' is already a feature" in problems(clash, (s,))


@pytest.mark.parametrize("expr, holds", [
    ("len(graph.nodes()) == 6", True), ("len(graph.nodes(['Knee'])) == 3", True), ("len(graph.nodes(['re:Foot/.*', 'Knee'])) == 5", True),
    ("sum([n.feature('length') for n in graph.nodes(['Knee'])]) < 0.1", False), ("len(graph.edges(['knee_foot'])) == 2", True),
    ("[n.id for n in graph.neighbors('torso')] == ['l0', 'r0']", True), ("graph.is_connected()", True), ("len(graph.hyperedges()) == 0", True),
    ("max([n.feature('length', default=0) for n in graph.nodes()]) == 0.05", True),
])
def test_functions_of_the_graph_in_a_constraint(expr, holds):
    said = problems(edit(WALKER, "space|constraints", [{"expr": expr}]))
    assert (said == "") if holds else "breaks the constraint" in said


def test_functions_of_a_loop_and_of_pieces():
    def said(data, expr):
        return problems(edit(data, "space|constraints", [{"expr": expr}]))
    pieces = edit(WALKER, f"{E}|e3")
    assert said(pieces, "not graph.is_connected() and not graph.is_tree()") == ""
    looped = edit(WALKER, "space|node_types|Foot/Flat|graph|ports|up", {"type": "foot_in"})
    looped = edit(edit(looped, f"{E}|e4|graph|ends|foot", {"node": "f0", "port": "up"}), f"{N}|f1")
    looped = edit(looped, "graphs|walker|components")
    assert said(looped, "graph.is_connected() and not graph.is_tree()") == ""
    empty = edit(edit(edit(WALKER, "graphs|walker|nodes", {}), "graphs|walker|edges", {}), "graphs|walker|components")
    assert said(empty, "not graph.is_connected() and not graph.is_tree()") == ""
    assert "matches no node_types" in said(WALKER, "len(graph.nodes(['Elbow'])) == 0")


def test_components_name_groups_of_parts():
    r = cdrf.read(WALKER).robots["walker"]
    assert r.field("components.parts")["right_leg"] == [{"node": "r0"}, {"node": "f1"}]
    legs = "graphs|walker|components|parts|left_leg"
    assert "there is no 'l9' in nodes" in problems(edit(WALKER, legs, [{"node": "l9"}]))
    assert "listed twice" in problems(edit(WALKER, legs, [{"node": "l0"}, {"node": "l0"}]))
    assert "unknown entry 'components'" in problems(edit(WALKER, "schemas"))
    assert problems(edit(WALKER, legs, [])) == ""
