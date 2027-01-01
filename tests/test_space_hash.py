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
    assert WALKER["robots"]["walker"]["space"]["hash"] == HASH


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
    for data in (edit(WALKER, "robots|walker|nodes|l0|features|length", 0.06), edit(edit(WALKER, "schemas"), "robots|walker|components"),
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
    with pytest.raises(cdrf.Unavailable, match="sparkle"):
        m.space_hash


def test_a_partial_hash_is_of_what_is_known_and_never_passes_as_the_space_hash():
    space = edit(edit(SPACE, "schemas|sparkle", {"version": "1.0", "optional": True}), f"{KNEE}|sparkle", {"glitter": 3})
    got = cdrf.partial_hash(space)
    assert got.left_out == ("sparkle",) and got.text.startswith("partial:sha256:") and "it leaves out sparkle" in str(got)
    assert got == cdrf.read({**WALKER, "space": space}).partial_hash

    def text(changed, *extra):
        return cdrf.partial_hash(changed, extra).text
    assert text(edit(space, f"{KNEE}|sparkle|glitter", 4)) == got.text, "what it leaves out is not in it"
    assert text(edit(space, f"{KNEE}|features|length|max", 0.09)) != got.text, "what is known is"
    more = edit(space, "schemas|glow", {"version": "2.1", "optional": True})
    assert cdrf.partial_hash(more).left_out == ("glow", "sparkle") and text(more) != got.text, "nor does it pass for one that leaves out others"
    assert got.text.removeprefix("partial:") != HASH, "not even without its mark, for the space that has no sparkle"


def test_there_is_no_partial_hash_where_the_space_hash_is_known():
    sparkle = schema("sparkle", builds_on={"graph": "1.0"}, on={"graph.node_types": {"glitter": {"type": "integer", "default": 0}}})
    space = edit(using({"space": SPACE}, sparkle, optional=True)["space"], f"{KNEE}|sparkle", {"glitter": 3})
    assert cdrf.partial_hash(SPACE) is None and cdrf.partial_hash(space, (sparkle,)) is None
    data = {**WALKER, "space": space}
    left_out = cdrf.read(edit(data, "robots|walker|space|hash", cdrf.space_hash(space, (sparkle,))), schemas=["graph"], extra=(sparkle,))
    assert left_out.partial_hash is None, "a schema left out of the set is still known, so the whole hash is"


def test_a_robot_that_names_a_partial_hash_is_refused():
    assert "/robots/walker/space/hash: names partial:" in "\n".join(cdrf.check(edit(WALKER, "robots|walker|space|hash", "partial:" + HASH)))
