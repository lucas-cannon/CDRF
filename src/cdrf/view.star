# What Starlark reads of a robot (SPEC §16). `_cdrf_ask` is the core's callback; `ref` says which element is meant.
def _cdrf_view(ref):
    """What a rule or function gets as x: the element, robot or space that ref names."""
    return struct(
        id=ref["id"],
        section=ref["section"],
        type=lambda: _cdrf_view_or_none(_cdrf_ask("type", ref)),
        robot=lambda: _cdrf_view(_cdrf_ask("robot", ref)),
        space=lambda: _cdrf_view(_cdrf_ask("space", ref)),
        feature=lambda name, **fallback: _cdrf_ask("feature", ref, name, **fallback),
        parameter=lambda name: _cdrf_ask("parameter", ref, name),
        field=lambda name, **fallback: _cdrf_ask("field", ref, name, **fallback),
        elements=lambda section, types=None: [_cdrf_view(r) for r in _cdrf_ask("elements", ref, section, types)],
        element=lambda section, id: _cdrf_view(_cdrf_ask("element", ref, section, id)),
    )

def _cdrf_view_or_none(ref):
    """The same, or None when ref is None, as the type of a robot is."""
    return None if ref == None else _cdrf_view(ref)

