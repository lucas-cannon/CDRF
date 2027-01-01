"""A search's test for duplicate attachments, rebuilt from a CDRF file and nothing else.

It uses what a file says through `cdrf`: which ports may join (`graph`), where a join puts a part (`frames`) and how a part
is the same as itself (`symmetries`, Reference §33). `cdrf` has no such test of its own: this shows that a tool can write one.
It compares places only; a tool whose parts move compares the joints too (§33.3).
"""
import itertools
import math
from dataclasses import dataclass

import cdrf
import numpy as np
from cdrf import Tf

NEAR, ALIGNED = 1e-5, 1e-4  # metres, radians: what §33.2 takes to be the same


@dataclass(frozen=True)
class Attachment:
    parent: str
    parent_port: str
    child: str
    child_port: str
    edge: str
    features: tuple
    place: Tf  # the child's frame in the parent's, at rest


def attachments(file: cdrf.Model) -> list[Attachment]:
    """Every way to attach one part to another, each tried as a robot of two parts.

    A feature with a list of values is tried at each, any other at its default.
    """
    found, space = [], {"name": file.space.id, "hash": file.space_hash}
    parts = file.types["node_types"]
    for name, edge in file.types["edge_types"].items():
        ends = edge.field("graph.ends")
        knobs = {f: d.get("values", [d["default"]]) for f, d in edge.raw.get("features", {}).items()}
        for (mine, a), (its, b) in itertools.permutations(ends.items()):
            choices = [[(t, p) for t, part in parts.items() for p, port in part.field("graph.ports").items() if port["type"] in end["port_type"]]
                       for end in (a, b)]
            for (parent, port), (child, child_port) in itertools.product(*choices):
                for values in itertools.product(*knobs.values()):
                    features = dict(zip(knobs, values))
                    robot = file.robot({"space": space, "nodes": {"parent": {"type": parent, "frames": {"root": True}}, "child": {"type": child}}, "edges": {
                        "join": {"type": name, "features": features, "graph": {"ends": {
                            mine: {"node": "parent", "port": port}, its: {"node": "child", "port": child_port}}}}}})
                    pose = cdrf.layout(robot).pose
                    found.append(Attachment(parent, port, child, child_port, name, tuple(features.items()),
                                            pose["parent"].inverse() * pose["child"]))
    return found


def same(a: Tf, b: Tf) -> bool:
    return math.dist(a.p, b.p) <= NEAR and all(abs(x - y) <= ALIGNED for r, q in zip(a.R, b.R) for x, y in zip(r, q))


# --- what a part's symmetries make (§33.2) ---
def _turn(axis, through, angle) -> Tf:
    """A turn about a line, by Rodrigues' formula."""
    size = math.hypot(*axis)
    (x, y, z), c, s = (a / size for a in axis), math.cos(angle), math.sin(angle)
    k = 1 - c
    R = [[c + x * x * k, x * y * k - z * s, x * z * k + y * s], [y * x * k + z * s, c + y * y * k, y * z * k - x * s],
         [z * x * k - y * s, z * y * k + x * s, c + z * z * k]]
    turned = Tf(R).apply(through)
    return Tf(R, tuple(t - u for t, u in zip(through, turned)))


def _crossing(lines) -> list[float]:
    """The point nearest to all the lines."""
    across = [np.eye(3) - np.outer(line["axis"], line["axis"]) for line in lines]
    return np.linalg.solve(sum(across), sum(m @ line["through"] for m, line in zip(across, lines))).tolist()


class Symmetry:
    """All the motions that leave a part the same: `motions`, each followed by any turn that `fixes` allows.

    `fixes` holds points that such a turn leaves in place: none for a part that is not round, two on the axis of one that
    is, and the centre of a ball.
    """

    def __init__(self, part: cdrf.Element):
        turns, round = (part.field(f"symmetries.{f}", default=[]) for f in ("turns", "round"))
        axis = lambda line: [line["through"], [p + a for p, a in zip(line["through"], line["axis"])]]
        self.fixes = axis(round[0]) if round else []
        if any(math.dist(np.cross(r["axis"], round[0]["axis"]), (0, 0, 0)) > ALIGNED for r in round):
            self.fixes = [_crossing(round)]
        self.motions = [Tf()]
        steps = [_turn(t["axis"], t["through"], 2 * math.pi / t["order"]) for t in turns]
        for motion in self.motions:  # grows as it goes, until nothing new turns up: the file's rules say that it ends
            for step in steps:
                if not self.has(step * motion):
                    self.motions.append(step * motion)
            assert len(self.motions) < 5000

    def has(self, motion: Tf) -> bool:
        rests = (g.inverse() * motion for g in self.motions)
        if self.fixes:
            return any(all(math.dist(rest.apply(p), p) <= max(NEAR, ALIGNED) for p in self.fixes) for rest in rests)
        return any(same(rest, Tf()) for rest in rests)


def distinct(file: cdrf.Model, found: list[Attachment], symmetries=True) -> list[Attachment]:
    """`found` without those that make the same robot as an earlier one.

    The child is in the same place, or in one where it is the same after a motion of its own. The parent's symmetries
    drop nothing: other parts may hang on it already, so its other side may be another robot.
    """
    group = {name: Symmetry(part) if symmetries else None for name, part in file.types["node_types"].items()}
    kept: dict[tuple[str, str], list[Attachment]] = {}
    for new in found:
        rivals = kept.setdefault((new.parent, new.child), [])
        if not any(same(new.place, old.place) or symmetries and group[new.child].has(old.place.inverse() * new.place)
                   for old in rivals):
            rivals.append(new)
    return [a for rivals in kept.values() for a in rivals]
