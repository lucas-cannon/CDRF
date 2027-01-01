"""Cases that once gave a wrong value, passed a bad file or raised something else than a `ValidationError`."""
import json
from types import SimpleNamespace

import pytest

import cdrf
from newform import BOARDS, EXAMPLE, NO_GRAPH, WALKER, edit, pinned, problems, read, schema, using

K, N = "space|node_types|Knee", "robots|walker|nodes"


def on_knees(name="s", star=None, code=None, builds_on=None, **definition):
    return schema(name, star, code, builds_on={"graph": "1.0", **(builds_on or {})}, **definition)


# --- values ------------------------------------------------------------------------------------------------------
def test_a_types_pointer_to_an_instance_is_checked_in_each_robot():
    s = on_knees(on={"graph.node_types": {"buddy": {"type": "ref<graph.nodes>"}}})
    data = edit(using(WALKER, s), f"{K}|s", {"buddy": "nope"})
    assert "there is no 'nope' in nodes" in problems(data, (s,))
    robot = read(edit(data, f"{K}|s|buddy", "torso"), (s,)).robots["walker"]
    assert robot.element("nodes", "l0").field("s.buddy") == "torso"


def test_a_types_item_is_checked_against_the_items_an_instance_sets():
    s = on_knees(on={"graph.node_types": {"holes": {"type": "map<real>", "names": "hole", "settable": True}, "main": "item<hole>"}})
    data = edit(using(WALKER, s), f"{K}|s", {"holes": {"a": 1}, "main": "a"})
    assert problems(data, (s,)) == ""
    assert "there is no hole 'a' (there is b)" in problems(edit(data, f"{N}|l0|s", {"holes": {"b": 1}}), (s,))


PORTS, LOWER = f"{K}|graph|ports", "robots|walker|edges|e1|graph|ends|lower"


@pytest.mark.parametrize("data", [WALKER, EXAMPLE], ids=["graph", "example"])
def test_a_wrong_join_is_refused(data):
    said = problems(edit(data, f"{LOWER}|port", "out"))
    assert "/robots/walker/edges/e1: end 'lower' takes port type knee_in, and l1.out is of type 'knee_out'" in said
    assert "/robots/walker: port l1.out is used twice: by e1 and e2" in said


@pytest.mark.parametrize("data", [WALKER, EXAMPLE], ids=["graph", "example"])
@pytest.mark.parametrize("type", ["${str(graph.is_tree())}", "${str(len(graph.nodes()))}"])
def test_a_ports_type_cannot_read_the_robot(data, type):
    """It once could, and then no join at that port was checked."""
    data = edit(data, f"{PORTS}|in|type", type)
    for data in data, edit(data, f"{LOWER}|port", "out"):
        assert "/space/node_types/Knee/graph/ports/in/type: expected a plain value, not an expression" in problems(data)


HOLES = on_knees("holes", "def pegs(x):\n    return len([n for n in x.robot().elements('nodes') if n.field('holes.peg', default=None)])",
                 functions=["pegs"], value_types={"Peg": {"class": {"node": "ref<graph.nodes>", "hole": "item<hole@node>"}}},
                 on={"graph.node_types": {"holes": {"type": "map<real>", "names": "hole", "default": {}}},
                     "graph.nodes": {"peg": {"type": "Peg", "optional": True}}})
PEGGED = edit(edit(using(WALKER, HOLES), f"{K}|holes", {"holes": {"a": 1}}), f"{N}|torso|holes", {"peg": {"node": "l0", "hole": "a"}})


@pytest.mark.parametrize("size, value", [("${float(len(graph.nodes()))}", 6), ("${float(holes.pegs())}", 1)], ids=["robot", "names"])
def test_items_are_known_by_name_before_their_values(size, value):
    """Their values may wait for a robot, or read what points at the items."""
    data = edit(PEGGED, f"{K}|holes|holes|a", size)
    assert read(data, (HOLES,)).robots["walker"].element("nodes", "l0").field("holes.holes") == {"a": value}
    assert "there is no hole 'b' on 'l0' (there is a)" in problems(edit(data, f"{N}|torso|holes|peg|hole", "b"), (HOLES,))


def test_what_still_needs_a_robot_inside_one_is_refused():
    """A value read from the space's own types never gets a robot, so what depends on it would never be checked."""
    data = edit(PEGGED, f"{K}|holes|holes|a", "${float(len(graph.nodes()))}")
    ask, on = "x.space().element('node_types', 'Knee').field('holes.holes')", {"holes": "1.0"}
    rule = on_knees("r", f"def f(x):\n    return [] if {ask} else []", builds_on=on, rules=[{"on": "robot", "check": "f"}])
    assert "/robots/walker: rule r.f could not be checked" in problems(using(data, rule), (HOLES, rule))
    count = on_knees("c", "def f(x):\n    return len(%s)" % ask, builds_on=on, functions=["f"], on={"graph.node_types": {"n": "integer"}})
    data, both = using(data, count), (HOLES, count)
    assert "/space/node_types/Knee/c/n: could not be worked out" in problems(edit(data, f"{K}|c", {"n": "${c.f()}"}), both)
    assert "/space/constraints/0/expr: could not be worked out" in problems(edit(data, "space|constraints", [{"expr": "c.f() == 2"}]), both)


@pytest.mark.parametrize("types, holes, message", [
    (["Knee"], ["a"], ""), (["re:Knee"], ["re:[ab]"], ""), ("Knee", ["a"], "expected a list"),
    (["Elbow"], ["a"], "pattern 'Elbow' matches no node_types"), (["Knee"], ["re:x."], "pattern 're:x.' matches no hole"),
    (["Knee", "Torso"], ["a"], "no hole of 'Torso' matches"),
])
def test_patterns_over_the_items_of_the_types_beside_them(types, holes, message):
    """The items' values wait for a robot; the patterns are checked without one. No standard schema has such a field since
    an edge type's ends take port types."""
    data = edit(PEGGED, f"{K}|holes|holes|a", "${float(len(graph.nodes()))}")
    s = on_knees("drill", builds_on={"holes": "1.0"}, value_types={"Bit": {"class": {
        "node": "select<graph.node_types>", "hole": "select<holes.hole@node>"}}}, on={"space": {"bit": "Bit"}})
    said = problems(edit(using(data, s), "space|drill", {"bit": {"node": types, "hole": holes}}), (HOLES, s))
    assert message in said and bool(said) == bool(message)


SPOTS = on_knees("spots", value_types={"Spot": {"class": {"x": {"type": "real", "max": 5}, "y": {"type": "real", "optional": True}}}},
                 on={"graph.node_types": {"tip": "Spot"}})


def mover(name, f):
    return on_knees(name, code=SimpleNamespace(move=f), builds_on={"spots": "1.0"}, changes={"spots.Spot": "move"})


def in_place(v, x, at):
    v["x"] += 100
    return v


def test_a_change_in_place_is_seen_and_a_value_read_is_a_copy():
    data = edit(using(WALKER, SPOTS), f"{K}|spots", {"tip": {"x": 1}})
    a = mover("a", in_place)
    assert "after the change by schema 'a': 101 is outside" in problems(using(data, a), (SPOTS, a))
    m = read(data, (SPOTS,))
    m.space.element("node_types", "Knee").field("spots.tip")["x"] = 4
    assert m.space.element("node_types", "Knee").field("spots.tip")["x"] == 1


def test_a_missing_value_inside_a_schemas_python_is_a_failure():
    a = mover("a", lambda v, x, at: {"x": x.feature("nothing")})
    data = using(edit(using(WALKER, SPOTS), f"{K}|spots", {"tip": {"x": 1}}), a)
    assert "a.move failed" in problems(data, (SPOTS, a))


def test_two_schemas_may_change_different_parts_of_one_value():
    base = on_knees("base", value_types={"In": {"class": {"x": "real"}}, "Out": {"class": {"i": "In", "z": "real"}}},
                    on={"graph.node_types": {"o": "Out"}})
    a = on_knees("a", code=SimpleNamespace(f=lambda v, x, at: {"x": 7}), builds_on={"base": "1.0"}, changes={"base.In": "f"})
    b = on_knees("b", code=SimpleNamespace(f=lambda v, x, at: {**v, "z": 9}), builds_on={"base": "1.0"}, changes={"base.Out": "f"})
    c = on_knees("c", code=SimpleNamespace(f=lambda v, x, at: {**v, "i": {"x": 8}}), builds_on={"base": "1.0"}, changes={"base.Out": "f"})
    data = edit(using(WALKER, base), f"{K}|base", {"o": {"i": {"x": 1}, "z": 1}})
    robot = read(using(data, a, b), (base, a, b)).robots["walker"]
    assert robot.element("nodes", "l0").field("base.o") == {"i": {"x": 7}, "z": 9}
    assert "both change this value" in problems(using(data, a, c), (base, a, c))


def test_a_pointer_may_be_declared_after_what_is_beside_it():
    s = on_knees(value_types={"At": {"class": {"port": "item<graph.port@node>", "node": "ref<graph.nodes>"}}}, on={"robot": {"at": "At"}})
    data = edit(using(WALKER, s), "robots|walker|s", {"at": {"port": "in", "node": "l0"}})
    assert list(read(data, (s,)).robots["walker"].field("s.at")) == ["port", "node"]


@pytest.mark.parametrize("a, b, expr", [(3, 3.0, "len(range(n)) == 3"), (3.0, 3, "len(range(n)) == 3")])
def test_one_hash_one_meaning_for_numbers(a, b, expr):
    data = [edit(edit(NO_GRAPH, "space|parameters", {"n": {"type": "integer", "default": n}}), "space|constraints", [{"expr": expr}])
            for n in (a, b)]
    assert len({cdrf.space_hash(d["space"], (BOARDS,)) for d in data}) == 1
    assert [problems(d, (BOARDS,)) for d in data] == ["", ""]


def test_one_hash_one_meaning_for_the_order_of_types():
    data = edit(WALKER, "space|hyperedge_types", {"stand": {"graph": {"roles": {"foot": {"node": ["re:Foot/.*"]}}}}})
    data = edit(data, "robots|walker|hyperedges", {"s": {"type": "stand", "graph": {"members": {"foot": {"node": "f0"}}}}})
    data = edit(data, "space|constraints", [{"on": {"hyperedge": ["stand"]}, "expr": "graph.roles['foot']['node'][0] == 'Foot/Ball'"}])
    turned = edit(data, "space|node_types", dict(reversed(data["space"]["node_types"].items())))
    assert pinned(data)["robots"] == pinned(turned)["robots"]
    assert problems(data) == problems(turned) == ""


@pytest.mark.parametrize("data", [
    edit(edit(NO_GRAPH, "space|board_types|Mcu|features|label", {"type": "string", "default": "a"}), "robots|r|boards|m0|features", {"label": "${volts}"}),
    edit(edit(NO_GRAPH, "space|parameters", {"p": {"type": "string", "default": "a"}}), "robots|r|parameters", {"p": "${1 + 1}"}),
    edit(NO_GRAPH, "space|parameters", {"p": {"type": "string", "default": "${1 + 1}"}}),
])
def test_features_and_parameters_are_plain_values(data):
    assert "expected a plain value, not an expression" in problems(data, (BOARDS,))


# --- definitions -------------------------------------------------------------------------------------------------
STAR = "def f(x):\n    return []\n"


@pytest.mark.parametrize("s, message", [
    (on_knees(star=STAR, rules=[{"on": "graph.nodez", "check": "f"}]), "a rule on 'nodez'"),
    (schema("s", kinds={"node": {"types": "chip_types"}}), "kind 'node' is already declared"),
    (on_knees(on={"graph.node_types": {"a": {"type": "map<real>", "names": "hole"}, "b": {"type": "map<real>", "names": "hole"}}}),
     "another field already names the holes"),
    (schema("s", 'def f(x):\n    return [n.id for n in x.elements("nodes")]\n', rules=[{"on": "robot", "check": "f"}]), "reads 'nodes'"),
])
def test_a_definition_that_does_not_fit_is_refused(s, message):
    assert message in problems(using(WALKER, s), (s,))


@pytest.mark.parametrize("definition", [
    {"on": []}, {"rules": [{}]}, {"rules": {}}, {"starlark": 5}, {"value_types": {"T": {"class": 5}}}, {"value_types": {"T": 5}},
    {"builds_on": []}, {"kinds": 5}, {"kinds": {"k": {"types": 5}}}, {"functions": [5]}, {"changes": []}, {"on": {"robot": 5}},
    {"on": {"robot": {"f": 5}}}, {"on": {"robot": {"f": {"type": 5}}}}, {"on": {"robot": {"f": {"type": "real", "min": "1"}}}},
    {"on": {"robot": {"f": {"type": "real", "optional": "no"}}}}, {"value_types": {"T": {"is": "T"}}},
    {"value_types": {"T": {"class": {"a": "T"}}}}, {"value_types": {"T": {"class": {"a": {"type": "list<T>", "default": [{}]}}}}},
])
def test_a_malformed_definition_is_a_schema_error(definition, tmp_path):
    raw = {"schema": "s", "version": "1.0", **definition}
    with pytest.raises(cdrf.SchemaError):
        cdrf.Schema(raw)
    (tmp_path / "s.json").write_text(json.dumps(raw))
    data = {"cdrf": "5.0", "space": {"name": "t", "schemas": {"s": {"version": "1.0", "file": "s.json"}}, "files": {"s.json": "sha256:" + "0" * 64}}}
    (tmp_path / "f.cdrf").write_text(json.dumps(data))
    cdrf.update_files(tmp_path / "f.cdrf")
    assert cdrf.check(tmp_path / "f.cdrf")


@pytest.mark.parametrize("star", ['def f(x):\n    return getattr(x, "field")("graph.ports")\n', "def f(x):\n    g = x.field\n    return []\n"])
def test_what_starlark_reads_is_written_out(star):
    with pytest.raises(cdrf.SchemaError, match="write out what is read"):
        schema("s", star, rules=[{"on": "robot", "check": "f"}])


# --- broken files ------------------------------------------------------------------------------------------------
ODD = [None, 5, True, "zz", [], [1], {}, {"a": 1}, 10**400, float("nan"), "\ud800", "a\0", "${", "${1}"]


def paths(v, at=()):
    yield at
    for k, x in (v.items() if isinstance(v, dict) else enumerate(v) if isinstance(v, list) else ()):
        yield from paths(x, (*at, k))


def test_whatever_is_put_anywhere_a_file_is_read_or_refused():
    count = 0
    for path in [p for p in paths(WALKER) if p and p[0] != "meta"][::4]:
        for odd in ODD:
            cdrf.check(edit(WALKER, "|".join(map(str, path)), odd))
            count += 1
    assert count > 500


@pytest.mark.parametrize("path, value, message", [
    ("space|parameters", 5, "expected an object"), ("space|constraints", 5, "expected a list"),
    ("space|constraints", [{"expr": "False", "description": 5}], "expected text"),
    ("schemas|components|optional", "false", "'optional' is true or false"), ("space|node_types|Knee|graph", "zz", "expected an object"),
    ("space|parameters|scale|unit", 5, "expected text"), ("space|parameters|scale|default", 10**400, "at most 2^53 - 1"),
])
def test_wrong_shapes(path, value, message):
    assert message in problems(edit(WALKER, path, value))


def test_nothing_stands_beside_free():
    s = on_knees(on={"graph.node_types": {"r": "real"}})
    for odd in ({"$free": {"default": 2}, "max": 3}, {"$free": 5}, {"$free": [{}]}):
        assert "and nothing beside it" in problems(edit(using(WALKER, s), f"{K}|s", {"r": odd}), (s,))


def test_text_that_is_not_one_file():
    text = json.dumps(WALKER)
    assert "given twice" in cdrf.check(text.replace('"f1": {', '"f0": {', 1))[0]
    assert "nested too deeply" in cdrf.check('{"cdrf": ' + "[" * 5000 + "]" * 5000 + "}")[0]


def test_a_file_that_is_not_utf8(tmp_path):
    (tmp_path / "f.cdrf").write_bytes(b'{"cdrf": "\xff"}')
    assert "not UTF-8" in cdrf.check(tmp_path / "f.cdrf")[0]


def test_a_file_of_robots_with_a_broken_space_reference():
    for space in ("x", {"path": ["a"]}, None):
        assert "must name the same one by 'path'" in cdrf.check({"cdrf": "5.0", "robots": {"r": {"space": space}}})[0]


def test_a_very_long_chain_of_values_is_a_problem():
    many = on_knees("m", on={"graph.node_types": {f"f{i}": {"type": "real", "default": 0} for i in range(400)}})
    block = {f"f{i}": f"${{m.f{i + 1} + 1}}" for i in range(399)}
    assert "too long a chain" in problems(edit(using(WALKER, many), f"{K}|m", block), (many,))


def test_a_class_may_have_no_entries():
    s = on_knees(value_types={"Mark": {"class": {}}}, on={"graph.node_types": {"marks": "map<Mark>"}})
    assert problems(edit(using(WALKER, s), f"{K}|s", {"marks": {"a": {}}}), (s,)) == ""
