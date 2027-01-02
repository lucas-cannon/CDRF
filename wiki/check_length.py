"""Say which pages have grown into a wall of text.

    python3 wiki/check_length.py

For each page with hand-written text: how many words of prose it has, the longest run of them with no heading, table, code block or
diagram between, and whether it has a diagram or a snippet at all. It is a guide, not a rule: it always exits 0. Generated
regions don't count as prose, and the specification (`Reference/`, `Specification/`) is left out.
"""
from __future__ import annotations

import re
import sys

import pages

PROSE = 300  # words of prose on a page
RUN = 120  # words with nothing between them
LEFT_OUT = ("Reference", "Specification")


def measure(text: str) -> tuple[int, int, bool]:
    """A page's words of prose, the longest run of them, and whether it has a diagram, a picture or a snippet."""
    text = re.sub(r"\A---\n.*?^---\n", "", text, flags=re.S | re.M)
    for name in pages.REGIONS:
        text = pages.fill(text, name, lambda r: "")  # the markers stay, and break a run
    shows, fence, words, run, longest = "<!-- snippet" in text or "<!-- map" in text, "", 0, 0, 0
    for line in text.splitlines():
        line = line.strip()
        if fence or line.startswith(("```", "~~~")):
            shows, run = True, 0
            fence = "" if fence and line == fence else fence or line[:3]
        elif line.startswith(("#", "|", "<", "![")):
            shows, run = shows or line.startswith(("<svg", "<img", "![")), 0
        else:
            said = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", line)  # a link is the words it shows
            n = len(re.findall(r"[^\W_][^\s]*", said))
            words, run = words + n, run + n
            longest = max(longest, run)
    return words, longest, shows


def main() -> int:
    site, rows = pages.Site(), []
    for p in site.pages():
        if p.relative_to(pages.CONTENT).parts[0] in LEFT_OUT:
            continue
        words, run, shows = measure(site.read(p))
        notes = [f"{words} words of prose (over {PROSE})"] * (words > PROSE) + [f"a run of {run} words (over {RUN})"] * (run > RUN)
        notes += ["no diagram and no snippet"] * (words > 0 and not shows)
        if notes:
            rows.append((-words, f"{p.relative_to(pages.CONTENT)}: {', '.join(notes)}"))
    for _, row in sorted(rows):
        print(row)
    print(f"{len(rows)} of {len(site.pages())} pages to look at; this is a guide, not a rule")
    return 0


if __name__ == "__main__":
    sys.exit(main())
