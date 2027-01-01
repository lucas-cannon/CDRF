"""The schema mechanism: definitions, versions, sets, Starlark rules, and changes to other schemas' values."""
import importlib.metadata
import json
import re
from types import SimpleNamespace

import pytest

import cdrf
from newform import NO_GRAPH, ROOT, WALKER, edit, problems, read, schema, using

N = "robots|walker|nodes"
KNEE = "space|node_types|Knee"

# --- a Starlark rule that reads a whole robot -----------------------------------------------------------------------
CENSUS = schema("census", builds_on={"graph": "1.0", "components": "1.0"}, on={"graph.node_types": {"cost": {"type": "real", "default": 1}},
                                                                             "robot": {"budget": "real"}},
                rules=[{"on": "robot", "check": "adds_up"}], star='''
load("graph", "neighbors")

def adds_up(x):
    """Reads features, parameters, fields of three schemas, types, ports and joins, over the whole robot."""
    knees = x.elements("nodes", types=["Knee"])
    length = sum([k.feature("length") for k in knees])
    cost = sum([n.field("census.cost", default=0) for n in x.elements("nodes")])
    taken = sum([len(e.field("graph.ends")) for e in x.elements("edges")])
    there = sum([len(n.type().field("graph.ports")) for n in x.elements("nodes")])
    legs = sorted(x.field("components.parts", default={}))
    first = x.element("nodes", x.field("components.parts")["left_leg"][0]["node"])
    around = [n.id for n in neighbors(x, first.id)]
    said = "%s in %s: knees %d, length %s, scale %s, ports %d of %d, legs %s, %s joins %s" % (
        x.id, x.space().id, len(knees), length, x.parameter("scale"), taken, there, legs, first.id, around)
    return [said] if cost > x.field("census.budget") else []
''')
COUNTED = edit(edit(using(WALKER, CENSUS), f"{KNEE}|census", {"cost": "${100 * length}"}), "robots|walker|census", {"budget": 14})
COUNTED = edit(edit(COUNTED, "space|schemas|components", {"version": "1.0", "optional": True}), "schemas")


def test_a_starlark_rule_reads_a_whole_robot():
    assert problems(COUNTED, (CENSUS,)) == ""
    assert problems(edit(COUNTED, "robots|walker|census|budget", 13), (CENSUS,)) == (
        "/robots/walker: walker in examples/walker: knees 3, length 0.14, scale 1.0, ports 10 of 10, "
        "legs [\"left_leg\", \"right_leg\"], l0 joins [\"torso\", \"l1\"]")


def rule(body, on="graph.nodes", **definition):
    return schema("r", builds_on={"graph": "1.0"}, rules=[{"on": on, "check": "f"}], star=f"def f(x):\n    {body}\n",
                  on={"graph.nodes": {"seen": {"type": "bool", "default": True}}}, **definition)


def test_a_rule_runs_where_its_schema_says_something():
    s = rule('return ["no"]')
    assert problems(using(WALKER, s), (s,)) == ""
    assert problems(edit(using(WALKER, s), f"{N}|l0|r", {}), (s,)) == "/robots/walker/nodes/l0: no"


@pytest.mark.parametrize("body, message", [
    ("return 1 / 0", "rule r.f failed"), ("return True", "must return a list of strings"), ("pass", "must return a list of strings"),
    ('return [x.field("graph.colour")]', "has no field 'colour'"), ('return [x.feature("width")]', "has no feature 'width'"),
    ('return x.elements("nodes")', "only a robot and the space hold elements"),
])
def test_a_broken_rule_says_so(body, message):
    s = rule(body)
    assert message in problems(edit(using(WALKER, s), f"{N}|l0|r", {}), (s,))


@pytest.mark.parametrize("star, message", [
    ('def f(x):\n    return x.field("mass.com")', "reads 'mass.com', which it does not build on"),
    ("def f(x):\n    return x.field(x.id)", "must be written out as a string"),
    ('load("mass", "g")\ndef f(x):\n    return []', "loads 'mass', which it does not build on"),
    ("def g(x):\n    return []", "has no function 'f'"),
    ("def f(x)", "s.star"),
])
def test_starlark_reads_only_what_its_schema_builds_on(star, message):
    with pytest.raises(cdrf.SchemaError, match=message.replace("(", r"\(")):
        schema("s", star=star, rules=[{"on": "robot", "check": "f"}])


def test_what_needs_a_robot_waits_for_one():
    s = schema("r", builds_on={"graph": "1.0"}, on={"graph.node_types": {"most": {"type": "integer", "default": 2}}},
               rules=[{"on": "graph.node_types", "check": "f"}], star='''
def f(x):
    n = len(x.robot().elements("nodes", types=[x.id]))
    return [] if n <= x.field("r.most") else ["%d of %s" % (n, x.id)]
''')
    data = edit(using(WALKER, s), f"{KNEE}|r", {})
    assert problems({k: v for k, v in data.items() if k not in ("robots",)}, (s,)) == ""
    assert "/robots/walker/nodes/l0: 3 of Knee" in problems(data, (s,))


# --- a schema that changes another's values -------------------------------------------------------------------------
SPOTS = schema("spots", builds_on={"graph": "1.0"}, value_types={"Spot": {"class": {"x": "real", "y": {"type": "real", "default": 0}}}},
               on={"graph.node_types": {"tip": "Spot", "marks": {"type": "map<item<graph.port>,Spot>", "default": {}}}})


def shifter(name, code, **more):
    return schema(name, code=SimpleNamespace(move=code), builds_on={"graph": "1.0", "spots": "1.0"}, changes={"spots.Spot": "move"},
                  on={"graph.node_types": {"by": {"type": "real", "settable": True}}}, **more)


def move(spot, x, where):
    by = x.field(f"{x._s.name}.by", default=0)
    return {**spot, "x": spot["x"] + by} if by else None


SHIFT = shifter("shift", move)
SPOTTED = edit(using(WALKER, SPOTS, SHIFT), f"{KNEE}|spots", {"tip": {"x": "${length}"}, "marks": {"out": {"x": 1}}})
SPOTTED = edit(SPOTTED, f"{KNEE}|shift", {"by": 10})


def test_a_schema_changes_another_schemas_value():
    m = read(SPOTTED, (SPOTS, SHIFT))
    l1 = m.robots["walker"].element("nodes", "l1")
    assert l1.field("spots.tip") == {"x": pytest.approx(10.04), "y": 0}, "the changed value is the one everybody reads"
    assert l1.field("spots.marks") == {"out": {"x": 11, "y": 0}}, "the type is changed wherever it is used"
    assert m.space.element("node_types", "Knee").field("spots.tip")["x"] == pytest.approx(10.05)
    own = read(edit(SPOTTED, f"{N}|l1|shift", {"by": 1}), (SPOTS, SHIFT)).robots["walker"]
    assert [own.element("nodes", n).field("spots.tip")["x"] for n in ("l0", "l1")] == pytest.approx([10.05, 1.04])


def test_an_expression_reads_the_changed_value():
    data = edit(SPOTTED, "space|constraints", [{"on": {"node": ["Knee"]}, "expr": "spots.tip['x'] > 10"}])
    assert problems(data, (SPOTS, SHIFT)) == ""


def test_two_schemas_changing_one_value_is_refused():
    other = shifter("nudge", move)
    data = using(SPOTTED, other)
    assert problems(data, (SPOTS, SHIFT, other)) == "", "nudge changes nothing yet"
    said = problems(edit(data, f"{KNEE}|nudge", {"by": 1}), (SPOTS, SHIFT, other))
    assert "/space/node_types/Knee/spots/tip: schemas 'shift' and 'nudge' both change this value" in said


@pytest.mark.parametrize("code, message", [
    (lambda v, x, where: {"x": "far"}, "after the change by schema 'shift': expected real"),
    (lambda v, x, where: {"x": x.field("spots.tip")["x"]}, "depends on itself"),
])
def test_a_change_gives_a_value_of_the_type_and_does_not_read_itself(code, message):
    assert message in problems(SPOTTED, (SPOTS, shifter("shift", code)))


def test_a_schema_that_changes_values_is_required_and_builds_on_them():
    assert "changes other schemas' values, so it cannot be optional" in problems(using(SPOTTED, SHIFT, optional=True), (SPOTS, SHIFT))
    assert "the Python that computes its changes is not installed" in problems(SPOTTED, (SPOTS, shifter("shift", None).__class__(SHIFT.raw)))
    with pytest.raises(cdrf.SchemaError, match="does not build on 'spots'"):
        schema("shift", builds_on={"graph": "1.0"}, changes={"spots.Spot": "move"})
    with pytest.raises(cdrf.SchemaError, match="which is its own"):
        schema("shift", value_types={"T": {"is": "real"}}, changes={"T": "move"})


# --- derived values --------------------------------------------------------------------------------------------------
def derived(code):
    return schema("sums", code=code, builds_on={"graph": "1.0"}, on={"graph.node_types": {"ports": {"type": "integer", "derive": "count"}}})


def test_python_works_out_a_derived_value():
    s = derived(SimpleNamespace(count=lambda x: len(x.field("graph.ports"))))
    m = read(using(WALKER, s), (s,))
    assert m.robots["walker"].element("nodes", "l0").field("sums.ports") == 2
    assert "is worked out, so a file cannot set it" in problems(edit(using(WALKER, s), f"{KNEE}|sums", {"ports": 1}), (s,))


def test_a_schemas_python_is_found_among_installed_packages_by_the_schemas_name(monkeypatch):
    code = SimpleNamespace(count=lambda x: 7)
    monkeypatch.setattr(importlib.metadata, "entry_points", lambda group: [
        SimpleNamespace(name="sums", load=lambda: code)] if group == "cdrf.schemas" else [])
    s = derived(None)
    assert read(using(WALKER, s), (s,)).space.element("node_types", "Knee").field("sums.ports") == 7


def test_a_value_whose_python_is_missing_is_unavailable_and_the_rest_reads():
    s = derived(None)
    knee = read(using(WALKER, s), (s,)).space.element("node_types", "Knee")
    with pytest.raises(cdrf.Unavailable, match="installed Python is missing"):
        knee.field("sums.ports")
    assert len(knee.field("graph.ports")) == 2


def test_python_reads_only_what_its_schema_builds_on():
    s = derived(SimpleNamespace(count=lambda x: x.field("components.parts")))
    with pytest.raises(ValueError, match="reads 'components', which it does not build on"):
        read(using(WALKER, s), (s,))


# --- sets -------------------------------------------------------------------------------------------------------------
PRICE = schema("price", builds_on={"graph": "1.0"}, on={"graph.node_types": {"each": {"type": "real", "default": 1}}})
SIZE = schema("size", builds_on={"graph": "1.0"}, on={"graph.node_types": {"big": "real", "small": {"type": "real", "default": 0}}})
PRICED = using(using(WALKER, SIZE), PRICE, optional=True)
PRICED = edit(edit(PRICED, f"{KNEE}|price", {"each": 3}), f"{KNEE}|size", {"big": "${price.each * 2}", "small": 1})


def test_a_file_is_read_against_a_set_and_what_a_value_needs_is_tracked_per_value():
    knee = read(PRICED, (PRICE, SIZE)).space.element("node_types", "Knee")
    assert knee.field("size.big") == 6
    m = read(PRICED, (PRICE, SIZE), schemas=["graph", "size"])
    knee = m.robots["walker"].element("nodes", "l0")
    assert knee.field("size.small") == 1
    for name in ("size.big", "price.each"):
        with pytest.raises(cdrf.Unavailable, match="schema 'price', which is not in the set"):
            knee.field(name)
    assert any("'price' 1.0 is optional and is not read" in n for n in m.notes)
    assert m.space_hash == read(PRICED, (PRICE, SIZE)).space_hash


def test_a_set_includes_every_required_schema():
    assert "schema 'size' 1.0 is required, but it is not in the set" in problems(PRICED, (PRICE, SIZE), schemas=["graph"])


def test_a_constraint_outside_the_set_is_noted_not_failed():
    data = edit(PRICED, "space|constraints", [{"on": {"node": ["Knee"]}, "expr": "price.each > 5"}])
    assert "breaks the constraint" in problems(data, (PRICE, SIZE))
    m = read(data, (PRICE, SIZE), schemas=["graph", "size"])
    assert any("constraints/0 was not checked" in n and "'price'" in n for n in m.notes)


# --- how schemas fit together ----------------------------------------------------------------------------------------
def test_unknown_schemas():
    assert "schema 'glow' 1.0 is required, but there is no definition of it here" in problems(edit(WALKER, "space|schemas|glow", {"version": "1.0"}))
    data = edit(edit(WALKER, "space|schemas|glow", {"version": "1.0", "optional": True}), f"{KNEE}|glow", {"any": ["thing"]})
    assert problems(data) == ""
    on_glow = schema("glare", builds_on={"glow": "1.0"})
    notes = cdrf.read(using(data, on_glow, optional=True), extra=(on_glow,)).notes
    assert any("'glare' 1.0 is optional and is not read: it builds on 'glow', which is not read" in n for n in notes)


@pytest.mark.parametrize("version, message", [
    ("1.3", "the definition here is 1.0"), ("2.0", "the definition here is 1.0"), ("1", "a version is written major.minor")])
def test_versions(version, message):
    assert message in problems(edit(WALKER, "space|schemas|graph|version", version))


def test_a_newer_minor_reads_an_older_file():
    newer = schema("price", version="1.2", builds_on={"graph": "1.0"}, on={"graph.node_types": {
        "each": {"type": "real", "default": 1}, "tax": {"type": "real", "default": 0}}})
    m = read(PRICED, (newer, SIZE))
    assert m.space.element("node_types", "Knee").field("price.tax") == 0
    assert m.space_hash == read(PRICED, (PRICE, SIZE)).space_hash


def test_two_major_versions_in_one_file():
    two = schema("price", version="2.0", builds_on={"graph": "1.0"})
    assert "two major versions of schema 'price'" in problems(using(PRICED, two, beside=True), (PRICE, SIZE))
    needs2 = schema("tax", builds_on={"price": "2.0"})
    assert "it names 1.0, and 'tax' builds on 2.0" in problems(using(PRICED, needs2), (PRICE, SIZE, needs2))


def test_how_schemas_may_be_named():
    a, b = schema("a", builds_on={"b": "1.0"}), schema("b", builds_on={"a": "1.0"})
    assert "in a loop: a -> b -> a" in problems(using(WALKER, a, b), (a, b))
    assert "'a' builds on 'b', which the file does not name" in problems(using(WALKER, a), (a,))
    assert "cannot put data on 'node_types' inside it" in problems(using(WALKER, PRICE, beside=True), (PRICE,))
    assert "declares kinds of element, so it cannot be optional" in problems(edit(WALKER, "space|schemas|graph|optional", True))
    c = schema("c", builds_on={"components": "1.0"})
    assert "is in the space but builds on 'components', which is only beside it" in problems(using(WALKER, c), (c,))
    again = schema("more", kinds={"node": {"types": "node_types"}})
    assert "section 'node_types' is already taken" in problems(using(WALKER, again), (again,))


@pytest.mark.parametrize("definition, message", [
    ({"on": {"graph.node_types": {}}}, "does not build on 'graph'"), ({"colour": 1}, "unknown entry 'colour'"),
    ({"on": {"robot": {"x": {"type": "real", "defualt": 1}}}}, "unknown entry 'defualt'"),
    ({"on": {"robot": {"x": {"unit": "m"}}}}, "needs a type"), ({"on": {"robot": {"x": "real or text"}}}, "cannot read the type"),
    ({"on": {"robot": {"x": {"type": "real", "default": 1, "optional": True}}}}, "not also optional"),
    ({"value_types": {"T": {}}}, "needs either 'class' or 'is'"), ({"rules": [{"on": "robot", "check": "f"}]}, "has no 'starlark' file"),
])
def test_a_definition_is_checked(definition, message):
    with pytest.raises(cdrf.SchemaError, match=message):
        schema("s", **definition)


@pytest.mark.parametrize("on, message", [
    ({"robot": {"x": "Blob"}}, "no value type 's.Blob'"), ({"robot": {"x": "ref<graph.things>"}}, "declares no section 'things'"),
    ({"robot": {"x": "item<graph.plug>"}}, "names no items 'plug'"), ({"graph.things": {"x": "real"}}, "'graph' does not declare"),
    ({"graph.nodes": {"x": {"type": "real", "settable": True}}}, "only a type's field"),
    ({"graph.nodes": {"x": {"type": "real", "reads": True}}}, "'reads' is for"),
    ({"robot": {"x": "item<graph.port@node>"}}, "'@node' is not a pointer beside it"),
])
def test_a_definition_fits_the_schemas_it_names(on, message):
    s = schema("s", builds_on={"graph": "1.0"}, on=on)
    assert message in problems(using(WALKER, s), (s,))


def test_a_schemas_name_is_not_a_features():
    s = schema("length")
    assert "'length' is already a parameter, a schema" in problems(using(WALKER, s), (s,))


# --- a space's own schema --------------------------------------------------------------------------------------------
def test_a_space_brings_its_own_schema_in_its_files(tmp_path):
    (tmp_path / "own").mkdir()
    (tmp_path / "own" / "budget.json").write_text(json.dumps({
        "schema": "budget", "version": "1.0", "starlark": "budget.star", "builds_on": {"graph": "1.0"},
        "on": {"graph.node_types": {"cost": {"type": "real", "default": 0}}}, "functions": ["total"]}))
    (tmp_path / "own" / "budget.star").write_text(
        'def total(x, types=None):\n    return sum([n.field("budget.cost", default=0) for n in x.robot().elements("nodes", types=types)])\n')
    data = edit(edit(WALKER, "space|schemas|budget", {"version": "1.0", "file": "own/budget.json"}), f"{KNEE}|budget", {"cost": 2})
    data = edit(data, "space|constraints", [{"expr": "budget.total() <= 5 and budget.total(['Torso']) == 0", "description": "in budget"}])
    path = tmp_path / "f.cdrf"
    zero = "sha256:" + "0" * 64
    path.write_text(json.dumps(edit(data, "space|files", {"own/budget.json": zero, "own/budget.star": zero})))
    assert len(cdrf.update_files(path)) == 2
    said = "\n".join(cdrf.check(path))
    assert "breaks the constraint in budget" in said
    (tmp_path / "own" / "budget.star").write_text("def total(x, types=None):\n    return 0\n")
    assert "budget.star: hashes to" in "\n".join(cdrf.check(path)), "a changed rule is a changed file"
    path.write_text(json.dumps(edit(data, "space|files", {})))
    assert "own/budget.json is not in the space's files table" in "\n".join(cdrf.check(path))


def test_the_standard_schemas_are_sound():
    assert set(cdrf.standard_schemas()) == {"graph", "components", "frames", "shapes", "visual", "collision", "mass", "materials", "contact",
                                            "rigid_body",
                                            "joints", "joint_limits", "joint_dynamics", "springs", "drives", "sensors", "limit_sweep",
                                            "symmetries", "rigid_merging", "solver"}
    for s in cdrf.standard_schemas().values():
        assert s.version == (1, 0) and s.raw["description"]


def test_a_file_with_no_graph_needs_none_of_its_functions():
    from newform import BOARDS
    assert "graph" in problems(edit(NO_GRAPH, "space|constraints", [{"expr": "graph.is_tree()"}]), (BOARDS,))


def test_the_example_in_the_reference_works():
    page = (ROOT / "wiki" / "content" / "Reference" / "11 Schemas.md").read_text()
    definition = json.loads(re.search(r"```json\n(\{\n  \"schema\".*?)```", page, re.S)[1])
    star = re.search(r"```python\n(.*?)```", page, re.S)[1]
    wiring = schema(definition.pop("schema"), star, version=definition.pop("version"), **definition)
    data = edit(using(WALKER, wiring), "space|edge_types|torso_knee|wiring", {"cables": 2})
    data = edit(data, "space|constraints", [{"expr": "wiring.cables() == 4"}])
    assert problems(edit(data, "space|node_types|Torso|wiring", {"sockets": 4}), (wiring,)) == ""
    assert problems(edit(data, "space|node_types|Torso|wiring", {}), (wiring,)) == "/robots/walker/nodes/torso: 4 cables, but 2 sockets"
