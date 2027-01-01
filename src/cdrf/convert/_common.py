"""What converters share (SPEC §11.1 to §11.5): which schemas one reads, the report, and a robot as a tree of bodies."""
from __future__ import annotations

from dataclasses import dataclass, field
from itertools import combinations
from typing import Callable, Optional

from .. import inertia as M
from ..core import Model
from ..files import VERSION
from ..frames import Tf
from ..problems import Problem, Unavailable, ValidationError
from ..standard.collision import kept_apart, touching
from ..standard.frames import layout, pose_tf
from ..standard.joints import RobotJoint, robot_joints

STAGE_MASS, STAGE_INERTIA = 1e-5, 1e-10  # kg and kg m², where `solver.stage` states none
SILENT = {"components", "symmetries", "limit_sweep"}  # standard schemas that say nothing a simulator could use


def f(x) -> str:
    """A number as the shortest text that reads back to it, `-0.0` written `0.0`."""
    return repr(0.0 if x == 0 else float(x))


def v(xs) -> str:
    """Numbers, space-separated."""
    return " ".join(f(x) for x in xs)


def read(element, name: str, default=None):
    """A field of a schema a converter can do without: `default` too when the file names the schema but it is not read,
    which `check_schemas` has reported."""
    try:
        return element.field(name, default=default)
    except Unavailable:
        if name.partition(".")[0] in element.model.reading.left_out:
            return default
        raise


class Out:
    """Report entries and refusals for one conversion. An element is named by its place in the robot, as `edges/e0`."""

    def __init__(self, strict: bool):
        self.strict, self.report, self.refusals = strict, [], []

    def note(self, where: str, what: str, action: str) -> None:
        """`action`: `dropped`, `default` or `emulated` (SPEC §11.4)."""
        self.report.append({"element": where, "what": what, "action": action})
        if self.strict and action != "default":
            self.refusals.append(Problem(where, f"{what} ({action})"))

    def refuse(self, where: str, what: str) -> None:
        self.refusals.append(Problem(where, what))

    def check(self) -> None:
        """Raise `ValidationError` naming every refusal so far, if any."""
        if self.refusals:
            raise ValidationError(self.refusals)


def one_robot(source):
    """The robot to convert: a robot, or the only one of a file that was read."""
    if not isinstance(source, Model):
        return source
    if len(source.robots) != 1:
        raise ValueError("the file holds only a space; a converter needs a robot" if not source.robots else
                         f"the file holds {len(source.robots)} robots: pass one of them ({', '.join(source.robots)})")
    return next(iter(source.robots.values()))


def check_schemas(model: Model, target: str, requires: tuple[str, ...], reads: tuple[str, ...], out: Out) -> None:
    """Refuse a file that lacks a schema the converter requires, or that requires one the converter doesn't know; report
    the optional ones it doesn't know, or that were not read (SPEC §11.1)."""
    r = model.reading
    for s in requires:
        if s in r.left_out:
            out.refuse("schemas/" + s, f"the {target} converter needs schema '{s}', which is optional in this file and was not read")
        elif s not in r.used:
            out.refuse("schemas/" + s, f"the {target} converter needs schema '{s}', and the file does not name it")
    for s in [*r.used, *sorted(r.left_out)]:
        known = s in (*requires, *reads)
        if s in SILENT or s in requires or known and s in r.used:
            continue
        if known:
            out.note("schemas/" + s, "its data: the schema is optional in this file and was not read", "dropped")
        elif s in r.optional:
            out.note("schemas/" + s, f"its data: the {target} converter does not know this schema, which is optional", "dropped")
        elif r.used[s].changes:
            out.note("schemas/" + s, f"the {target} converter does not know this schema: only its changes to other schemas' values are written", "default")
        else:
            out.refuse("schemas/" + s, f"the file requires schema '{s}', which the {target} converter does not know")
    out.check()


# --- joints ---------------------------------------------------------------------------------------------------------
@dataclass(frozen=True)
class BodyJoint:
    """One joint of a body to its parent, or to the world.

    - `name`: as in SPEC §11.2; `where`: its element in the report.
    - `of`: the element it is on, and `joint` its name there.
    - `axis`, `origin`: in the body's axes, from the body's origin, at rest.
    """
    name: str
    where: str
    of: object
    joint: RobotJoint
    axis: tuple
    origin: tuple

    def get(self, field_name: str):
        """What a schema's map from joint name to value holds for this joint, or `None`."""
        return read(self.of, field_name, {}).get(self.joint.name)

    @property
    def start(self) -> float:
        """Where a simulation starts (§26.1): as stated, else the allowed value nearest 0."""
        stated, limits = self.get("joints.initial"), self.get("joint_limits.limits")
        if stated is not None or limits is None:
            return stated or 0.0
        return min(max(0.0, limits[0]), limits[1])


def _joints(robot) -> dict[tuple[str, str], list[tuple[str, RobotJoint]]]:
    """Element → its joints in the order of the file, each with its name in the output."""
    out: dict = {}
    for j in robot_joints(robot):
        here = out.setdefault((j.section, j.id), [])
        here.append((f"{j.id}/{len(here)}" if j.section == "edges" else f"{j.id}.anchor/{len(here)}", j))
    return out


def _join_frame(robot, edge, pose: dict[str, Tf]) -> Tf:
    """The frame of a jointed edge, from the end that is held: the other one may be turned by a zero offset."""
    held = next(name for name in edge.field("graph.ends") if name != edge.type.field("joints.moves"))
    at = edge.field("graph.ends")[held]
    port = robot.element("nodes", at["node"]).type.field("frames.ports")[at["port"]]
    return pose[at["node"]] * pose_tf(port) * pose_tf(edge.type.field("frames.ends", default={}).get(held)).inverse()


# --- bodies ---------------------------------------------------------------------------------------------------------
@dataclass
class Body:
    """One body: some nodes that can't move against each other.

    - `name`: the id of its first node, the one nearest the root.
    - `root`: the root of its piece, whose axes its own frame has at rest.
    - `parent`: the body it hangs on, and `edge` the edge between them; `None` for a root's.
    - `frame`: its frame in the root's node frame.
    - `joints`: between it and its parent or the world, the parent's side first.
    - `nodes`: its nodes, each with its node frame in this body's.
    """
    name: str
    root: str
    parent: Optional[str]
    edge: Optional[str]
    frame: Tf
    joints: list[BodyJoint]
    nodes: dict[str, Tf] = field(default_factory=dict)
    children: list[str] = field(default_factory=list)

    @property
    def where(self) -> str:
        return f"nodes/{self.name}" if self.edge is None else f"edges/{self.edge}"


WORLD = ""  # as the weld of a body: no node has this id


@dataclass
class Bodies:
    """A robot as trees of bodies, one for each root (SPEC §11.2).

    - `body`: name → body, a parent before what hangs from it; `body_of`: node id → the name of its body.
    - `anchors`: root → where it is held to the world, or `None` for a loose one.
    - `colliders`: node id → its shapes that collide.
    """
    robot: object
    roots: list[str]
    anchors: dict[str, Optional[Tf]]
    body: dict[str, Body]
    body_of: dict[str, str]
    colliders: dict[str, dict]

    def weld(self, name: str) -> str:
        """The first body of those that `name` can't move against; `WORLD` when it can't move at all."""
        while not self.body[name].joints:
            if self.body[name].parent is None:
                return WORLD if self.anchors[name] is not None else name
            name = self.body[name].parent
        return name


def bodies(robot, target: str, out: Out, keep: bool = False) -> Bodies:
    """Lay a robot out as bodies, refusing what no converter to trees can build: a loop, or an anchor on a node that is
    not a root.

    - `keep`: every node that is a body in the file is its own here, whatever `rigid_merging` allows.
    """
    lay = layout(robot)
    for e in lay.loops:
        out.refuse(f"edges/{e}", f"the edge closes a loop, which the {target} converter cannot build")
    for n in robot.elements("nodes"):
        if n.id in lay.tree and n.field("frames.anchor", default=None) is not None:
            out.refuse(f"nodes/{n.id}", f"is anchored and is not a root; the {target} converter holds only roots to the world")
    out.check()
    joints, base = _joints(robot), {}
    allowed = read(robot.space, "rigid_merging.merge", True)
    got = Bodies(robot, lay.roots, {}, {}, {}, {n.id: read(n, "collision.shapes", {}) for n in robot.elements("nodes")})
    for n in lay.order:
        node = robot.element("nodes", n)
        if n not in lay.tree:
            base[n] = lay.pose[n].inverse()
            anchor = node.field("frames.anchor", default=None)
            got.anchors[n] = None if anchor is None else lay.pose[n]
            js = [BodyJoint(name, f"nodes/{n}/joints/{j.name}", node, j, j.axis, j.origin) for name, j in joints.get(("nodes", n), ())]
            got.body[n] = Body(n, n, None, None, Tf(), js, {n: Tf()})
            got.body_of[n] = n
            continue
        above, edge = lay.tree[n]
        up = got.body[got.body_of[above]]
        moving = joints.get(("edges", edge), [])
        at = base[up.root] * lay.pose[n]
        if not moving and not _apart(node, got.colliders[n], allowed, keep):
            up.nodes[n] = up.frame.inverse() * at
            got.body_of[n] = up.name
            continue
        js = []
        if moving:
            e = robot.element("edges", edge)
            join = base[up.root] * _join_frame(robot, e, lay.pose)
            sign = 1.0 if moving[0][1].moved == n else -1.0
            js = [BodyJoint(name, f"edges/{edge}/joints/{j.name}", e, j, join.rotate(tuple(sign * a for a in j.axis)),
                            join.rotate(j.origin)) for name, j in moving]
            at = join
            if sign < 0:  # entered from the end that moves: the same joints, seen from the other side
                js.reverse()
        frame = Tf(p=at.p)
        got.body[n] = Body(n, up.root, up.name, edge, frame, js, {n: frame.inverse() * (base[up.root] * lay.pose[n])})
        got.body_of[n] = n
        up.children.append(n)
    return got


def _apart(node, colliders: dict, allowed: bool, keep: bool) -> bool:
    """Whether a node that is rigidly joined to the one above it is still a body of its own."""
    if not read(node, "rigid_merging.merge", allowed):
        return True
    solid = bool(colliders) or node.type.field("rigid_body.inertial", default=None) is not None
    kinds = {s["kind"] for s in read(node, "sensors.sensors", {}).values()}
    return solid and (keep or bool(kinds)) or bool(kinds & {"force", "torque"})


def inertial(b: Body, robot, out: Out) -> Optional[M.MassProps]:
    """The mass of a body's nodes together, in its frame; `None` when they have none."""
    parts = []
    for n, tf in b.nodes.items():
        t = robot.element("nodes", n).type
        mass = t.field("rigid_body.inertial", default=None)
        if mass is not None:
            parts.append(M.transformed(M.MassProps(mass["mass"], tuple(mass["com"]), mass["inertia"]), tf))
            continue
        if t.field("mass.total", default=None) is not None:
            out.note(f"nodes/{n}", "a stated mass: the part has no rigid_body data, so it is not a body", "dropped")
        elif t.field("shapes.geometry", default={}):
            out.note(f"nodes/{n}", "has shapes and no rigid_body data: taken to weigh nothing", "default")
    return M.combine(parts) if parts else None


def stage(space, where: str, out: Out) -> tuple[float, float]:
    """The mass and inertia of a body that a converter adds, or that has none of its own."""
    given = read(space, "solver.stage")
    if given is not None:
        return given["mass"], given["inertia"]
    out.note(where, f"stage mass {STAGE_MASS} kg, inertia {STAGE_INERTIA} kg m²", "default")
    return STAGE_MASS, STAGE_INERTIA


# --- collisions -----------------------------------------------------------------------------------------------------
def exclusions(t: Bodies, skips: Callable[[str, str], bool], out: Out) -> list[tuple[str, str]]:
    """The pairs of bodies to keep apart because a pair of their nodes is (SPEC §21.3), and a report of the nodes that
    should collide and can't.

    - `skips`: whether the simulator never collides two bodies, unasked.
    """
    apart, touch = kept_apart(t.robot), touching(t.robot.space)
    groups = {n: {s["group"] for s in c.values()} for n, c in t.colliders.items() if c}
    together = {frozenset(end["node"] for end in e.field("graph.ends").values()) for e in t.robot.elements("edges")
                if e.type.field("collision.collide", default=False)}
    excluded, lost = [], []

    def wanted(a: str, b: str, rigid: bool) -> bool:
        """Two nodes that should collide. Of two that can't move against each other, only those an edge asks for."""
        pair = frozenset((a, b))
        return pair not in apart and (not rigid or pair in together) and any(touch(g, h) for g in groups[a] for h in groups[b])

    def note(a: str, b: str, pairs: list) -> None:
        if pairs:
            lost.append((f"collision/{a}-{b}", "collisions between " + ", ".join(f"{x} and {y}" for x, y in pairs)))
    holds = {name: [n for n in b.nodes if n in groups] for name, b in t.body.items()}
    for a, b in combinations(sorted(t.body), 2):
        pairs = [(x, y) for x in holds[a] for y in holds[b]]
        skipped = skips(a, b)
        if not skipped and any(frozenset(p) in apart for p in pairs):
            excluded.append((a, b))
        if skipped or excluded and excluded[-1] == (a, b):
            rigid = t.weld(a) == t.weld(b)
            note(a, b, [p for p in pairs if wanted(*p, rigid)])
    for a, nodes in holds.items():
        note(a, a, [p for p in combinations(nodes, 2) if wanted(*p, True)])
    for where, what in lost:
        out.note(where, what, "dropped")
    return excluded


# --- the sidecar ----------------------------------------------------------------------------------------------------
def sidecar(robot, target: str, out: Out) -> dict:
    """The sidecar (SPEC §11.5)."""
    model = robot.model
    partial = model.partial_hash
    space = {"name": model.space.id, **({"partial_hash": str(partial)} if partial else {"hash": model.space_hash})}
    features = {section: {e.id: {k: e.feature(k) for k in e.type.raw["features"]} for e in robot.elements(section) if e.type.raw.get("features")}
                for section in model.types_of}
    return {"cdrf": VERSION, "target": target, "robot": robot.id, "space": space, "applied": {},
            "features": {k: x for k, x in features.items() if x}, "report": out.report}
