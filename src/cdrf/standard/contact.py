"""How each shape touches (SPEC §24.2): what is stated for the shape, else what its material says."""
from __future__ import annotations


def surfaces(x) -> dict:
    """The derived field `contact.surfaces`: one entry for each shape with a material or a surface of its own."""
    made = x.field("materials.shapes", default={})
    own = x.field("contact.shapes", default={})
    out = {}
    for shape in {**made, **own}:
        base = x.element("material_types", made[shape]["material"]).field("contact.surface", default={}) if shape in made else {}
        out[shape] = {**base, **{k: v for k, v in own.get(shape, {}).items() if v is not None}}
    return out
