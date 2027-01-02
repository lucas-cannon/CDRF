"""The schema map: drawn from the schemas' definitions alone, so that a new schema shows up by itself (wiki page Schemas/index)."""
import json
import re
from html.parser import HTMLParser

import pytest

import cdrf
from cdrf import schema_map, schemas
from cdrf.schemas import NAME
from newform import schema

VOID = {"path", "rect", "br", "meta"}


class Page(HTMLParser):
    """Every start tag with its attributes, and a check that the tags are balanced."""

    def __init__(self, text):
        super().__init__()
        self.tags, self._open = [], []
        self.feed(text)
        assert not self._open

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))
        if tag not in VOID:
            self._open.append(tag)

    def handle_startendtag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))

    def handle_endtag(self, tag):
        assert self._open.pop() == tag

    def having(self, attribute):
        return [a for _, a in self.tags if attribute in a]


def boxes(text):
    return [a["data-schema"] for a in Page(text).having("data-needs")]


NEW = schema("wiring", builds_on={"graph": "1.0", "joints": "1.0"}, kinds={"cable": {"types": "cable_types"}},
             on={"cable_types": {"gauge": {"type": "real", "description": "how thick <b>it</b> is"}},
                 "graph.node_types": {"sockets": {"type": "integer", "default": 2}}})


# --- nothing is kept by hand ------------------------------------------------------------------------------------------
def test_every_standard_schema_and_set_is_there():
    page = Page(schema_map.draw(cdrf.standard_schemas()))
    assert {a["data-schema"] for a in page.having("data-needs")} == set(cdrf.standard_schemas())
    shown = [set(a["data-show"].split()) for a in page.having("data-show")]
    for name in cdrf.named_sets():
        assert set(schemas.newest(name)) in shown


def test_a_new_schema_shows_up_by_itself():
    text = schema_map.draw({**cdrf.standard_schemas(), "wiring": NEW})
    assert "wiring" in boxes(text)
    assert ">cable types</th>" in text and ">On cable types</h4>" in text and "gauge" in text
    assert "how thick &lt;b&gt;it&lt;/b&gt; is" in text and "<b>" not in text
    needs = next(a["data-needs"] for a in Page(text).having("data-needs") if a["data-schema"] == "wiring")
    assert set(needs.split()) == {"graph", "frames", "joints"}


def test_the_map_says_the_same_each_time():
    """Whatever order the schemas come in."""
    known = cdrf.standard_schemas()
    assert schema_map.draw(known) == schema_map.draw(dict(reversed(known.items())))


# --- the picture ------------------------------------------------------------------------------------------------------
def test_arrows_leave_out_what_another_arrow_already_says():
    known = {n: schema(n, builds_on={b: "1.0" for b in on}) for n, on in
             {"a": "", "b": "a", "c": "ab", "d": "abc", "e": "a"}.items()}
    assert schema_map.arrows(known) == [("b", "a"), ("c", "b"), ("d", "c"), ("e", "a")]


def test_every_arrow_points_back_and_no_two_boxes_touch():
    for known in (cdrf.standard_schemas(), {**cdrf.standard_schemas(), "wiring": NEW}):
        at, bends = schema_map.arrange(known)
        assert set(at) == set(known)
        for a, b in schema_map.arrows(known):
            assert at[a][0] > at[b][0]
        for a in at:
            for b in at:
                if a < b and at[a][0] == at[b][0]:
                    assert abs(at[a][1] - at[b][1]) >= schema_map.HEIGHT


def test_a_long_arrow_goes_round_the_boxes_between():
    """`e` is three steps from `a` by way of the others, and builds on `x`, one step from `a`, directly."""
    known = {n: schema(n, builds_on={b: "1.0" for b in on}) for n, on in
             {"a": "", "x": "a", "b": "a", "c": "b", "d": "c", "e": "dx"}.items()}
    at, bends = schema_map.arrange(known)
    bends = bends["e", "x"]
    assert len(bends) == 2
    for x, y in bends:
        for n, (bx, by) in at.items():
            assert bx != x or abs(by - y) >= schema_map.HEIGHT / 2, n


@pytest.mark.parametrize("on, message", [
    ({"a": "b"}, "builds on 'b', which was not given"),
    ({"a": "b", "b": "a"}, "build on each other"),
])
def test_what_cannot_be_drawn_is_said(on, message):
    with pytest.raises(cdrf.SchemaError, match=message):
        schema_map.draw({n: schema(n, builds_on={b: "1.0" for b in bs}) for n, bs in on.items()})


def test_the_html_has_no_blank_line():
    """One would end the block of HTML in a wiki page."""
    assert not re.search(r"\n\s*\n", schema_map.draw(cdrf.standard_schemas()))


# --- single fields ----------------------------------------------------------------------------------------------------
def test_what_a_field_points_at_is_read_from_its_type():
    known = cdrf.standard_schemas()
    assert schema_map.points_at(known["joints"])["edge_types", "moves"] == [("item", "graph", "end")]
    assert schema_map.points_at(known["joint_limits"])["node_types", "stops"] == [("item", "joints", "joint")]
    assert schema_map.points_at(known["mass"])["node_types", "com"] == [("value", "frames", "Point")]
    assert schema_map.points_at(known["mass"])["node_types", "total"] == []
    # through value types of its own: a drive is a class with a joint and an end
    assert schema_map.points_at(known["drives"])["edge_types", "drives"] == [("item", "graph", "end"), ("item", "joints", "joint")]
    # an item beside another entry, and a part of the file; `graph` has both, and they are its own
    assert not any(schema_map.points_at(known["graph"]).values())


def test_a_value_type_that_holds_itself_ends():
    s = schema("tree", builds_on={"graph": "1.0"}, value_types={
        "Branch": {"class": {"node": {"type": "ref<graph.nodes>"}, "below": {"type": "list<Branch>"}}}},
        on={"robot": {"trees": {"type": "list<Branch>", "default": []}}})
    assert schema_map.points_at(s)["robot", "trees"] == [("section", "graph", "nodes")]


def fields(text, name):
    """The picture of one schema's fields: what it says, in order, and how many arrows it has."""
    part = re.search(f'<svg class="sm-links" data-fields="{name}".*?</svg>', text, re.S)[0]
    return re.findall(r"<text[^>]*>([^<]*)<", part), part.count('class="sm-link ')


def test_each_schema_has_a_picture_of_its_fields_and_what_they_join():
    text = schema_map.draw(cdrf.standard_schemas())
    assert {a["data-fields"] for a in Page(text).having("data-fields")} == set(cdrf.standard_schemas())
    words, arrows = fields(text, "joint_limits")
    assert words[:2] == ["joints", "joints"] and words[2:4] == ["joint_limits", "stops"]  # the schema, its field; then the picked one
    assert ">on edge types, node types</tspan>" in text, "where a field is written, beside its name"
    assert arrows == 5, "the same field on edge types and on node types is one"
    assert fields(text, "solver") == (["solver", "timestep", "integrator", "iterations", "stage"], 0)


def test_a_new_schemas_fields_show_up_in_the_pictures_of_those_it_points_at():
    plug = schema("plugs", builds_on={"graph": "1.0", "wiring": "1.0"}, on={
        "graph.node_types": {"plugged": {"type": "map<item<wiring.socket>,select<wiring.cable_types>>", "default": {}}}})
    wiring = schema("wiring", builds_on={"graph": "1.0"}, kinds={"cable": {"types": "cable_types"}}, on={
        "graph.node_types": {"sockets": {"type": "map<string,real>", "names": "socket", "default": {}}}})
    words, arrows = fields(schema_map.draw({"graph": cdrf.standard_schemas()["graph"], "wiring": wiring, "plugs": plug}), "wiring")
    assert words == ["wiring", "sockets", "cable types", "plugs", "plugged"] and arrows == 2


def test_what_needs_a_schema_without_pointing_at_it_is_said():
    text = schema_map.draw(cdrf.standard_schemas())
    line = re.search(r"no field of its own points at them:(.*?)</p>", card(text, "rigid_body"))[1]
    assert re.findall('data-pick="([^"]*)"', line) == ["collision", "mass", "materials", "shapes", "visual"]
    assert 'data-pick="graph"' not in line, "its fields are on node types, so that one is used"


# --- what is said of one schema ---------------------------------------------------------------------------------------
def card(text, name):
    return text[text.index(f'<section class="sm-card" data-card="{name}"'):].partition("</section>")[0]


def test_a_card_holds_all_that_is_said_of_a_schema():
    known = {**cdrf.standard_schemas(), "wiring": NEW}
    text = schema_map.draw(known)
    for name, s in known.items():
        parts = schema_map.describe(s, known, schema_map._to_card)
        assert all("\n".join(p.html) in card(text, name) for p in parts)
        assert [p.title for p in parts if p.title] == re.findall(r"<h[34][^>]*>(.*?)</h[34]>", card(text, name))


def test_a_cards_links_stay_on_the_page():
    text = schema_map.draw(cdrf.standard_schemas())
    page = Page(text)
    ids = [a["id"] for a in page.having("id")]
    assert len(ids) == len(set(ids))
    assert {a["href"][1:] for a in page.having("href")} <= set(ids)
    assert '<a href="#frames/value-types" data-pick="frames">frames.Point</a>' in card(text, "mass")
    assert "rigid_body_sim 1.0</td>" in card(text, "mass"), "there is no card about the sets"


def test_a_sets_button_says_what_the_set_is():
    text = schema_map.draw(cdrf.standard_schemas())
    buttons = {a["data-set"]: a["title"] for a in Page(text).having("data-set")}
    assert set(buttons) == {"set-kinematics-1-0", "set-rigid_body_sim-1-0"}
    assert buttons["set-rigid_body_sim-1-0"] == "All that a simulator of rigid bodies reads of a robot."
    assert text.count('<p class="sm-said" aria-live="polite"></p>') == 1, "where the script writes it"
    assert not any(NAME.fullmatch(b) for b in buttons), "no schema can have such a name, and an address holds either"


def test_the_map_without_cards_has_a_place_for_a_page():
    text = schema_map.draw(cdrf.standard_schemas(), cards=False)
    assert Page(text) and text.count('<div class="sm-page"></div>') == 1
    assert "data-card" not in text and "sm-links" not in text
    assert "sm-page" not in schema_map.draw(cdrf.standard_schemas())


def test_a_page_of_its_own_fetches_nothing():
    text = schema_map.page("x", schema_map.draw(cdrf.standard_schemas()))
    assert not re.search(r"fetch|spaNavigate|<link|src=", text)


# --- schemas that do not come with cdrf -------------------------------------------------------------------------------
OWN = {"schema": "wiring", "version": "1.0", "description": "Cables.", "builds_on": {"graph": "1.0"},
       "on": {"graph.edge_types": {"cables": {"type": "integer", "default": 1}}}}


def test_a_schemas_own_file_is_drawn_beside_the_standard_ones(tmp_path):
    (tmp_path / "wiring.json").write_text(json.dumps(OWN))
    out = tmp_path / "map.html"
    assert schema_map.main([str(tmp_path / "wiring.json"), "-o", str(out)]) == 0
    text = out.read_text(encoding="utf-8")
    assert set(boxes(text)) == {*cdrf.standard_schemas(), "wiring"}
    assert [a["data-schema"] for a in Page(text).having("data-needs") if "own" in a["class"].split()] == ["wiring"]
    assert "http" not in re.sub(r'xmlns="[^"]*"', "", text), "the page stands alone"


def test_a_cdrf_file_shows_which_schemas_it_uses(tmp_path):
    (tmp_path / "own").mkdir()
    (tmp_path / "own" / "wiring.json").write_text(json.dumps(OWN))
    (tmp_path / "r.cdrf").write_text(json.dumps({"cdrf": "5.0", "space": {"name": "s", "schemas": {
        "kinematics": {"version": "1.0"}, "wiring": {"version": "1.0", "file": "own/wiring.json"}}}}))
    out = tmp_path / "map.html"
    assert schema_map.main([str(tmp_path / "r.cdrf"), "-o", str(out)]) == 0
    text = out.read_text(encoding="utf-8")
    assert {"wiring", *schemas.newest("kinematics")} in [set(a["data-show"].split()) for a in Page(text).having("data-show")]


def test_a_file_it_cannot_read_is_an_error(tmp_path, capsys):
    (tmp_path / "x.json").write_text("{}")
    (tmp_path / "graph.json").write_text(json.dumps({"schema": "graph", "version": "1.0"}))
    for given in ("none.json", "x.json", "graph.json"):
        assert schema_map.main([str(tmp_path / given), "-o", str(tmp_path / "map.html")]) == 1
        assert "error" in capsys.readouterr().err
    assert not (tmp_path / "map.html").exists()
