"""Write the page of the Python package from what it exports.

    python3 wiki/build_api.py [--check]

`Guides/Python API.md` has the region `api`: each name in `cdrf.__all__`, with its parameters and the first sentence of its
docstring, under the module it comes from. An export without a docstring is an error: write one there. Anything written by hand
above the region stays. Needs the Python packages `cdrf` needs.
"""
from __future__ import annotations

import ast
import inspect
import sys

import pages
from pages import WikiError, plain, sentence, table

sys.path.insert(0, str(pages.ROOT / "src"))

import cdrf  # noqa: E402

PAGE = pages.CONTENT / "Guides" / "Python API.md"
PACKAGE = pages.ROOT / "src" / "cdrf"


def _tree(module: str) -> ast.Module:
    return ast.parse((PACKAGE / f"{module.replace('.', '/')}.py").read_text(encoding="utf-8"))


def origins() -> dict[str, str]:
    """Each export → the module it comes from, as `cdrf/__init__.py` imports it."""
    return {a.asname or a.name: n.module for n in _tree("__init__").body if isinstance(n, ast.ImportFrom) for a in n.names}


def constant(module: str, name: str) -> str:
    """The text that stands under a constant."""
    body = _tree(module).body
    for n, after in zip(body, body[1:]):
        if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == name and isinstance(after, ast.Expr) and isinstance(after.value, ast.Constant):
            return after.value.value
    return ""


def call(name: str, thing) -> str:
    """How to call it: the names of its parameters, with their defaults."""
    try:
        parameters = inspect.signature(thing).parameters.values()
    except (TypeError, ValueError):  # an exception that takes what every exception takes
        return name
    out = []
    for p in parameters:
        text = {p.VAR_POSITIONAL: "*", p.VAR_KEYWORD: "**"}.get(p.kind, "") + p.name
        # a default that is made for each call has no value to show
        out.append(text if p.default is p.empty else f"{text}=…" if "<" in repr(p.default) else f"{text}={p.default!r}")
    return f"{name}({', '.join(out)})"


def make(site: pages.Site) -> None:
    modules: dict[str, list[list[str]]] = {}
    come_from = origins()
    for name in cdrf.__all__:
        thing, module = getattr(cdrf, name), come_from[name]
        if callable(thing):
            said, text = thing.__doc__ if not inspect.isclass(thing) else thing.__dict__.get("__doc__"), call(name, thing)
            if said and said.startswith(f"{name}("):
                said = None  # a dataclass makes this one up
        else:
            said, text = constant(module, name), f"{name} = {thing!r}"
        if not (said or "").strip():
            raise WikiError(f"cdrf.{name} has no docstring: write one in src/cdrf/{module.replace('.', '/')}.py")
        modules.setdefault(module, []).append([f"`{text}`", plain(sentence(said))])
    out = ["Everything here is a name in the package: `cdrf.read`, `cdrf.Model`.", ""]
    for module, rows in modules.items():
        out += [f"## {module}", plain(sentence(ast.get_docstring(_tree(module)))), "", *table(["Name", "What it is"], rows), ""]
    front = {"title": "Python API", "summary": "What `import cdrf` gives: each name it exports, with its parameters and what it does.",
             "source": ["src/cdrf/__init__.py"]}
    pages.write_page(site, PAGE, front, "api", "build_api.py", "\n".join(out))


if __name__ == "__main__":
    sys.exit(pages.main(make))
