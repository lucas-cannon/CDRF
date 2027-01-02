"""The page that explains the walker, piece by piece. That it shows the file as it is now is checked in test_wiki.py."""
import re
import sys

from newform import ROOT

sys.path.insert(0, str(ROOT / "wiki"))

import build_snippets  # noqa: E402


def test_the_complete_example_explains_pieces_of_the_walker():
    page = (ROOT / "wiki" / "content" / "Complete example.md").read_text()
    assert "<!-- snippet: examples/walker.cdrf -->" in page, "it shows the whole file"
    paths = re.findall(r"^\| `([^`]+)` \|", page, re.M)
    assert paths[0] == "{ }" and len(paths) > 40
    walker = build_snippets.load(ROOT / "examples" / "walker.cdrf")
    for path in paths[1:]:
        build_snippets.part(walker, path)  # fails when the file has no such piece
