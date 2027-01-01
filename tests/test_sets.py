"""Named sets of schemas, and the schemas rigid_merging and solver."""
import pytest

import cdrf
from cdrf import schemas
from newform import EXAMPLE, ROOT, edit, pinned, problems, read, schema, using

S = "space|schemas"
NAMED = edit(EXAMPLE, S, {"rigid_body_sim": {"version": "1.0"}})


# --- named sets ------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("name", schemas.named_sets())
def test_a_set_holds_all_that_its_schemas_build_on(name):
    for v, held in schemas.named_sets()[name].items():
        space = {"name": "t", "schemas": {name: {"version": v}}}
        assert cdrf.check({"cdrf": "5.0", "space": space}) == []
        assert set(cdrf.read({"cdrf": "5.0", "space": space}).schemas) == set(held)


def test_a_sets_name_says_the_same_as_its_schemas():
    spelled, named = read(EXAMPLE), read(NAMED)
    assert list(spelled.schemas) == list(named.schemas) and spelled.space_hash == named.space_hash
    assert cdrf.read(ROOT / "examples" / "walker.cdrf").space_hash == named.space_hash


def test_a_schema_named_beside_a_set_keeps_its_own_entry(monkeypatch):
    newer = {**schemas.standard_schemas(), "springs": schema("springs", version="1.3", builds_on={"graph": "1.0", "joints": "1.0"})}
    monkeypatch.setattr(schemas, "standard_schemas", lambda: newer)
    m = read(edit(NAMED, f"{S}|springs", {"version": "1.2"}))
    assert m.reading.in_space["springs"] == (1, 2) and m.reading.in_space["joints"] == (1, 0)


def test_two_sets_may_share_schemas():
    both = edit(NAMED, f"{S}|kinematics", {"version": "1.0"})
    assert read(both).space_hash == read(NAMED).space_hash


def test_of_two_sets_the_later_minor_version_counts(monkeypatch):
    def sets(a, b):
        monkeypatch.setattr(schemas, "named_sets", lambda: {"a": {"1.0": {"graph": a}}, "b": {"1.0": {"graph": b}}})
        return problems({"cdrf": "5.0", "space": {"name": "t", "schemas": {"a": {"version": "1.0"}, "b": {"version": "1.0"}}}})
    assert "schema 'graph' 1.2 is required, but the definition here is 1.0" in sets("1.0", "1.2")
    assert "schema 'graph' 1.2 is required, but the definition here is 1.0" in sets("1.2", "1.0")
    assert "two major versions of schema 'graph'" in sets("1.0", "2.0")


@pytest.mark.parametrize("entry, message", [
    ({"version": "1.0", "optional": True}, "its entry has a version and nothing else"), ({}, "its entry has a version and nothing else"),
    (5, "its entry has a version and nothing else"), ({"version": "1.7"}, "no version '1.7' of the set"), ({"version": 1}, "no version 1 of the set"),
    ({"version": []}, "no version [] of the set"),
])
def test_a_wrong_entry_for_a_set(entry, message):
    assert f"/space/schemas/rigid_body_sim: " in problems(edit(NAMED, f"{S}|rigid_body_sim", entry))
    assert message in problems(edit(NAMED, f"{S}|rigid_body_sim", entry))


def test_a_schema_cannot_have_a_sets_name():
    s = schema("kinematics")
    assert "that is the name of a set" in problems(using(EXAMPLE, s), (s,))


def test_a_set_named_twice_or_holding_data():
    data = edit(NAMED, "schemas|kinematics", {"version": "1.0"})
    assert "/schemas/kinematics: schema 'graph' is named twice: in the space and beside it" in problems(data)
    assert "unknown entry 'rigid_body_sim'" in problems(edit(NAMED, "space|rigid_body_sim", {}))


def test_reading_against_a_named_set():
    data = edit(EXAMPLE, S, {"kinematics": {"version": "1.0"}, "symmetries": {"version": "1.0", "optional": True}})
    for t in data["space"]["node_types"].values():
        for s in set(t) - {"features", "graph", "frames", "joints", "joint_limits"}:
            del t[s]
    for t in data["space"]["edge_types"].values():
        del t["drives"], t["joint_dynamics"]
    del data["space"]["material_types"], data["space"]["constraints"][2]
    m = cdrf.read(pinned(data), schemas=["kinematics"])
    assert set(m.schemas) == {"graph", "frames", "joints", "joint_limits"} and m.reading.left_out == {"components", "symmetries"}
    assert "schema 'drives' 1.0 is required, but it is not in the set" in "\n".join(cdrf.check(pinned(NAMED), schemas=["kinematics"]))


# --- rigid_merging and solver ----------------------------------------------------------------------------------------
def test_who_says_whether_a_part_may_merge():
    def merge(data):
        return read(data).robots["walker"].element("nodes", "l0").field("rigid_merging.merge", default=None)
    on_type = edit(EXAMPLE, "space|node_types|Knee|rigid_merging", {"merge": False})
    assert merge(EXAMPLE) is None and merge(on_type) is False
    assert merge(edit(on_type, "robots|walker|nodes|l0|rigid_merging", {"merge": True})) is True
    assert merge(edit(EXAMPLE, "robots|walker|nodes|l0|rigid_merging", {"merge": False})) is False
    assert read(EXAMPLE).space.field("rigid_merging.merge", default=None) is None
    assert read(edit(EXAMPLE, "space|rigid_merging", {})).space.field("rigid_merging.merge") is True


@pytest.mark.parametrize("value", [0, 1, "False", None])
@pytest.mark.parametrize("at", ["space", "robots|walker|nodes|l0"])
def test_merging_is_true_or_false(at, value):
    assert "expected bool" in problems(edit(EXAMPLE, f"{at}|rigid_merging", {"merge": value}))


@pytest.mark.parametrize("given, message", [
    ({"timestep": 0.002, "integrator": "rk4", "iterations": 50, "stage": {"mass": 1e-4, "inertia": 1e-9}}, ""), ({}, ""),
    ({"timestep": 0}, "must be more than 0"), ({"timestep": -1}, "must be more than 0"), ({"stage": {"mass": 0, "inertia": 1}}, "must be more than 0"),
    ({"stage": {"mass": 1}}, "inertia: required"), ({"iterations": 0}, "outside"), ({"iterations": 1.5}, "expected integer"),
    ({"integrator": "euler"}, "is not one of semi_implicit, implicit, rk4"), ({"gravity": 1}, "unknown entry 'gravity'"),
])
def test_solver(given, message):
    said = problems(edit(EXAMPLE, "space|solver", given))
    assert message in said and bool(said) == bool(message)


def test_solver_settings_are_in_the_space_hash():
    assert read(edit(EXAMPLE, "space|solver", {"integrator": "rk4"})).space_hash != read(EXAMPLE).space_hash
