"""How joints move the parts of a robot (SPEC §26.2): a join's pose at its zero, and every part's at any joint values."""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Mapping, Optional

from ..frames import Tf, quat_matrix
from .frames import layout, pose_tf


def _in_order(x) -> list[tuple[str, dict]]:
    joints = x.field("joints.joints", default={})
    return [(name, joints[name]) for name in x.field("joints.order", default=[]) or joints]


def _move(joint: dict, value: float) -> Tf:
    """What one joint does at `value`: a turn about its axis through the origin, or a slide along it."""
    if joint["type"] == "prismatic":
        return Tf(p=tuple(value * a for a in joint["axis"]))
    s = math.sin(value / 2) / math.hypot(*joint["axis"])  # a direction's length is 1 only to within 1e-6
    return Tf(quat_matrix(*(s * a for a in joint["axis"]), math.cos(value / 2)))


def _motion(joints: list[tuple[str, dict]], values: Mapping[str, float]) -> Tf:
    """What joints in series do together."""
    out = Tf()
    for name, joint in joints:
        out = out * _move(joint, values.get(name, 0.0))
    return out


def at_zero(ends: dict, x, at: str) -> Optional[dict]:
    """`frames.Ends` with every joint where it reads 0, not where the ends are written."""
    offsets = x.field("joints.zero_offset", default={})
    if not any(offsets.values()):
        return None
    end = x.field("joints.moves")
    tf = _motion(_in_order(x), offsets) * pose_tf(ends.get(end))
    return {**ends, end: {"xyz": list(tf.p), "rpy": list(tf.rpy)}}


@dataclass(frozen=True)
class RobotJoint:
    """One joint of a robot.

    - `section`, `id`, `name`: the edge or the anchored node it is on (`"edges"` or `"nodes"`), and its name there.
    - `type`: `"revolute"` or `"prismatic"`.
    - `held`, `moved`: the node that stays (`None` for the world) and the node a positive value moves.
    - `axis`, `origin`: its axis and a point on it, with every joint at zero, in the join frame; in the anchor's frame
      for a joint to the world.
    """
    section: str
    id: str
    name: str
    type: str
    held: Optional[str]
    moved: str
    axis: tuple[float, float, float]
    origin: tuple[float, float, float]

    @property
    def key(self) -> tuple[str, str, str]:
        return self.section, self.id, self.name


def _sides(edge) -> tuple[dict, dict]:
    """The held end and the moved end of an edge with joints data: `{node, port}` each."""
    ends, moves = edge.field("graph.ends"), edge.type.field("joints.moves")
    return next(e for name, e in ends.items() if name != moves), ends[moves]


def robot_joints(robot) -> list[RobotJoint]:
    """Every joint of a robot, those of a join in series order: the edges' first, then those of anchored nodes."""
    out = []

    def add(e, held, moved):
        before, offsets = Tf(), e.type.field("joints.zero_offset", default={})
        for name, joint in _in_order(e.type):
            out.append(RobotJoint(e.section, e.id, name, joint["type"], held, moved, before.rotate(joint["axis"]), before.p))
            before = before * _move(joint, offsets.get(name, 0.0))
    for e in robot.elements("edges"):
        if e.type.field("joints.joints", default=None):
            held, moved = _sides(e)
            add(e, held["node"], moved["node"])
    for n in robot.elements("nodes"):
        if n.type.field("joints.joints", default=None) and n.field("frames.anchor", default=None) is not None:
            add(n, None, n.id)
    return out


def poses(robot, values: Mapping[tuple[str, str, str], float]) -> dict[str, Tf]:
    """Every node's frame in the world with the joints at `values`: `RobotJoint.key` → rad or m, 0 for those left out.

    It follows the layout's tree. The joints of an edge that closes a loop, and those of an anchored node that isn't a
    root, are not solved for: a value for one is refused.
    """
    rest, used = layout(robot), set()

    def motion(e) -> Tf:
        joints, offsets = _in_order(e.type), e.type.field("joints.zero_offset", default={})
        used.update((e.section, e.id, name) for name, _ in joints)
        now = {name: offsets.get(name, 0.0) + values.get((e.section, e.id, name), 0.0) for name, _ in joints}
        return _motion(joints, now) * _motion(joints, offsets).inverse()
    out: dict[str, Tf] = {}
    for n in rest.order:
        if n not in rest.tree:
            node = robot.element("nodes", n)
            out[n] = rest.pose[n] * motion(node) if node.field("frames.anchor", default=None) is not None else rest.pose[n]
            continue
        parent, edge = rest.tree[n]
        e = robot.element("edges", edge)
        step = rest.pose[parent].inverse() * rest.pose[n]
        if e.type.field("joints.joints", default=None):
            (name, end), = ((k, end) for k, end in e.field("graph.ends").items() if end["node"] == parent)
            port = robot.element("nodes", parent).type.field("frames.ports")[end["port"]]
            join = pose_tf(port) * pose_tf(e.type.field("frames.ends", default={}).get(name)).inverse()  # its frame in the parent
            move = motion(e)
            step = join * (move.inverse() if name == e.type.field("joints.moves") else move) * join.inverse() * step
        out[n] = out[parent] * step
    if unknown := set(values) - used:
        raise ValueError(f"no joint of the layout's tree is called {min(unknown, key=str)}")
    return out
