"""The space hash: same data, same hash; defaults left out; robot data not in it."""
import pytest

import cdrf
from newform import WALKER, edit, schema, using

SPACE = WALKER["space"]
HASH = cdrf.space_hash(SPACE)
KNEE = "node_types|Knee"


def test_the_walkers_hash_is_this_one():
    """Pinned: a change here changes every file's identity."""
    assert HASH == "sha256:d75b0e3d5092039944666f4b403947c90a5b162a527e22d37272d9fe0a4a7f79"
    assert WALKER["graphs"]["walker"]["space"]["hash"] == HASH


def turned(v):
    return {k: turned(x) for k, x in reversed(v.items())} if isinstance(v, dict) else v


@pytest.mark.parametrize("space", [
    turned(SPACE),
    edit(SPACE, "description", "a walker"),
    edit(SPACE, f"{KNEE}|description", "a knee"),
    edit(SPACE, f"{KNEE}|features|length|description", "its length"),
    edit(SPACE, "constraints|0|description", "other words"),
    edit(SPACE, "parameters|scale|default", 1),
    edit(SPACE, "schemas|graph|version", "1.0"),
    edit(SPACE, "files", {}),
    edit(SPACE, "node_types|Foot/Flat|features", {}),
])
def test_what_does_not_count(space):
    assert cdrf.space_hash(space) == HASH


@pytest.mark.parametrize("space", [
    edit(SPACE, "name", "examples/other"),
    edit(SPACE, f"{KNEE}|features|length|max", 0.09),
    edit(SPACE, f"{KNEE}|graph|ports|in|type", "arm"),
    edit(SPACE, f"{KNEE}|graph|ports|side", {}),
    edit(SPACE, "constraints|0|expr", "length > 2 * knee_radius"),
    edit(SPACE, "schemas|components", {"version": "1.0", "optional": True}),
])
def test_what_counts(space):
    assert cdrf.space_hash(space) != HASH


def test_robot_data_and_schemas_beside_the_space_are_not_in_it():
    base = cdrf.read(WALKER).space_hash
    for data in (edit(WALKER, "graphs|walker|nodes|l0|features|length", 0.06), edit(edit(WALKER, "schemas"), "graphs|walker|components"),
                 edit(WALKER, "meta|license", "MIT")):
        assert cdrf.read(data).space_hash == base == HASH


def test_a_default_written_out_is_left_out_at_any_depth():
    s = schema("paint", builds_on={"graph": "1.0"}, value_types={
        "Coat": {"class": {"colour": "string", "layers": {"type": "integer", "default": 1}}}},
        on={"graph.node_types": {"coats": {"type": "list<Coat>", "default": []}, "gloss": {"type": "real", "default": 0.5}}})
    space = using({"space": SPACE}, s)["space"]

    def h(block):
        return cdrf.space_hash(edit(space, f"{KNEE}|paint", block), (s,))
    assert h({"coats": [{"colour": "red"}]}) == h({"coats": [{"colour": "red", "layers": 1.0}], "gloss": 0.5})
    assert h({"coats": [{"colour": "red"}]}) != h({"coats": [{"colour": "red", "layers": 2}]})
    assert h({}) == h({"coats": [], "gloss": 0.5}) != cdrf.space_hash(space, (s,)), "paint with defaults is not no paint"
    graph = edit(edit(SPACE, "node_types|Bare", {}), "node_types|Bare|graph", {"ports": {}})
    assert cdrf.space_hash(graph) == cdrf.space_hash(edit(SPACE, "node_types|Bare", {}))


def test_only_a_schemas_name_and_major_version_count():
    older, newer, other = (schema("tag", version=v, on={"space": {"x": {"type": "real", "default": 0}}}) for v in ("1.0", "1.4", "2.0"))
    hashes = [cdrf.space_hash(using({"space": SPACE}, s)["space"], (s,)) for s in (older, newer, other)]
    assert hashes[0] == hashes[1] != hashes[2]


def test_a_space_with_an_unknown_schema_has_no_hash_here():
    space = edit(SPACE, "schemas|sparkle", {"version": "1.0", "optional": True})
    with pytest.raises(cdrf.Unavailable, match="sparkle"):
        cdrf.space_hash(space)
    m = cdrf.read({**WALKER, "space": space})
    assert any("hash was not checked" in n for n in m.notes)
