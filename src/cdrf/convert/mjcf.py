"""The MJCF converter (SPEC §11.6): one robot as one MuJoCo model file holding only the robot, plus its sidecar.

Everything is read through the schemas, so it is what the file says once every schema has had its say. Each separate
piece of the robot is a tree of bodies under the world, their frames parallel to the piece's root. Every body's inertial is
written out (`inertiafromgeom="false"`), so MuJoCo's own mesh inertia is never used. Contact and solver settings stay
MuJoCo's defaults unless the file states them. No floor or light: attach the robot to a scene (`MjSpec.attach`, `<include>`).
"""
from __future__ import annotations

import hashlib
import io
import json
import math
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Optional, Union
from xml.sax.saxutils import quoteattr

from .. import inertia as M
from ..frames import Tf
from ..problems import NoFolder
from ..standard.frames import pose_tf
from ._common import STAGE_INERTIA, WORLD, Body, BodyJoint, Out, bodies, check_schemas, exclusions, f, inertial, one_robot, read, sidecar, stage, v

TARGET = "mjcf"
REQUIRES = ("graph", "frames", "rigid_body", "joints")
"""The schemas a file must have. `rigid_body` brings `shapes`, `visual`, `collision`, `mass` and `materials`."""
READS = ("shapes", "visual", "collision", "mass", "materials", "contact", "joint_limits", "joint_dynamics", "springs", "drives",
         "sensors", "rigid_merging", "solver")
"""The schemas it writes besides: what it can of each."""

_FRICTION = {"sliding": 1.0, "torsional": 0.005, "rolling": 0.0001}  # MuJoCo's defaults
_SENSORS = {"touch": {"": "touch"}, "force": {"": "force"}, "torque": {"": "torque"}, "imu": {".acc": "accelerometer", ".gyro": "gyro"},
            "magnetometer": {"": "magnetometer"}, "velocimeter": {"": "velocimeter"}, "frame": {".pos": "framepos", ".quat": "framequat"}}
_INTEGRATORS = {"semi_implicit": "Euler", "implicit": "implicit", "rk4": "RK4"}
_MESHES = (".stl", ".obj", ".msh")  # what MuJoCo reads
_FACES = 200_000  # the most it reads from an STL
_TINY = 1e-15  # kg m²: an inertia it takes for none
_DEPTH = 490  # bodies in a row: its XML reader stops at 500 elements inside each other
_GROUPS = 29  # with the bits of `world` and `default`, all that fit a signed 32-bit number


@dataclass
class MJCF:
    """One converted robot.

    - `xml`: the MJCF file.
    - `roots`: the roots' bodies, one for each separate piece.
    - `body_of`: node id → the body it is in; `nodes`: body → its node ids, the one it is named after first.
    - `joints`: joint name → `(section, id, joint)`, as `cdrf.RobotJoint.key` has it.
    - `drives`: actuator name → `(section, id, drive)`; `gears`: actuator name → its gear, 1 for a position or velocity drive.
    - `geoms`: geom name → `(node id, shape)`.
    - `sensors`: sensor name → `(node id, sensor)`; an imu or frame gives two (`.acc`/`.gyro`, `.pos`/`.quat`).
    - `assets`: path in the file → the mesh's contents, written by `save`.
    - `sidecar`: SPEC §11.5.
    """
    xml: str
    roots: list[str]
    body_of: dict[str, str]
    nodes: dict[str, list[str]]
    joints: dict[str, tuple[str, str, str]]
    drives: dict[str, tuple[str, str, str]]
    gears: dict[str, float]
    geoms: dict[str, tuple[str, str]]
    sensors: dict[str, tuple[str, str]]
    assets: dict[str, bytes]
    sidecar: dict


def convert(robot, strict: bool = False, keep_bodies: bool = False) -> MJCF:
    """Convert a robot to MJCF.

    - `robot`: a robot of a file that was read, or that file when it holds one.
    - `strict`: refuse anything MJCF would drop or emulate, instead of reporting it.
    - `keep_bodies`: every node that is a body in the file is its own MuJoCo body, even where it can't move, and a body has
      all its joints in itself, with no stage bodies between them.

    Raises `ValidationError` naming every refusal: a schema it needs or doesn't know, a loop, an anchored node that is not a
    root, a mesh MuJoCo can't read.
    """
    robot, out = one_robot(robot), Out(strict)
    check_schemas(robot.model, "MJCF", REQUIRES, READS, out)
    return _Writer(robot, out, keep_bodies).written()


def _range(lo: float, hi: float) -> str:
    """A range MuJoCo keeps: it ignores one whose ends are equal, so that one is made 1e-9 wide, downwards."""
    return v((lo - 1e-9 * max(1.0, abs(lo)) if lo == hi else lo, hi))


def _place(tf: Tf, turned: bool = True) -> str:
    """`pos` and `quat`; with `turned` false, no `quat` where there is no turn."""
    x, y, z, w = tf.quat
    return f'pos="{v(tf.p)}"' + (f' quat="{v((w, x, y, z))}"' if turned or not tf.close(Tf(p=tf.p)) else "")


class _Writer:
    """The parts of one file as they are written."""

    def __init__(self, robot, out: Out, keep: bool):
        self.robot, self.out, self.keep = robot, out, keep
        self.tree = bodies(robot, "MJCF", out, keep)
        self.assets: dict[str, bytes] = {}
        self.meshes: dict[tuple, str] = {}  # (path, scale) → asset name
        self.asset_xml: list[str] = []
        self.actuator_xml: list[str] = []
        self.sensor_xml: list[str] = []
        self.joints, self.drives, self.gears, self.geoms, self.sensors = {}, {}, {}, {}, {}
        self.looks = {n.id: n.type.field("visual.shapes", default={}) for n in robot.elements("nodes")}
        self.bits = self._bits()

    def written(self) -> MJCF:
        t, out, space = self.tree, self.out, self.robot.space
        if "world" in t.body:
            out.refuse("nodes/world", "MuJoCo keeps the name 'world' for the world")
        for b in t.body.values():
            for j in sorted(b.joints, key=lambda j: j.name):
                if j.start:
                    out.note(j.where, f"initial {j.start}; the file starts at 0", "dropped")
        for h in self.robot.elements("hyperedges"):
            out.note(f"hyperedges/{h.id}", "a hyperedge: the converter writes none", "dropped")
        loose = [r for r in t.roots if t.anchors[r] is None]
        for r in loose[1:]:
            out.note(f"nodes/{r}", f"starts at the world's origin, as {loose[0]} does", "default")
        world = [line for r in t.roots for line in self._body(t.body[r], 2)]
        exclude = exclusions(t, self._skips, out)
        option = self._option()
        out.check()
        group = ' group="3"' if any(self.looks.values()) else ""
        parts = [f'<mujoco model="{t.roots[0] if t.roots else self.robot.id}">',
                 '  <compiler angle="radian" inertiafromgeom="false" autolimits="true"/>', *option, "  <default>",
                 f'    <default class="collision"><geom{group}/></default>',
                 '    <default class="visual"><geom contype="0" conaffinity="0" group="1"/></default>', "  </default>"]
        for tag, lines in (("asset", self.asset_xml), ("worldbody", world),
                           ("contact", [f'    <exclude body1="{a}" body2="{b}"/>' for a, b in exclude]),
                           ("actuator", self.actuator_xml), ("sensor", self.sensor_xml)):
            if lines or tag == "worldbody":
                parts += [f"  <{tag}>", *lines, f"  </{tag}>"]
        return MJCF("\n".join([*parts, "</mujoco>"]), list(t.roots), dict(t.body_of), {n: list(b.nodes) for n, b in t.body.items()},
                    self.joints, self.drives, self.gears, self.geoms, self.sensors, self.assets, sidecar(self.robot, TARGET, out))

    def _option(self) -> list[str]:
        """`<option>`, when the space states any of it. Gravity and the like are the scene's."""
        space = self.robot.space
        attrs = []
        if (step := read(space, "solver.timestep")) is not None:
            attrs.append(f'timestep="{f(step)}"')
        if (how := read(space, "solver.integrator")) is not None:
            attrs.append(f'integrator="{_INTEGRATORS[how]}"')
        if (most := read(space, "solver.iterations")) is not None:
            attrs.append(f'iterations="{most}"')
        return [f'  <option {" ".join(attrs)}/>'] if attrs else []

    # --- bodies ---
    def _body(self, b: Body, depth: int) -> list[str]:
        """A body, what hangs from it, and a stage body around it for every joint but its last."""
        t, out = self.tree, self.out
        anchor = t.anchors.get(b.name)
        parent = t.body[b.parent].frame.p if b.parent is not None else (0.0, 0.0, 0.0)
        at = anchor if anchor is not None else Tf(p=tuple(x - y for x, y in zip(b.frame.p, parent)))
        stages = [] if self.keep else b.joints[:-1]
        lines, ind = [], "  " * depth
        for j in stages:
            mass, i = stage(self.robot.space, b.where, out)
            lines += [f'{ind}<body name="{j.name}.stage" {_place(at, turned=False)}>', f"{ind}  {self._joint(j)}",
                      f'{ind}  <inertial pos="0.0 0.0 0.0" mass="{f(mass)}" diaginertia="{v((i, i, i))}"/>']
            at, ind = Tf(), ind + "  "
        inner = ind + "  "
        if depth + len(stages) > _DEPTH:
            out.refuse(b.where, f"more than {_DEPTH} bodies in a row, stages included; MuJoCo cannot read that")
            return []
        lines.append(f'{ind}<body name="{b.name}" {_place(at, turned=False)}>')
        if b.parent is None and anchor is None:
            lines.append(f"{inner}<freejoint/>")
        lines += [inner + self._joint(j) for j in b.joints[len(stages):]]
        lines += [inner + x for x in self._inertial(b)]
        for n, tf in b.nodes.items():
            lines += [inner + x for x in self._geoms(n, tf)]
        for n, tf in b.nodes.items():
            lines += [inner + x for x in self._sites(b, n, tf)]
        for c in b.children:
            lines += self._body(t.body[c], depth + len(stages) + 1)
        return lines + [f'{"  " * (depth + k)}</body>' for k in range(len(stages), -1, -1)]

    def _inertial(self, b: Body) -> list[str]:
        m = inertial(b, self.robot, self.out)
        if m is None:
            if self.keep:
                return []  # massless, as in the file; MuJoCo checks that whatever moves has mass
            mass, i = stage(self.robot.space, b.where, self.out)
            return [f'<inertial pos="0.0 0.0 0.0" mass="{f(mass)}" diaginertia="{v((i, i, i))}"/>']
        e = M.entries(self._solid_inertia(b, m))
        diagonal = all(e[k] == 0 for k in ("ixy", "ixz", "iyz"))
        tensor = (f'diaginertia="{v(e[k] for k in ("ixx", "iyy", "izz"))}"' if diagonal else
                  f'fullinertia="{v(e[k] for k in ("ixx", "iyy", "izz", "ixy", "ixz", "iyz"))}"')
        return [f'<inertial pos="{v(m.com)}" mass="{f(m.mass)}" {tensor}/>']

    def _solid_inertia(self, b: Body, m: M.MassProps) -> list:
        """The inertia of a body, or the nearest that MuJoCo takes: about each principal axis more than 0, and about none more
        than about the other two together. A thin plate can miss that by a rounding, and a point mass has none at all."""
        import numpy as np
        about, axes = np.linalg.eigh(np.array(m.inertia, dtype=float))  # smallest first
        if about[0] > _TINY and about[0] + about[1] > about[2] * (1 + 1e-10):
            return m.inertia
        if about[0] <= _TINY:
            self.out.note(b.where, f"an inertia of 0 about some axis; MuJoCo needs more, and gets {STAGE_INERTIA} kg m²", "default")
            about = np.where(about <= _TINY, STAGE_INERTIA, about)
            about.sort()
        about[2] = min(about[2], (about[0] + about[1]) * (1 - 1e-10))
        if not any(m.inertia[r][c] for r in range(3) for c in range(3) if r != c):
            order = np.argsort(np.argsort(np.diag(m.inertia), kind="stable"), kind="stable")
            return np.diag(about[order]).tolist()
        whole = axes @ np.diag(about) @ axes.T
        return ((whole + whole.T) / 2).tolist()

    # --- joints and drives ---
    def _joint(self, j: BodyJoint) -> str:
        attrs = [f'name="{j.name}"', f'type="{"slide" if j.joint.type == "prismatic" else "hinge"}"', f'pos="{v(j.origin)}"',
                 f'axis="{v(j.axis)}"']
        if (limits := j.get("joint_limits.limits")) is not None:
            attrs.append(f'range="{_range(*limits)}"')
        spring = j.get("springs.joints") or {}
        for attr, x in (("stiffness", spring.get("stiffness")), ("springref", spring.get("rest")), ("damping", j.get("joint_dynamics.damping")),
                        ("frictionloss", j.get("joint_dynamics.friction")), ("armature", j.get("joint_dynamics.armature"))):
            if x:
                attrs.append(f'{attr}="{f(x)}"')
        if (effort := j.get("joint_limits.effort")) is not None:
            attrs.append(f'actuatorfrcrange="{_range(-effort, effort)}"')
        if j.get("joint_limits.velocity") is not None:
            self.out.note(j.where, "a velocity limit; MuJoCo has none", "dropped")
        self.joints[j.name] = j.joint.key
        for name, d in read(j.of, "drives.drives", {}).items():
            if d["joint"] == j.joint.name:
                self._drive(j, name, d)
        return f'<joint {" ".join(attrs)}/>'

    def _drive(self, j: BodyJoint, name: str, d: dict) -> None:
        """A drive as an actuator named after its joint, or a report of why it isn't written."""
        where = f"{j.of.section}/{j.of.id}/drives/{name}"

        def dropped(what: str) -> None:
            self.out.note(where, what, "dropped")
        control, gains = d["control"], {k: x for k, x in (d["gains"] or {}).items() if x is not None}
        servo = control in ("position", "velocity")
        if control is None:
            return dropped("a drive that doesn't say its control")
        if servo and "kp" not in gains:
            return dropped(f"a {control} drive without kp")
        if d["time_constant"]:
            dropped("time_constant")
        if servo:  # the action is the target; MuJoCo's gear would scale the measured position or speed too
            if d["gear"] != 1:
                dropped(f"gear; a {control} drive's action is its target")
            for k in ("ki",) if control == "position" else ("kd", "ki"):
                if gains.get(k):
                    dropped(f"{k}; MuJoCo's {control} actuator has none")
        if control == "position":
            tag, attrs = "position", f'kp="{f(gains["kp"])}" kv="{f(gains.get("kd", 0.0))}"'
        elif control == "velocity":
            tag, attrs = "velocity", f'kv="{f(gains["kp"])}"'
        else:
            tag, attrs = "motor", f'gear="{f(d["gear"])}"'
        rng = "" if d["action_range"] is None else f' ctrlrange="{_range(*d["action_range"])}"'
        self.actuator_xml.append(f'    <{tag} name="{j.name}" joint="{j.name}" {attrs}{rng}/>')
        self.drives[j.name], self.gears[j.name] = (j.of.section, j.of.id, name), 1.0 if servo else d["gear"]

    # --- shapes ---
    def _geoms(self, n: str, tf: Tf) -> list[str]:
        """The shapes of a node that collide, then those that are drawn. A shape that does both is two geoms."""
        t, lines = self.robot.element("nodes", n).type, []
        geometry, surfaces = t.field("shapes.geometry", default={}), read(t, "contact.surfaces", {})
        for tag, shapes in (("collision", self.tree.colliders[n]), ("visual", self.looks[n])):
            for i, (name, how) in enumerate(shapes.items()):
                where = f"nodes/{n}/{tag}/{name}"
                form = self._form(geometry[name], where)
                attrs = [f'class="{tag}"', form, _place(tf * pose_tf(geometry[name]["pose"]))]
                if geometry[name]["mesh"] is not None:
                    self._check_points(geometry[name]["mesh"]["file"], tag == "collision", where)
                if tag == "collision":
                    if geometry[name]["mesh"] is not None and how["convex"] != "hull":
                        self.out.note(where, f"convex {how['convex']!r}: MuJoCo collides the mesh's hull", "emulated")
                    attrs += self._surface(surfaces.get(name) or {}, where)
                    if self.bits is not None:
                        attrs.append('contype="{}" conaffinity="{}"'.format(*self.bits[how["group"]]))
                else:
                    if how["color"] is not None:
                        attrs.append(f'rgba="{v(how["color"])}"')
                    if how["texture"] is not None:
                        self.out.note(where, "a texture", "dropped")
                self.geoms[f"{n}.{tag}{i}"] = (n, name)
                lines.append(f'<geom name="{n}.{tag}{i}" {" ".join(attrs)}/>')
        return lines

    def _check_points(self, path: str, collides: bool, where: str) -> None:
        """Refuse a mesh that MuJoCo can't build: one of fewer than 4 points, or a flat one that collides."""
        import numpy as np
        points = M.corners(self._file(path, where), PurePosixPath(path).suffix[1:].lower())
        if points is None:
            return  # not one that can be read here, such as MSH
        points = np.unique(points, axis=0)
        if len(points) < 4:
            self.out.refuse(where, f"{path}: {len(points)} points; MuJoCo needs at least 4")
        elif collides and np.linalg.matrix_rank(points - points[0], tol=1e-9 * np.ptp(points, axis=0).max()) < 3:
            self.out.refuse(where, f"{path}: flat; MuJoCo collides only a mesh with an inside")

    def _form(self, shape: dict, where: str) -> str:
        kind, d = _solid(shape)
        if kind == "box":
            return f'type="box" size="{v(c / 2 for c in d["size"])}"'
        if kind == "sphere":
            return f'type="sphere" size="{f(d["radius"])}"'
        if kind == "ellipsoid":
            return f'type="ellipsoid" size="{v(d["radii"])}"'
        if kind in ("cylinder", "capsule"):
            return f'type="{kind}" size="{f(d["radius"])} {f(d["length"] / 2)}"'
        key = (d["file"], tuple(d["scale"]))
        if key not in self.meshes:
            path, data = self._mesh_file(d["file"], where)
            self.meshes[key] = f"{PurePosixPath(d['file']).stem}.{len(self.meshes)}"
            self.assets[path] = data
            # As a shell, a mesh may be flat or open. Its mass is never used, since every inertial is written out.
            self.asset_xml.append(f'    <mesh name={quoteattr(self.meshes[key])} file={quoteattr(path)} scale="{v(d["scale"])}" inertia="shell"/>')
        return f'type="mesh" mesh={quoteattr(self.meshes[key])}'

    def _mesh_file(self, path: str, where: str) -> tuple[str, bytes]:
        """A mesh's path and contents in the output. A text STL is written as a binary one, whose name has its hash in it, so that it is
        never that of another file."""
        source, data = PurePosixPath(path), self._file(path, where)
        kind = source.suffix.lower()
        if kind not in _MESHES:
            self.out.refuse(where, f"{path}: MuJoCo reads meshes in STL, OBJ and MSH files")
        if kind == ".stl":
            if _is_ascii(data):
                data = _binary(data)
                path = str(source.with_name(f"{source.stem}.{hashlib.sha256(data).hexdigest()[:12]}.stl"))
            if (faces := int.from_bytes(data[80:84], "little")) > _FACES:
                self.out.refuse(where, f"{source}: {faces} faces; MuJoCo reads at most {_FACES} from an STL file")
        return path, data

    def _file(self, path: str, where: str) -> bytes:
        files = self.robot.model.reading.files
        if files is None:
            raise NoFolder(where, path)
        return files[path]

    def _surface(self, s: dict, where: str) -> list[str]:
        """Friction, softness and margin of a colliding shape, and a report of what is unstated or has no match."""
        out, attrs = self.out, []
        friction = {k: x for k, x in (s.get("friction") or {}).items() if x is not None}
        stated = {k: s[k] for k in ("stiffness", "damping") if s.get(k) is not None}
        unstated = [] if "static" in friction or "dynamic" in friction else ["sliding friction"]
        unstated += [f"{k} friction" for k in ("torsional", "rolling") if k not in friction]
        unstated += ["restitution"] if s.get("restitution") is None else []
        unstated += [f"contact {k}" for k in ("stiffness", "damping") if k not in stated]
        if unstated:
            out.note(where, f"{', '.join(unstated)}: MuJoCo's defaults", "default")
        if friction:
            slide = friction.get("dynamic", friction.get("static", _FRICTION["sliding"]))
            if friction.get("static", slide) != slide:
                out.note(where, "static friction; MuJoCo has one sliding coefficient (the dynamic one)", "dropped")
            if friction.get("torsional") or friction.get("rolling"):  # MuJoCo leaves both out of a contact of 3 dimensions, its default
                attrs.append(f'condim="{6 if friction.get("rolling") else 4}"')
            attrs.append(f'friction="{v((slide, *(friction.get(k, _FRICTION[k]) for k in ("torsional", "rolling"))))}"')
        if s.get("restitution") is not None:
            out.note(where, "restitution; MuJoCo has no coefficient for it", "dropped")
        if len(stated) == 2:
            out.note(where, "contact stiffness and damping; MuJoCo scales both by the mass that a contact moves", "emulated")
            attrs.append(f'solref="{v((-stated["stiffness"], -stated["damping"]))}"')
        elif stated:
            out.note(where, f"contact {next(iter(stated))}; MuJoCo needs both stiffness and damping", "dropped")
        if s.get("margin") is not None:
            attrs.append(f'margin="{f(s["margin"])}"')
        return attrs

    # --- sensors ---
    def _sites(self, b: Body, n: str, tf: Tf) -> list[str]:
        """A site for each sensor MuJoCo has, as large as its body, so that a touch sensor feels all of it."""
        lines = []
        for name, s in read(self.robot.element("nodes", n), "sensors.sensors", {}).items():
            where, site, at = f"nodes/{n}/sensors/{name}", f"{n}.{name}", tf * pose_tf(s["pose"])
            if s["kind"] not in _SENSORS:
                self.out.note(where, f"a {s['kind']} sensor", "dropped")
                continue
            if s["noise"]:
                self.out.note(where, "noise; MuJoCo stores it but does not apply it", "dropped")
            others = [m for m in b.nodes if m != n and self.tree.colliders[m]]
            if s["kind"] == "touch" and others:
                self.out.note(where, f"feels what touches {', '.join(others)} too: one body with {n}", "emulated")
            lines.append(f'<site name="{site}" {_place(at)} size="{f(self._reach(b, at.p))}"/>')
            for suffix, tag in _SENSORS[s["kind"]].items():
                ref = f'objtype="site" objname="{site}"' if tag.startswith("frame") else f'site="{site}"'
                self.sensor_xml.append(f'    <{tag} name="{site}{suffix}" {ref}/>')
                self.sensors[site + suffix] = (n, name)
        return lines

    def _reach(self, b: Body, p) -> float:
        """The radius about `p` that holds every colliding shape of a body."""
        out = 0.0
        for n, tf in b.nodes.items():
            geometry = self.robot.element("nodes", n).type.field("shapes.geometry", default={})
            for name in self.tree.colliders[n]:
                out = max(out, math.dist((tf * pose_tf(geometry[name]["pose"])).p, p) + self._extent(geometry[name]))
        return out or 0.01

    def _extent(self, shape: dict) -> float:
        """The radius about a shape's origin that holds it."""
        kind, d = _solid(shape)
        if kind == "box":
            return math.hypot(*d["size"]) / 2
        if kind == "ellipsoid":
            return max(d["radii"])
        if kind == "cylinder":
            return math.hypot(d["radius"], d["length"] / 2)
        if kind == "capsule":
            return d["radius"] + d["length"] / 2
        if kind == "sphere":
            return d["radius"]
        points = M.corners(self._file(d["file"], "a touch sensor's site"), PurePosixPath(d["file"]).suffix[1:].lower())
        return 0.0 if points is None else float(((points * d["scale"]) ** 2).sum(axis=1).max() ** 0.5)

    # --- collisions ---
    def _skips(self, a: str, b: str) -> bool:
        """Whether MuJoCo never collides two bodies: they can't move against each other, or one's weld hangs on the other's,
        unless that one can't move at all."""
        wa, wb = self.tree.weld(a), self.tree.weld(b)
        return wa == wb or WORLD not in (wa, wb) and (self._over(wa) == wb or self._over(wb) == wa)

    def _over(self, name: str) -> Optional[str]:
        """What a weld hangs on: another weld, or `None` for the world or a stage."""
        b = self.tree.body[name]
        return None if b.parent is None or len(b.joints) > 1 and not self.keep else self.tree.weld(b.parent)

    def _bits(self) -> Optional[dict[str, tuple[int, int]]]:
        """Each collision group's `contype` and `conaffinity` (§11.6), or `None` when the space has no groups.

        Bit 0 is `world`, MuJoCo's default for a scene's geoms (1, 1). Each group has a bit of its own, and its affinity holds
        the bits of the groups it lists, so two shapes touch when either lists the other. `default` lists everything."""
        named = self.robot.space.field("collision.groups", default={})
        if not named:
            return None
        if len(named) > _GROUPS:
            self.out.refuse("collision/groups", f"{len(named)} collision groups; MuJoCo has bits for {_GROUPS}")
            return dict.fromkeys([*named, "default"], (1, 1))
        bit = {"world": 1, "default": 2, **{g: 4 << i for i, g in enumerate(named)}}
        return {"default": (2, sum(bit.values())), **{g: (bit[g], sum(bit[x] for x in d["collides_with"])) for g, d in named.items()}}


def _solid(shape: dict) -> tuple[str, dict]:
    return next((k, d) for k, d in shape.items() if k != "pose" and d is not None)


def _is_ascii(data: bytes) -> bool:
    """Whether an STL file is text. A binary one may start with `solid` too; its size then fits its number of faces."""
    return data.lstrip()[:5].lower() == b"solid" and (len(data) < 84 or 84 + 50 * int.from_bytes(data[80:84], "little") != len(data))


def _binary(data: bytes) -> bytes:
    """A text STL as the binary one MuJoCo reads."""
    import trimesh
    return trimesh.load(io.BytesIO(data), file_type="stl").export(file_type="stl")


def save(converted: MJCF, path: Union[str, Path]) -> Path:
    """Write the file to `path`, its meshes at their paths beside it, and its sidecar to `<path>.json`. Returns `path`."""
    path = Path(path)
    for at, data in ((path, (converted.xml + "\n").encode()), (Path(f"{path}.json"), (json.dumps(converted.sidecar, indent=1) + "\n").encode()),
                     *((path.parent / rel, data) for rel, data in converted.assets.items())):
        at.parent.mkdir(parents=True, exist_ok=True)
        at.write_bytes(data)
    return path
