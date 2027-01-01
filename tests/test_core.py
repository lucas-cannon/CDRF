"""The core: files, features, parameters, values, expressions and constraints, with no graph where none is needed."""
import json

import pytest

import cdrf
from cdrf.core import knob
from cdrf.problems import Bad
from newform import BOARDS, NO_GRAPH, ROOT, WALKER, edit, pinned, problems, read, schema, using

MCU = "space|board_types|Mcu"
M1 = "robots|r|boards|m1"


def boards(data=NO_GRAPH, *extra, **options):
    return read(data, (BOARDS, *extra), **options)


def wrong(data, *extra, **options):
    return problems(data, (BOARDS, *extra), **options)


def test_the_robots_of_a_file_are_under_robots():
    file = edit(edit(WALKER, "graphs", WALKER["robots"]), "robots")
    assert "unknown entry 'graphs'" in problems(file)
    assert [*read(WALKER).robots] == ["walker"]


def test_a_file_with_no_graph_loads():
    r = boards().robots["r"]
    assert "graph" not in r.model.schemas
    assert r.element("boards", "m1").field("electronics.fed_by") == "m0"
    assert [b.field("electronics.power") for b in r.elements("boards")] == [10, 24]


def test_the_type_an_instance_has_is_worked_out_with_its_own_values():
    m = boards()
    m1 = m.robots["r"].element("boards", "m1")
    assert m1.type.id == "Mcu" and m1.type.field("electronics.power") == 24
    assert m.space.element("board_types", "Mcu").field("electronics.power") == 10


def test_a_value_not_stated_is_missing_unless_a_fallback_is_given():
    m0 = boards().robots["r"].element("boards", "m0")
    with pytest.raises(cdrf.Missing):
        m0.field("electronics.fed_by")
    assert m0.field("electronics.fed_by", default=None) is None
    with pytest.raises(ValueError, match="has no field 'colour'"):
        m0.field("electronics.colour")


@pytest.mark.parametrize("path, value, message", [
    ("cdrf", "4.0", "expected CDRF 5.0"),
    ("extra", 1, "unknown entry 'extra'"),
    ("space|name", "two words", "a name without spaces"),
    ("space|config", {}, "unknown entry 'config'"),
    (f"{MCU}|colour", {}, "unknown entry 'colour'"),
    (f"{MCU}|electronics|watts", 1, "unknown entry 'watts'"),
    (f"{MCU}|electronics|power", "much", "expected real, got 'much'"),
    (f"{MCU}|electronics|power", True, "expected real, got True"),
    (f"{MCU}|electronics|power", "${volts / 0}", "division by zero"),
    (f"{MCU}|electronics|power", "${amps}", "amps"),
    (f"{MCU}|electronics|power", "${electronics.power + 1}", "depends on itself"),
    (f"{MCU}|electronics", {}, "power: required, but missing"),
    (f"{MCU}|features|volts|default", 20, "20 is outside 3..12"),
    (f"{MCU}|features|volts|value", 5, "unknown entry 'value'"),
    (f"{MCU}|features|electronics", {"type": "real", "default": 1}, "already a parameter, a schema"),
    ("space|parameters", {"volts": {"type": "real", "default": 1}}, "already a parameter"),
    (f"{M1}|type", "Gpu", "there is no type 'Gpu' in board_types"),
    (f"{M1}|features|volts", 13, "13 is outside 3..12"),
    (f"{M1}|features|volts", "${3 + 2}", "expected a plain value"),
    (f"{M1}|features|amps", 1, "unknown entry 'amps'"),
    (f"{M1}|electronics|fed_by", "m7", "there is no 'm7' in boards"),
    (f"{M1}|electronics|power", 1, "power: is fixed by the type 'Mcu'"),
    ("robots|r|parameters", {"scale": 2}, "unknown entry 'scale'"),
    ("robots|r|boards|a.b", {"type": "Mcu"}, "is not an id"),
])
def test_what_is_refused(path, value, message):
    assert message in wrong(edit(NO_GRAPH, path, value))


def test_every_problem_is_reported_with_its_place():
    data = edit(edit(NO_GRAPH, f"{M1}|features|volts", 99), "robots|r|boards|m0|type", "Gpu")
    with pytest.raises(cdrf.ValidationError) as e:
        cdrf.read(pinned(data, (BOARDS,)), extra=(BOARDS,))
    assert {p.pointer for p in e.value.problems} == {"/robots/r/boards/m1/features/volts", "/robots/r/boards/m0/type"}


@pytest.mark.parametrize("declared, message", [
    ({"type": "real", "default": 1, "values": [1, 2], "min": 0}, "both values and bounds"),
    ({"type": "integer", "default": 1.5}, "expected integer"),
    ({"type": "real", "default": 3, "values": [1, 2]}, "3 is not one of"),
    ({"type": "real", "default": 1, "values": []}, "at least one value"),
    ({"type": "real", "default": 1, "values": [1, 1.0]}, "listed twice"),
    ({"type": "enum", "default": "a"}, "needs its values"),
    ({"type": "string", "default": "a", "min": 1}, "a string has no min"),
    ({"type": "real", "min": 0}, "needs a default"),
    ({"type": "anchor", "default": 1}, "needs a type"),
])
def test_a_feature_is_declared_well(declared, message):
    with pytest.raises(Bad, match=message):
        knob(declared, "/x")


def test_a_field_is_fixed_free_or_settable_per_robot():
    s = schema("weights", builds_on={"electronics": "1.0"}, on={"electronics.board_types": {
        "fixed": {"type": "real", "optional": True}, "free": {"type": "real", "optional": True},
        "limit": {"type": "real[2]", "settable": True, "default": [0, 9]}}})
    data = using(edit(NO_GRAPH, f"{MCU}|weights", {"fixed": 1, "free": {"$free": {"min": 0, "max": 5, "default": 2}}}), s)
    m0, m1 = boards(edit(data, f"{M1}|weights", {"free": 4, "limit": [1, 2]}), s).robots["r"].elements("boards")
    assert [m0.field(f"weights.{f}") for f in ("fixed", "free", "limit")] == [1, 2, [0, 9]]
    assert [m1.field(f"weights.{f}") for f in ("fixed", "free", "limit")] == [1, 4, [1, 2]]
    assert "fixed: is fixed by the type" in wrong(edit(data, f"{M1}|weights", {"fixed": 2}), s)
    assert "6 is outside 0..5" in wrong(edit(data, f"{M1}|weights", {"free": 6}), s)
    assert "hold" in wrong(edit(data, f"{M1}|weights", {"free": "${1 + 1}"}), s)


def test_a_robot_may_set_a_settable_field_its_type_says_nothing_of():
    s = schema("weights", builds_on={"electronics": "1.0"}, on={"electronics.board_types": {
        "limit": {"type": "real", "settable": True}, "unit": {"type": "string", "default": "kg"}}})
    m0, m1 = boards(using(edit(NO_GRAPH, f"{M1}|weights", {"limit": 3}), s), s).robots["r"].elements("boards")
    assert m1.field("weights.limit") == 3 and m1.field("weights.unit") == "kg"
    assert m0.field("weights.limit", default=None) is None


def test_an_expression_reads_parameters_and_other_schemas():
    s = schema("cost", builds_on={"electronics": "1.0"}, on={"electronics.board_types": {
        "price": {"type": "real", "default": 0}, "label": {"type": "string", "optional": True}}})
    data = edit(NO_GRAPH, "space|parameters", {"rate": {"type": "integer", "default": 2}})
    data = edit(using(data, s), f"{MCU}|cost", {"price": "${electronics.power * rate}", "label": "mcu-${volts}"})
    r = boards(edit(data, "robots|r|parameters", {"rate": 3}), s).robots["r"]
    assert r.parameter("rate") == 3
    assert [b.field("cost.price") for b in r.elements("boards")] == [30, 72]
    assert r.element("boards", "m0").field("cost.label") == "mcu-5"
    assert "depends on itself" in wrong(edit(data, f"{MCU}|electronics|power", "${cost.price}"), s)


def test_constraints_hold_for_each_element_or_the_whole_robot():
    def said(c, data=NO_GRAPH):
        return wrong(edit(data, "space|constraints", [c]))
    each = {"on": {"board": ["Mcu"]}, "expr": "electronics.power < 20", "description": "little power"}
    assert said(each) == "/robots/r/boards/m1: breaks the constraint little power (electronics.power < 20)"
    assert said({"expr": "electronics.power < 20"})  # a robot has no such data
    assert "must be true or false" in said({"expr": "1 + 1"})
    assert "matches no board_types" in said({**each, "on": {"board": ["Gpu"]}})
    assert "expected one kind of element" in said({**each, "on": {"node": ["Mcu"]}})
    assert "syntax" in said({"expr": "1 +"}).lower() or "parse" in said({"expr": "1 +"}).lower()


def test_a_robot_names_its_spaces_hash():
    data = pinned(NO_GRAPH, (BOARDS,))
    assert "this space's hash is" in "\n".join(cdrf.check(edit(data, "robots|r|space|hash", "sha256:" + "0" * 64), extra=(BOARDS,)))
    assert "a robot names its space" in "\n".join(cdrf.check(edit(data, "robots|r|space"), extra=(BOARDS,)))


def test_many_robots_are_read_in_one_space():
    m = boards()
    raw = m.raw["robots"]["r"]
    r = m.robot(edit(raw, "boards|m1|features|volts", 6), "candidate")
    assert r.element("boards", "m1").field("electronics.power") == 12
    with pytest.raises(cdrf.ValidationError, match="/robots/bad/boards/m1/features/volts"):
        m.robot(edit(raw, "boards|m1|features|volts", 60), "bad")
    assert list(m.robots) == ["r"]


def test_a_file_of_robots_finds_its_space_by_path(tmp_path):
    space = {k: v for k, v in WALKER.items() if k != "robots"}
    robots = {"cdrf": "5.0", "schemas": WALKER["schemas"], "robots": edit(WALKER, "robots|walker|space|path", "space.cdrf")["robots"]}
    (tmp_path / "space.cdrf").write_text(json.dumps(space))
    (tmp_path / "robots.cdrf").write_text(cdrf.write(robots))
    assert len(cdrf.read(tmp_path / "robots.cdrf").robots["walker"].elements("nodes")) == 6


def test_the_table_of_files_is_checked_and_updated(tmp_path):
    (tmp_path / "part.stl").write_bytes(b"solid")
    path = tmp_path / "f.cdrf"
    path.write_text(cdrf.write({"cdrf": "5.0", "space": {"name": "t", "files": {"part.stl": "sha256:" + "0" * 64}}}))
    assert "part.stl: hashes to" in "\n".join(cdrf.check(path))
    assert cdrf.update_files(path) == ["part.stl"]
    assert cdrf.check(path) == [] and cdrf.update_files(path) == []
    (tmp_path / "part.stl").unlink()
    assert "cannot be read" in "\n".join(cdrf.check(path))
    outside = {"cdrf": "5.0", "space": {"name": "t", "files": {"../part.stl": "sha256:" + "0" * 64}}}
    assert "inside its folder" in "\n".join(cdrf.check(outside))


def test_writing_keeps_the_data_and_lists_of_numbers_on_one_line():
    text = cdrf.write({"cdrf": "5.0", "x": {"size": [1, 2.5]}})
    assert '"size": [1, 2.5]' in text and json.loads(cdrf.write(WALKER)) == WALKER


def test_the_core_does_not_know_the_graph():
    """No schema's name, section or word is in the core: a graph is data like any other."""
    import re
    for f in ("core.py", "schemas.py", "hashing.py", "files.py"):
        code = "\n".join(line for line in (ROOT / "src" / "cdrf" / f).read_text().splitlines())
        code = re.sub(r'""".*?"""|#.*', "", code, flags=re.S)
        assert not re.findall(r"\b(?:node|edge|hyperedge|port|role|end|member)s?(?:_types)?\b", code), f
