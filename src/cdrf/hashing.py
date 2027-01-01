"""The space hash (SPEC §12): the space's data with everything that equals its default left out, serialised by RFC 8785
and hashed with SHA-256."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Optional

import rfc8785

from .problems import Unavailable, table
from .schemas import FieldSpec, Reading, Schema, Type


def _same(a, b) -> bool:
    return rfc8785.dumps(a) == rfc8785.dumps(b)


def _value(known: dict, t: Type, v):
    """`v` with every entry of a class that equals its default left out, at any depth."""
    if t.kind == "value":
        d = known[t.owner].value_types[t.name]
        return _value(known, d["is"].type, v) if "is" in d else _fields(known, d["class"], v)
    if t.kind in ("list", "array") and isinstance(v, list):
        return [_value(known, t.of, x) for x in v]
    if t.kind == "map" and isinstance(v, dict):
        return {k: _value(known, t.of, x) for k, x in v.items()}
    return v


def _fields(known: dict, specs: dict[str, FieldSpec], block):
    if not isinstance(block, dict):
        return block
    out = {}
    for name, v in block.items():
        spec = specs.get(name)
        if spec is None:
            out[name] = v
        elif isinstance(v, dict) and set(v) == {"$free"}:
            out[name] = {"$free": _described(v["$free"])}
        else:
            v = _value(known, spec.type, v)
            if not (spec.has_default and _same(v, _value(known, spec.type, spec.default))):
                out[name] = v
    return out


def _described(d):
    return {k: v for k, v in d.items() if k != "description"} if isinstance(d, dict) else d


def unknown(schemas: Reading) -> list[str]:
    """The schemas a space names that have no definition here, by name. Their defaults are unknown, so the space hash is too."""
    return sorted(n for n in schemas.in_space if n not in schemas.known)


def canonical(space: dict, schemas: Reading) -> dict:
    """What the hash of `space` covers: the data of the schemas there are definitions of. Those there are none of are
    under `left_out`, which no whole canonical form has."""
    known: dict[str, Schema] = schemas.known
    out = {"name": space.get("name"), "schemas": {n: v[0] for n, v in schemas.in_space.items() if n in known}}
    if left_out := unknown(schemas):
        out["left_out"] = {n: schemas.in_space[n][0] for n in left_out}
    for key in ("files", "parameters", "constraints"):
        v = space.get(key)
        if v:
            out[key] = ([_described(c) for c in v] if isinstance(v, list) else
                        {k: _described(d) for k, d in v.items()} if isinstance(v, dict) else v)
    for s in known.values():
        if s.name in space:
            out[s.name] = _fields(known, s.on.get("space", {}), space[s.name])
        for kind in s.kinds.values():
            types = {}
            for name, raw in table(space.get(kind["types"])).items():
                t, raw = types.setdefault(name, {}), table(raw)
                if table(raw.get("features")):
                    t["features"] = {f: _described(d) for f, d in raw["features"].items()}
                for other in known.values():
                    if other.name in raw:
                        block = _fields(known, other.on.get(kind["types"], {}), raw[other.name])
                        if block or other is not s:  # a kind's own schema applies whether or not its block is written
                            t[other.name] = block
            if types:
                out[kind["types"]] = types
    return out


def _digest(space: dict, schemas: Reading) -> str:
    return "sha256:" + hashlib.sha256(rfc8785.dumps(canonical(space, schemas))).hexdigest()


def space_hash(space: dict, schemas: Reading) -> str:
    """Raises `Unavailable` when a schema the space names has no definition here: see `partial_hash`."""
    if left_out := unknown(schemas):
        raise Unavailable("the space hash", left_out[0], "and there is no definition of it here")
    return _digest(space, schemas)


@dataclass(frozen=True)
class PartialHash:
    """The hash of the part of a space that a reader knows (SPEC §12, rule 7). It is not the space hash, and never equals one.

    - `text`: `partial:sha256:…`.
    - `left_out`: the schemas the space names that the reader has no definition of, by name.
    """
    text: str
    left_out: tuple[str, ...]

    def __str__(self) -> str:
        return f"{self.text} (not the space hash: it leaves out {', '.join(self.left_out)})"


def partial_hash(space: dict, schemas: Reading) -> Optional[PartialHash]:
    """`None` when nothing is left out: the space hash is known then."""
    left_out = unknown(schemas)
    return PartialHash("partial:" + _digest(space, schemas), tuple(left_out)) if left_out else None
