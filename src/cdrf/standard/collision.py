"""Which nodes of a robot can touch each other (SPEC §21.3)."""
from __future__ import annotations

from itertools import combinations


def collision_pairs(robot) -> list[tuple[str, str]]:
    """The pairs of nodes to check against each other, each pair and the list in the file's order of nodes.

    `robot`: a robot whose space uses `collision`. What a node does with the world is not in it.
    """
    space = robot.space
    listed = {name: g["collides_with"] for name, g in space.field("collision.groups", default={}).items()}
    nodes = robot.elements("nodes")
    groups = {n.id: {s["group"] for s in n.type.field("collision.shapes", default={}).values()} for n in nodes}
    kind = {n.id: n.type.id for n in nodes}
    apart = {frozenset(p["nodes"]) for p in robot.field("collision.exclude", default=[])}
    for e in robot.elements("edges"):
        if not e.type.field("collision.collide", default=False):
            apart.add(frozenset(end["node"] for end in e.field("graph.ends").values()))
    types_apart = {frozenset((a, b)) for p in space.field("collision.exclude", default=[]) for a in p["node_types"][0] for b in p["node_types"][1]}

    def touch(a: str, b: str) -> bool:
        return "default" in (a, b) or b in listed[a] or a in listed[b]
    return [(a, b) for a, b in combinations(kind, 2)
            if frozenset((a, b)) not in apart and frozenset((kind[a], kind[b])) not in types_apart
            and any(touch(g, h) for g in groups[a] for h in groups[b])]
