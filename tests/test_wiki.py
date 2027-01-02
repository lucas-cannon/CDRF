"""What the wiki generates is fresh, explains every file of the package, and shows only examples that work (wiki/README.md)."""
import json
import os
import re
import shutil
import subprocess
import sys

import pytest

import cdrf
from cdrf import schema_map
from cdrf.convert import mjcf
from newform import EXAMPLE, ROOT, problems, schema

sys.path.insert(0, str(ROOT / "wiki"))

import build  # noqa: E402
import build_code_map  # noqa: E402
import build_glossary  # noqa: E402
import build_schema_map  # noqa: E402
import build_schemas  # noqa: E402
import build_sidebar  # noqa: E402
import build_snippets  # noqa: E402
import check_length  # noqa: E402
import pages  # noqa: E402

GENERATORS = [g.__name__ for g in build.GENERATORS]


# --- fresh ------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("name", GENERATORS)
def test_what_is_generated_is_fresh(name):
    site = pages.Site()
    sys.modules[name].make(site)
    assert [pages.said(p) for p in site.stale()] == [], "stale: run python3 wiki/build.py"


def test_one_command_checks_it_all_and_a_second_run_changes_nothing():
    """In another process, where sets have another order."""
    done = subprocess.run([sys.executable, str(ROOT / "wiki" / "build.py"), "--check"], capture_output=True, text=True,
                          env={**os.environ, "PYTHONHASHSEED": "7", "PYTHONPATH": str(ROOT / "src")})
    assert (done.returncode, done.stderr) == (0, "")


def test_every_script_is_run_by_build_and_named_where_git_would_ignore_it():
    scripts = {p.name for p in (ROOT / "wiki").glob("*.py")}
    assert {f"{g}.py" for g in GENERATORS} == {s for s in scripts if s.startswith("build_")}
    named = (ROOT / "wiki" / ".gitignore").read_text().split()
    assert sorted(s for s in scripts if f"!/{s}" not in named) == []


# --- regions ----------------------------------------------------------------------------------------------------------
def test_a_marker_in_a_fenced_block_is_text():
    text = "```\n<!-- children -->\n<!-- /children -->\n```\n<!-- children -->\nold\n<!-- /children -->\nend\n"
    assert pages.fill(text, "children", lambda r: "new") == text.replace("old", "new")


def test_a_region_keeps_the_indent_of_its_marker_and_has_to_end():
    assert pages.fill("- a\n  <!-- x -->\n  <!-- /x -->\n", "x", lambda r: "b\n\nc") == "- a\n  <!-- x -->\n  b\n\n  c\n  <!-- /x -->\n"
    with pytest.raises(pages.WikiError, match="has no <!-- /x -->"):
        pages.regions("<!-- x -->\n", "x")


# --- schema pages -----------------------------------------------------------------------------------------------------
def test_every_schema_has_a_page_and_a_new_one_gets_one(monkeypatch):
    new = schema("wiring", builds_on={"graph": "1.0", "joints": "1.0"}, description="Cables.",
                 value_types={"Plug": {"description": "an end", "class": {"pins": {"type": "integer", "min": 1, "description": "how many | of them"}}}},
                 on={"graph.node_types": {"plugs": {"type": "map<Plug>", "names": "plug", "default": {}, "description": "the plugs"}}})
    monkeypatch.setattr(build_schemas, "SCHEMAS", {**cdrf.standard_schemas(), "wiring": new})
    site = pages.Site()
    build_schemas.make(site)
    for name in (*cdrf.standard_schemas(), "wiring"):
        assert site.front(build_schemas.page(name))["title"] == name
    text = site.read(build_schemas.page("wiring"))
    assert "<td><code>plugs.*.pins</code></td><td>integer, ≥ 1</td><td><strong>required</strong></td><td>how many | of them</td>" in text
    assert '<a href="Schemas/wiring">wiring</a>' in site.read(build_schemas.page("joints"))
    build_sidebar.make(site)
    assert "Schemas/wiring.md" in hidden(site.read(build_sidebar.CONFIG))


def test_a_page_and_a_card_say_the_same_of_a_schema():
    """Both come from `describe`; only their links differ, and a page has an example too."""
    def bare(html):
        return re.sub(r"</?a\b[^>]*>", "", "\n".join(html))
    known, drawn = cdrf.standard_schemas(), bare([schema_map.draw(cdrf.standard_schemas())])
    for name, s in known.items():
        text = bare([pages.Site().read(build_schemas.page(name))])
        said, *rest = schema_map.describe(s, known, build_schemas.linked(s))
        top = pages.by_hand(pages.Site().read(build_schemas.page(name)), ["schema"]).strip()
        assert (bare(said.html) in text) is not bool(top), f"{name}: its description is there unless a top is written by hand"
        for title, level, html in rest:
            assert bare(html) in text and bare(html) in drawn, (name, title)
            assert not title or f"\n{'#' * (level + 1)} {title}\n" in text


# --- the map, and what leads to a schema's page -----------------------------------------------------------------------
def hidden(config):
    """The pages that the sidebar leaves out."""
    function = json.loads(re.search(r"filterFn: (.*)", config)[1])
    return json.loads(re.search(r"!(\[.*?\])", function)[1])


def test_the_sidebar_leaves_out_the_page_of_each_schema_and_no_other():
    config = build_sidebar.CONFIG.read_text()
    assert hidden(config) == [f"Schemas/{n}.md" for n in sorted(cdrf.standard_schemas())]
    assert 'node.slugSegment !== \\"tags\\"' in config, "as Quartz does by itself"


def test_without_a_script_the_page_of_the_map_lists_the_pages():
    """There are no cards, so this list is all there is then."""
    text = build_schema_map.PAGE.read_text()
    region = pages.regions(text, "children")[0]
    listed = re.findall(r"^- \[\[Schemas/(\w+)\|", text[region.start:region.end], re.M)
    assert sorted(listed) == sorted(cdrf.standard_schemas()) and "sm-card" not in text
    note = re.search(r'<noscript>\n.*<a href="#(.*?)">.*\n</noscript>', text)
    assert note[1] in [pages.slug(h) for h in re.findall(r"^## (.*)", text[:region.start], re.M)]


@pytest.mark.skipif(not shutil.which("node"), reason="needs node")
@pytest.mark.parametrize("options, opens", [("", "true"), ("{linksOpenMap: false}", "false")])
def test_the_plugin_of_the_map_knows_the_schemas_and_has_a_switch(options, opens):
    plugin = (ROOT / "wiki" / "plugins" / "schema-map" / "index.js").as_uri()
    made = subprocess.run(["node", "--input-type=module", "-e", f"""import make from {json.dumps(plugin)};
        const scripts = make({options}).externalResources().js.map((s) => s.script);
        for (const s of scripts) new Function(s);  // it can be read
        console.log(scripts[0]);"""], capture_output=True, text=True)
    assert made.returncode == 0, made.stderr
    assert json.loads(re.search(r"const schemas = (.*);", made.stdout)[1]) == sorted(cdrf.standard_schemas())
    assert f"const linksOpenMap = {opens};" in made.stdout


def test_what_is_written_above_a_schema_stays():
    site, page = pages.Site(), build_schemas.page("springs")
    said = cdrf.standard_schemas()["springs"].raw["description"]
    marker = "<!-- snippet: examples/schemas/springs.json | space.edge_types.knee_knee -->\n<!-- /snippet -->"
    site.write(page, site.read(page).replace("\n<!-- schema:", f"\nA spring.\n\n{marker}\n\n<!-- schema:", 1).replace("order: 4", "order: 9\naliases: [coil]"))
    build_schemas.make(site)
    text = site.read(page)
    assert f"\n---\n\nA spring.\n\n{marker}\n\n<!-- schema:" in text
    assert text.count(said) == 1 and "## Example" not in text  # neither is said twice
    assert site.front(page)["order"] == 4 and site.front(page)["aliases"] == ["coil"]


def test_every_link_to_a_set_names_one_that_is_on_the_map():
    """`check_links.py` looks at pages only, and a set is a place on one."""
    there = set(re.findall(r'data-set="(.*?)"', build_schema_map.PAGE.read_text()))
    named = {m for p in pages.Site().pages() for m in re.findall(r"#(set-[\w-]+)", p.read_text())}
    assert named and named <= there


# --- snippets and examples --------------------------------------------------------------------------------------------
def test_a_snippet_shows_what_it_is_asked_for():
    walker = "examples/walker.cdrf | "
    assert build_snippets.snippet(walker + "space.edge_types.knee_knee.joints") == (
        '```json\n"joints": {\n  "joints": {"hinge": {"type": "revolute", "axis": [0, 1, 0]}},\n  "moves": "lower"\n}\n```')
    assert build_snippets.snippet(walker + "space.node_types.Knee | keep graph.ports.in, rigid_body | hide graph.ports.in") == (
        '```json\n"Knee": {"graph": {"ports": {"in": {…}, …}}, "rigid_body": {}, …}\n```')
    assert build_snippets.snippet(walker + "keep cdrf") == '```json\n{"cdrf": "5.0", …}\n```'
    assert build_snippets.snippet(walker + "space.constraints.0 | keep expr") == '```json\n{"expr": "length >= 2 * knee_radius", …}\n```'
    assert '"default": 1.0}' in build_snippets.snippet(walker + "space.parameters.scale")  # as the file writes it


def test_a_whole_file_is_shown_as_it_is_written():
    assert build_snippets.snippet("examples/walker.cdrf") == f"```json\n{(ROOT / 'examples' / 'walker.cdrf').read_text().strip()}\n```"
    shown = build_snippets.snippet("examples/wiring/wiring.star")
    assert shown.startswith("```python\ndef enough_sockets(x):\n") and shown.endswith("\n```")
    with pytest.raises(pages.WikiError, match="is shown whole"):
        build_snippets.snippet("examples/wiring/wiring.star | cables")


@pytest.mark.parametrize("args, why", [("examples/walker.cdrf | space.node_types.Hip", "no 'Hip'"), ("nowhere.json", "no file"), ("../x.json", "no file"),
                                       ("examples/walker.cdrf | space | keep hips", "no 'hips'"), ("examples/walker.cdrf | space | show x", "expected 'keep")])
def test_a_snippet_of_nothing_is_an_error(args, why):
    with pytest.raises(pages.WikiError, match=why):
        build_snippets.snippet(args)


def patched(data, patch):
    """A JSON merge patch (RFC 7396) on `data`."""
    if not isinstance(patch, dict):
        return patch
    out = dict(data) if isinstance(data, dict) else {}
    for k, v in patch.items():
        if v is None:
            out.pop(k, None)
        else:
            out[k] = patched(out.get(k), v)
    return out


@pytest.mark.parametrize("path", sorted(build_schemas.EXAMPLES.iterdir()), ids=lambda p: p.stem)
def test_a_schema_example_works_on_the_walker(path):
    """A file names its schema only to say more than that the space needs it in the version there is."""
    name, patch = path.stem, json.loads(path.read_text())
    assert path.suffix == ".json" and name in cdrf.standard_schemas()
    data = patched(EXAMPLE, patch)
    if name not in {**data["space"]["schemas"], **data.get("schemas", {})}:
        data["space"]["schemas"] = {**data["space"]["schemas"], name: {"version": cdrf.standard_schemas()[name].raw["version"]}}
    assert problems(data) == ""
    assert f'"{name}": ' in json.dumps({k: v for k, v in patch.items() if k != "schemas"}), "it says nothing with its schema"


# --- the code map, the glossary and the length of pages ---------------------------------------------------------------
def test_every_file_of_the_package_has_a_page_or_waits_for_one():
    claimed, waiting = build_code_map.claims(pages.Site()), json.loads(build_code_map.WAITING.read_text())
    assert [f for f in build_code_map.files() if f not in claimed and f not in waiting] == [], "name it in `source` of the page that explains it"
    assert [f for f in waiting if f in claimed or f not in build_code_map.files()] == [], "take it out of wiki/unclaimed.json"


def glossary(terms):
    site = pages.Site()
    site.write(build_glossary.TERMS, json.dumps(terms))
    build_glossary.make(site)
    return site.read(build_glossary.PAGE)


def test_a_term_with_a_page_is_not_kept_by_hand():
    assert "| Rest pose | every joint at 0 |" in glossary({"Rest pose": "every joint at 0"})
    with pytest.raises(pages.WikiError, match="'Joints' has a page"):
        glossary({"Joints": "how parts move"})


def test_a_term_can_name_the_page_that_tells_more():
    assert "| [[Schemas/index\\|Named set]] | several schemas |" in glossary({"Named set": {"is": "several schemas", "at": "Schemas/index"}})


def test_length_counts_only_prose_by_hand():
    text = ("---\ntitle: x\nsummary: not this\n---\none two [[Some/Page|three]]\n- four\n\n## no\nfive\n"
            "<!-- children -->\n- not this\n<!-- /children -->\nsix\n| no | no |\n")
    assert check_length.measure(text) == (6, 4, False)
    assert check_length.measure("a\n```json\nno no no\n```\nb c\n") == (3, 2, True)


@pytest.mark.skipif(not shutil.which("node"), reason="needs node")
def test_the_plugin_that_colours_json():
    done = subprocess.run(["node", "--test"], cwd=ROOT / "wiki" / "plugins" / "cdrf-json", capture_output=True, text=True)
    assert done.returncode == 0, done.stdout


# --- the guides -------------------------------------------------------------------------------------------------------
def test_the_arm_of_writing_a_space_is_valid_and_becomes_a_simulators_file():
    made = mjcf.convert(cdrf.read(ROOT / "examples" / "arm.cdrf"))
    assert made.joints == {"e0/0": ("edges", "e0", "hinge")} and made.drives == {"e0/0": ("edges", "e0", "motor")}


def test_the_hub_of_writing_a_schema_is_valid_and_its_rule_counts_cables():
    path = ROOT / "examples" / "wiring" / "hub.cdrf"
    assert cdrf.check(path) == []
    raw = json.loads(path.read_text())
    raw["space"]["node_types"]["Hub"]["wiring"]["sockets"] = 3
    raw["robots"]["pair"]["space"]["hash"] = cdrf.space_hash(raw["space"], base=path.parent)
    assert cdrf.check(raw, base=path.parent) == ["/robots/pair/nodes/h: 4 cables, but 3 sockets"]


@pytest.mark.parametrize("constraint, holds", [
    ({"expr": 'len(graph.nodes(["Knee"])) <= 6'}, True), ({"expr": 'len(graph.nodes(["Knee"])) <= 2'}, False),
    ({"expr": 'sum([n.feature("length") for n in graph.nodes(["Knee"])]) <= 0.3'}, True),
    ({"expr": 'sum([n.feature("length") for n in graph.nodes(["Knee"])]) <= 0.1'}, False),
    ({"on": {"edge": ["knee_knee"]}, "expr": "lower.length <= upper.length"}, True),
    ({"on": {"edge": ["knee_knee"]}, "expr": "lower.length < upper.length / 2"}, False)])
def test_the_constraints_of_writing_a_space_work_on_the_walker(constraint, holds):
    raw = json.loads((ROOT / "examples" / "walker.cdrf").read_text())
    raw["space"]["constraints"].append({**constraint, "description": "a rule"})
    raw["robots"]["walker"]["space"]["hash"] = cdrf.space_hash(raw["space"])
    assert (cdrf.check(raw) == []) is holds


def test_the_sidecar_shown_is_the_walkers():
    """The page shows part of a file that no run keeps, so it is typed in."""
    page = (ROOT / "wiki" / "content" / "Converters" / "MJCF.md").read_text()
    shown = page.split("## The sidecar")[1].split("```json\n")[1].split("```")[0]
    whole = mjcf.convert(cdrf.read(ROOT / "examples" / "walker.cdrf")).sidecar
    part = json.loads(re.sub(r",\s*…", "", shown))
    assert all(entry in whole["report"] for entry in part.pop("report"))
    assert part.pop("features")["nodes"]["l0"] == whole["features"]["nodes"]["l0"]
    assert part == {k: whole[k] for k in part}
