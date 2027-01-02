"""Write the page of the `cdrf` command from its parser.

    python3 wiki/build_commands.py [--check]

`Guides/Command line.md` has the region `commands`: each command with its arguments and their help, as `cdrf.cli.parser` defines
them, and the exit codes. Anything written by hand above it stays. Needs the Python packages `cdrf` needs.
"""
from __future__ import annotations

import argparse
import sys

import pages
from pages import plain, table

sys.path.insert(0, str(pages.ROOT / "src"))

from cdrf.cli import EXIT_CODES, parser  # noqa: E402

PAGE = pages.CONTENT / "Guides" / "Command line.md"


def _value(a: argparse.Action) -> str:
    """What stands for an argument's value."""
    return a.metavar or (next(iter(a.choices)) if a.choices and len(a.choices) == 1 else "|".join(a.choices) if a.choices else a.dest.upper())


def _usage(command: str, actions: list[argparse.Action]) -> str:
    """The command as one types it. Made here, since what argparse prints differs between versions of Python."""
    out = [command]
    for a in sorted(actions, key=lambda a: bool(a.option_strings)):
        text = a.option_strings[0] + (f" {_value(a)}" if a.nargs != 0 else "") if a.option_strings else _value(a)
        out.append(text if a.required else f"[{text}]")
    return " ".join(out)


def make(site: pages.Site) -> None:
    top = parser()
    commands = next(a for a in top._actions if isinstance(a, argparse._SubParsersAction))  # argparse has no public way to ask
    out = [] if site.has(PAGE) and pages.by_hand(site.read(PAGE), ["commands"]).strip() else [plain(top.description), ""]
    out += table(["Command", "What it does"], [[f"[[#{top.prog} {n}|{top.prog} {n}]]", plain(p.description)] for n, p in commands.choices.items()]) + [""]
    for n, p in commands.choices.items():
        actions = [a for a in p._actions if not isinstance(a, argparse._HelpAction)]
        rows = [[" or ".join(f"`{o}`" for o in a.option_strings) or f"`{_value(a)}`", "yes" if a.required else "no",
                 plain(a.help or "") + (f" (`{'`, `'.join(a.choices)}`)" if a.choices else "")] for a in actions]
        out += [f"## {top.prog} {n}", plain(p.description[:1].upper() + p.description[1:]) + ".", "", "```bash", _usage(f"{top.prog} {n}", actions), "```", "",
                *table(["Argument", "Needed", "What it is"], rows), ""]
    out += ["## Exit codes", *table(["Code", "Means"], [[str(c), plain(text)] for c, text in EXIT_CODES.items()])]
    front = {"title": "Command line", "summary": "The `cdrf` command checks, hashes, converts and summarises CDRF files without any Python.",
             "source": ["src/cdrf/cli.py"]}
    pages.write_page(site, PAGE, front, "commands", "build_commands.py", "\n".join(out))


if __name__ == "__main__":
    sys.exit(pages.main(make))
