"""The layout of a robot (SPEC §18.4): every node's place in the world with every joint at rest."""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from typing import Optional

from ..frames import Tf, rpy_matrix


def pose_tf(pose: Optional[dict]) -> Tf:
    """A `frames.Pose` as a transform; `None` is no move and no turn."""
    return Tf() if pose is None else Tf(rpy_matrix(*pose["rpy"]), tuple(pose["xyz"]))


def placed(robot) -> list[dict]:
    """The derived field `frames.layout`: one entry for each node, a root before what hangs from it.

    It runs before the graph's rules, so an edge that lacks an end is passed over here and refused by them.
    """
    nodes = robot.elements("nodes")
    ports = {n.id: n.type.field("frames.ports", default={}) for n in nodes}
    joined: dict[str, list[tuple[str, str, Tf]]] = {n.id: [] for n in nodes}  # node → edge, other node, its pose in this one
    for e in robot.elements("edges"):
        ends = e.field("graph.ends")
        if len(ends) != 2:
            continue
        at = e.type.field("frames.ends", default={})
        (a, in_a), (b, in_b) = ((end["node"], pose_tf(ports[end["node"]].get(end["port"])) * pose_tf(at.get(name)).inverse())
                                for name, end in ends.items())  # the join's frame in each node's
        joined[a].append((e.id, b, in_a * in_b.inverse()))
        joined[b].append((e.id, a, in_b * in_a.inverse()))
    anchors = {n.id: n.field("frames.anchor", default=None) for n in nodes}
    out: dict[str, dict] = {}

    def put(node, parent, edge, tf):
        out[node] = {"node": node, "parent": parent, "edge": edge, "position": list(tf.p), "rotation": tf.R}
        queue.append((node, tf))
    for root in sorted(anchors, key=lambda n: anchors[n] is None):  # the anchored first, each group in file order
        if root in out:
            continue
        queue: deque = deque()
        put(root, None, None, pose_tf(anchors[root]))
        while queue:
            n, tf = queue.popleft()
            for edge, other, step in joined[n]:
                if other not in out:
                    put(other, n, edge, tf * step)
    return [{k: v for k, v in p.items() if v is not None} for p in out.values()]


@dataclass(frozen=True)
class Layout:
    """A robot laid out from its roots (SPEC §18.4).

    - `roots`: one node for each separate piece: its first anchored node, else its first node.
    - `order`: every node, each after the one it was reached from.
    - `tree`: node → `(parent, edge)`, for every node but the roots.
    - `loops`: the edges the trees leave over, each closing a loop.
    - `pose`: node → its frame in the world, with every joint at rest.
    """
    roots: list[str]
    order: list[str]
    tree: dict[str, tuple[str, str]]
    loops: list[str]
    pose: dict[str, Tf]


def layout(robot) -> Layout:
    """The layout of a robot whose space uses `frames`."""
    places = robot.field("frames.layout")
    tree = {p["node"]: (p["parent"], p["edge"]) for p in places if p["parent"] is not None}
    used = {edge for _, edge in tree.values()}
    return Layout([p["node"] for p in places if p["parent"] is None], [p["node"] for p in places], tree,
                  [e.id for e in robot.elements("edges") if e.id not in used],
                  {p["node"]: Tf(p["rotation"], tuple(p["position"])) for p in places})
