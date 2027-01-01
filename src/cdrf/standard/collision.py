"""Which nodes of a robot can touch each other (SPEC §21.3)."""
from __future__ import annotations

from itertools import combinations
from typing import Callable


def kept_apart(robot) -> set[frozenset[str]]:
    """The pairs of nodes that are never checked against each other, whatever their groups: joined ones, unless their
    edge type has `collide`, and those the space or the robot excludes."""
    apart = {frozenset(p["nodes"]) for p in robot.field("collision.exclude", default=[])}
    for e in robot.elements("edges"):
        if not e.type.field("collision.collide", default=False):
            apart.add(frozenset(end["node"] for end in e.field("graph.ends").values()))
    kind = {n.id: n.type.id for n in robot.elements("nodes")}
    types = {frozenset((a, b)) for p in robot.space.field("collision.exclude", default=[]) for a in p["node_types"][0] for b in p["node_types"][1]}
    return apart | {frozenset((a, b)) for a, b in combinations(kind, 2) if types and frozenset((kind[a], kind[b])) in types}


def touching(space) -> Callable[[str, str], bool]:
    """A function that says whether shapes of two collision groups can touch."""
    listed = {name: g["collides_with"] for name, g in space.field("collision.groups", default={}).items()}
    return lambda a, b: "default" in (a, b) or b in listed[a] or a in listed[b]


def collision_pairs(robot) -> list[tuple[str, str]]:
    """The pairs of nodes to check against each other, each pair and the list in the file's order of nodes.

    `robot`: a robot whose space uses `collision`. What a node does with the world is not in it.
    """
    groups = {n.id: {s["group"] for s in n.type.field("collision.shapes", default={}).values()} for n in robot.elements("nodes")}
    apart, touch = kept_apart(robot), touching(robot.space)
    return [(a, b) for a, b in combinations(groups, 2)
            if frozenset((a, b)) not in apart and any(touch(g, h) for g in groups[a] for h in groups[b])]
