"""Helpers for the tests of the new form (CDRF 5.0)."""
import copy
import hashlib
import json
from pathlib import Path

import cdrf
from cdrf.schemas import named_sets
from cdrf.starlark_runtime import ModuleSource

ROOT = Path(__file__).resolve().parents[1]
# Its graph only, so that a schema added to the example changes no test of the core. EXAMPLE has everything there is.
WALKER = json.loads((ROOT / "tests" / "fixtures" / "walker_graph.cdrf").read_text())
EXAMPLE = json.loads((ROOT / "examples" / "walker.cdrf").read_text())
# The example names a set; here its schemas are spelled out, which means the same, so that a test can take one away.
EXAMPLE["space"]["schemas"] = {name: {"version": v} for name, v in named_sets()["rigid_body_sim"]["1.0"].items()}


def schema(name, star=None, code=None, version="1.0", **definition) -> cdrf.Schema:
    """A schema made up for a test, with its Starlark as text and its Python as any object."""
    source = None
    if star is not None:
        definition["starlark"] = f"{name}.star"
        source = ModuleSource(star.encode(), "sha256:" + hashlib.sha256(star.encode()).hexdigest(), f"{name}.star")
    return cdrf.Schema({"schema": name, "version": version, **definition}, source, code)


def edit(data, path, value=...):
    """A copy of `data` with the value at `a|b|c` replaced, or taken out when `value` is left out."""
    data = copy.deepcopy(data)
    *way, last = path.split("|")
    at = data
    for k in way:
        at = at[int(k)] if isinstance(at, list) else at.setdefault(k, {})
    if value is ...:
        del at[last]
    else:
        at[int(last) if isinstance(at, list) else last] = value
    return data


def pinned(data, extra=(), base=None):
    """A copy of `data` whose robots name the space's present hash."""
    data = copy.deepcopy(data)
    ref = {"name": data["space"]["name"], "hash": cdrf.space_hash(data["space"], extra, base)}
    for g in data.get("robots", {}).values():
        g["space"] = ref
    return data


def read(data, extra=(), **options):
    return cdrf.read(pinned(data, extra, options.get("base")), extra=extra, **options)


def problems(data, extra=(), **options) -> str:
    """Every problem of `data`, one a line; empty when it is valid."""
    try:
        data = pinned(data, extra, options.get("base"))
    except (ValueError, KeyError, AttributeError):
        pass  # too broken to hash: read says why
    return "\n".join(cdrf.check(data, extra=extra, **options))


def using(data, *schemas, beside=False, **entry):
    """A copy of `data` that names `schemas`."""
    data = copy.deepcopy(data)
    for s in schemas:
        (data if beside else data["space"]).setdefault("schemas", {})[s.name] = {"version": ".".join(map(str, s.version)), **entry}
    return data


# A kind of element of its own, for a file with no graph: circuit boards that feed each other.
BOARDS = schema("electronics", kinds={"board": {"types": "board_types", "instances": "boards"}},
                on={"board_types": {"power": "real"}, "boards": {"fed_by": {"type": "ref<boards>", "optional": True}}})
NO_GRAPH = using({"cdrf": "5.0", "space": {
    "name": "t/boards",
    "board_types": {"Mcu": {"features": {"volts": {"type": "real", "default": 5, "min": 3, "max": 12}},
                            "electronics": {"power": "${volts * 2}"}}}},
    "robots": {"r": {"boards": {"m0": {"type": "Mcu"},
                                "m1": {"type": "Mcu", "features": {"volts": 12}, "electronics": {"fed_by": "m0"}}}}}}, BOARDS)
