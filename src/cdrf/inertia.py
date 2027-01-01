"""Mass properties of uniform solids (SPEC §25.2)."""
from __future__ import annotations

import io
import math
from dataclasses import dataclass
from functools import lru_cache
from typing import Optional

from .frames import Mat, Tf, Vec, matmul, transpose


@dataclass(frozen=True)
class MassProps:
    """Mass `mass` kg, centre of mass `com` and inertia `inertia` about `com`, both in one frame's axes."""
    mass: float
    com: Vec
    inertia: Mat


def tensor(ixx: float, iyy: float, izz: float, ixy: float = 0.0, ixz: float = 0.0, iyz: float = 0.0) -> Mat:
    """The symmetric inertia matrix from its six entries."""
    return [[ixx, ixy, ixz], [ixy, iyy, iyz], [ixz, iyz, izz]]


def entries(i: Mat) -> dict[str, float]:
    """`{"ixx": …, …}` from a symmetric matrix."""
    return {"ixx": i[0][0], "iyy": i[1][1], "izz": i[2][2], "ixy": i[0][1], "ixz": i[0][2], "iyz": i[1][2]}


def _cube(r: float) -> float:
    """`r ** 3`, and infinite where that raises: the value is then refused where it is checked."""
    try:
        return r ** 3
    except OverflowError:
        return math.inf


def primitive(kind: str, dims: dict, density: float) -> MassProps:
    """A uniform solid in its own frame (centred; cylinder and capsule axes along z).

    - `kind`: `box`, `sphere`, `cylinder`, `capsule` or `ellipsoid`.
    - `dims`: `size`, `radius`, `length` or `radii` as in SPEC §19.2.
    - `density`: kg/m³.
    """
    z = (0.0, 0.0, 0.0)
    if kind == "box":
        x, y, h = dims["size"]
        m = density * x * y * h
        return MassProps(m, z, tensor(m * (y * y + h * h) / 12, m * (x * x + h * h) / 12, m * (x * x + y * y) / 12))
    if kind == "sphere":
        r = dims["radius"]
        m = density * 4 / 3 * math.pi * _cube(r)
        return MassProps(m, z, tensor(*(0.4 * m * r * r,) * 3))
    if kind == "ellipsoid":
        a, b, c = dims["radii"]
        m = density * 4 / 3 * math.pi * a * b * c
        return MassProps(m, z, tensor(m * (b * b + c * c) / 5, m * (a * a + c * c) / 5, m * (a * a + b * b) / 5))
    r, h = dims["radius"], dims["length"]
    mc = density * math.pi * r * r * h
    if kind == "cylinder":
        side = mc * (3 * r * r + h * h) / 12
        return MassProps(mc, z, tensor(side, side, mc * r * r / 2))
    if kind != "capsule":
        raise ValueError(f"no solid formula for {kind!r}")
    ms = density * 4 / 3 * math.pi * _cube(r)  # the two caps make one sphere
    # each hemisphere's COM is 3r/8 from its flat face; the flat face sits h/2 from the centre
    cap_side = ms * (0.4 * r * r) / 2 * 2 - ms * (3 * r / 8) ** 2 + ms * (h / 2 + 3 * r / 8) ** 2
    side = mc * (3 * r * r + h * h) / 12 + cap_side
    return MassProps(mc + ms, z, tensor(side, side, mc * r * r / 2 + 0.4 * ms * r * r))


def corners(data: bytes, kind: str):
    """The corners of every triangle of a mesh, three rows each, as a numpy array; `None` when it can't be read.

    Only where they are, since a look may need libraries that are not installed.
    """
    import numpy as np
    import trimesh
    try:
        scene = trimesh.load_scene(io.BytesIO(data), file_type=kind)
        return np.concatenate([trimesh.transform_points(scene.geometry[name].triangles.reshape(-1, 3), place)
                               for place, name in (scene.graph[node] for node in scene.graph.nodes_geometry)])
    except Exception:  # the library raises whatever its parsers do
        return None


@lru_cache(maxsize=256)
def mesh(data: bytes, kind: str, hull: bool) -> Optional[MassProps]:
    """A mesh filled at density 1, in its own frame; `None` when it has no inside or can't be read.

    - `data`, `kind`: the file's contents and its extension, such as `stl`.
    - `hull`: fill its convex hull. Otherwise the mesh itself, which must be closed, with its triangles facing outward.
    """
    import numpy as np
    import trimesh
    points = corners(data, kind)
    if points is None:
        return None
    try:
        m = trimesh.Trimesh(points, np.arange(len(points)).reshape(-1, 3))  # which merges corners in one place
        if hull:
            m = m.convex_hull
        if not m.is_volume:  # closed, wound one way, and not inside out
            return None
    except Exception:  # as above
        return None
    m.density = 1.0
    return MassProps(float(m.mass), tuple(float(c) for c in m.center_mass),
                     [[float(c) for c in r] for r in m.moment_inertia])


def of_density(mp: MassProps, density: float) -> MassProps:
    """`mp`, worked out at density 1, at another."""
    return MassProps(mp.mass * density, mp.com, [[c * density for c in r] for r in mp.inertia])


def transformed(mp: MassProps, tf: Tf) -> MassProps:
    """`mp` given in a frame `tf` maps into the parent frame."""
    return MassProps(mp.mass, tf.apply(mp.com), matmul(matmul(tf.R, mp.inertia), transpose(tf.R)))


def combine(parts: list[MassProps]) -> MassProps:
    """The sum of several bodies in one frame, inertia about the combined COM (parallel axis)."""
    m = sum(p.mass for p in parts)
    com = tuple(sum(p.mass * p.com[i] for p in parts) / m for i in range(3))
    out = [[0.0] * 3 for _ in range(3)]
    for p in parts:
        d = [p.com[i] - com[i] for i in range(3)]
        dd = sum(c * c for c in d)
        for r in range(3):
            for c in range(3):
                out[r][c] += p.inertia[r][c] + p.mass * ((dd if r == c else 0.0) - d[r] * d[c])
    return MassProps(m, com, out)


def stretched(mp: MassProps, scale: Vec) -> MassProps:
    """A body of uniform density after a stretch by `scale` along the axes of its frame; a negative one mirrors it."""
    tr = mp.inertia[0][0] + mp.inertia[1][1] + mp.inertia[2][2]
    k = abs(scale[0] * scale[1] * scale[2])
    second = [[k * scale[r] * scale[c] * ((0.5 * tr if r == c else 0.0) - mp.inertia[r][c]) for c in range(3)] for r in range(3)]
    tr = second[0][0] + second[1][1] + second[2][2]
    return MassProps(k * mp.mass, tuple(s * c for s, c in zip(scale, mp.com)),
                     [[(tr if r == c else 0.0) - second[r][c] for c in range(3)] for r in range(3)])
