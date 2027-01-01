"""SPEC.md is generated from the wiki's Reference pages, the page Schema map from the schemas, and one page shows the walker of
format 4.0 in full; all must match."""
import runpy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_spec_matches_reference_pages():
    build = runpy.run_path(str(ROOT / "wiki" / "build_spec.py"))["build"]
    assert (ROOT / "SPEC.md").read_text() == build(), "SPEC.md is stale: run python3 wiki/build_spec.py"


def test_complete_example_is_the_walker():
    page = (ROOT / "wiki" / "content" / "Complete example.md").read_text()
    walker = (ROOT / "old" / "walker.cdrf").read_text().strip()
    assert f"```json\n{walker}\n```" in page, "Complete example.md is stale: paste in old/walker.cdrf"


def test_schema_map_matches_the_schemas():
    made = runpy.run_path(str(ROOT / "wiki" / "build_schema_map.py"))
    assert made["PAGE"].read_text(encoding="utf-8") == made["build"](), "Schema map.md is stale: run python3 wiki/build_schema_map.py"
