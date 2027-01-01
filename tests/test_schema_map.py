"""The schema map: drawn from the schemas' definitions alone, so that a new schema shows up by itself (wiki page Reference/Schema map)."""
import json
import re
from html.parser import HTMLParser

import pytest

import cdrf
from cdrf import schema_map, schemas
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
    assert ">cable types</th>" in text and "gauge" in text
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
