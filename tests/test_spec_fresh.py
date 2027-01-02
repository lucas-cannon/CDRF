"""One page shows the walker of format 4.0 in full, and must match it. What is generated is checked in test_wiki.py."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_complete_example_is_the_walker():
    page = (ROOT / "wiki" / "content" / "Complete example.md").read_text()
    walker = (ROOT / "old" / "walker.cdrf").read_text().strip()
    assert f"```json\n{walker}\n```" in page, "Complete example.md is stale: paste in old/walker.cdrf"
