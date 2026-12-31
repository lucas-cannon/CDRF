"""A search's test for duplicate attachments, rebuilt from a CDRF file and nothing else.

It uses what a file says through `cdrf`: which ports may join (`graph`), where a join puts a part (`frames`) and how a part
is the same as itself (`symmetries`, Reference §33). `cdrf` has no such test of its own: this shows that a tool can write one.
It compares places only; a tool whose parts move compares the joints too (§33.3).
"""
import itertools
import math
from dataclasses import dataclass

import cdrf
from cdrf import Tf

CLOSE = 1e-6  # metres, and entries of a rotation matrix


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
            choices = [[(t, p) for t in end["node"] for p in end["port"] if p in parts[t].field("graph.ports")] for end in (a, b)]
            for (parent, port), (child, child_port) in itertools.product(*choices):
                for values in itertools.product(*knobs.values()):
                    features = dict(zip(knobs, values))
                    robot = file.robot({"space": space, "nodes": {"parent": {"type": parent}, "child": {"type": child}}, "edges": {
                        "join": {"type": name, "features": features, "graph": {"ends": {
                            mine: {"node": "parent", "port": port}, its: {"node": "child", "port": child_port}}}}}})
                    pose = cdrf.layout(robot).pose
                    found.append(Attachment(parent, port, child, child_port, name, tuple(features.items()),
                                            pose["parent"].inverse() * pose["child"]))
    return found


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


class Symmetry:
    """All the motions that leave a part the same."""

    def __init__(self, part: cdrf.Element):
        self.round = part.field("symmetries.round", default=[])
        turns = [_turn(t["axis"], t["through"], 2 * math.pi / t["order"]) for t in part.field("symmetries.turns", default=[])]
        self.motions = [Tf()]
        for motion in self.motions:  # grows as it goes, until nothing new turns up: the file's rules say that it ends
            for turn in turns:
                new = turn * motion
                if not any(new.close(old, CLOSE) for old in self.motions):
                    self.motions.append(new)

    def has(self, motion: Tf) -> bool:
        if len(self.round) > 1:
            raise NotImplementedError("a ball: any motion that leaves the point where its axes cross in place")
        return any(rest.close(Tf(), CLOSE) or any(self._about(r, rest) for r in self.round)
                   for rest in (g.inverse() * motion for g in self.motions))

    @staticmethod
    def _about(line, motion: Tf) -> bool:
        """Whether a motion is a turn about a line: it leaves the line's points where they are."""
        ends = (line["through"], [p + a for p, a in zip(line["through"], line["axis"])])
        return all(math.dist(motion.apply(p), p) <= CLOSE for p in ends)


def distinct(file: cdrf.Model, found: list[Attachment], symmetries=True) -> list[Attachment]:
    """`found` without those that make the same robot as an earlier one.

    The child is in the same place, or in one where it is the same after a motion of its own. The parent's symmetries
    drop nothing: other parts may hang on it already, so its other side is another robot.
    """
    group = {name: Symmetry(part) if symmetries else None for name, part in file.types["node_types"].items()}
    kept: dict[tuple[str, str], list[Attachment]] = {}
    for new in found:
        rivals = kept.setdefault((new.parent, new.child), [])
        if not any(new.place.close(old.place, CLOSE) or symmetries and group[new.child].has(old.place.inverse() * new.place)
                   for old in rivals):
            rivals.append(new)
    return [a for rivals in kept.values() for a in rivals]
