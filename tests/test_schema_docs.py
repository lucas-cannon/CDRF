"""The standard schemas explain themselves: the wiki's page of each is made from its descriptions and docstrings."""
import ast

import pytest

import cdrf

SCHEMAS = cdrf.standard_schemas()


@pytest.mark.parametrize("name", SCHEMAS)
def test_everything_a_schema_defines_has_a_description(name):
    raw = SCHEMAS[name].raw
    parts = {f"kinds.{k}": d for k, d in raw.get("kinds", {}).items()}
    for t, d in raw.get("value_types", {}).items():
        parts[f"value_types.{t}"] = d
        parts |= {f"value_types.{t}.{entry}": e for entry, e in d.get("class", {}).items()}
    for target, fields in raw.get("on", {}).items():
        parts |= {f"on.{target}.{f}": d for f, d in fields.items()}
    # a field may be written as its type alone, which leaves no place for a description
    assert [at for at, d in parts.items() if not (isinstance(d, dict) and d.get("description", "").strip())] == []


@pytest.mark.parametrize("name", [n for n, s in SCHEMAS.items() if s.source])
def test_every_function_a_schema_names_has_a_docstring(name):
    """Its rules, its value types' checks, and what expressions may call. Python reads the Starlark here, as the core does to
    check it."""
    s = SCHEMAS[name]
    named = {check for _, check, _ in s.rules} | {d["check"] for d in s.value_types.values() if "check" in d} | set(s.functions)
    docs = {f.name: ast.get_docstring(f) for f in ast.parse(s.source.text()).body if isinstance(f, ast.FunctionDef)}
    assert sorted(f for f in named if not (docs[f] or "").strip()) == []
