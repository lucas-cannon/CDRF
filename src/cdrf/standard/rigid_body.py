"""The mass of a rigid body (SPEC §25.2): as stated, else that of its shapes, filled."""
from __future__ import annotations

from typing import Optional

from .. import inertia as M
from .frames import pose_tf


def inertial(x) -> Optional[dict]:
    """The derived field `rigid_body.inertial`; `None` when there is no telling, which the schema's rule then refuses."""
    solid = x.field("rigid_body.solid", default=None)
    if solid is None:  # not said to be a rigid body
        return None
    total = x.field("mass.total", default=None)
    if total is not None:
        i = x.field("mass.inertia", default=None)
        return _entry(M.MassProps(total, x.field("mass.com"), M.tensor(**i) if i else M.tensor(0.0, 0.0, 0.0)))
    geometry = x.field("shapes.geometry", default={})
    colliders = x.field("collision.shapes", default={})
    parts = []
    for name in colliders if solid == "collision" else x.field("visual.shapes", default={}):
        density = _density(x, name)
        if density is None:
            return None
        hull = solid == "collision" and colliders[name]["convex"] == "hull"
        part = _solid(x, geometry[name], hull, density)
        if part is None:
            return None
        parts.append(part)
    if not parts:
        return None
    return _entry(M.combine(parts) if any(p.mass for p in parts) else M.MassProps(0.0, (0.0, 0.0, 0.0), M.tensor(0.0, 0.0, 0.0)))


def _density(x, shape: str) -> Optional[float]:
    whole = x.field("rigid_body.density", default=None)
    made = x.field("materials.shapes", default={})
    if whole is not None or shape not in made:
        return whole
    return x.element("material_types", made[shape]["material"]).field("materials.density", default=None)


def _solid(x, shape: dict, hull: bool, density: float) -> Optional[M.MassProps]:
    """A shape filled, in the node frame; `None` for a mesh with no inside."""
    (kind, size), = ((k, v) for k, v in shape.items() if k != "pose" and v is not None)
    if kind != "mesh":
        part = M.primitive(kind, size, density)
    else:
        part = M.mesh(x.file(size["file"]), size["file"].rpartition(".")[2].lower(), hull)
        if part is None:
            return None
        part = M.of_density(M.stretched(part, size["scale"]), density)
    return M.transformed(part, pose_tf(shape["pose"]))


def _entry(p: M.MassProps) -> dict:
    return {"mass": p.mass, "com": list(p.com), "inertia": p.inertia}
