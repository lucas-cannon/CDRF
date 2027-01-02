"""Draw what Mermaid can't: frames, a hinge, a number line, shapes and turns, as SVG in the page that asks for it.

    python3 wiki/build_drawings.py [--check]

A page names a drawing in a region of its own:

    <!-- drawing: layout -->
    <!-- /drawing -->

Each drawing is a function here, found by its name in `DRAWINGS`. What can be read from `examples/` is, through `cdrf` itself, so a
picture shows where things really are. Lines and text are `currentColor` and nothing has a background, so that a drawing
reads in light and dark mode. Needs the Python packages `cdrf` needs.
"""
from __future__ import annotations

import copy
import json
import math
import sys
from functools import lru_cache
from typing import Callable

import pages
from pages import ROOT, WikiError

sys.path.insert(0, str(ROOT / "src"))

import cdrf  # noqa: E402

WALKER = ROOT / "examples" / "walker.cdrf"
SCHEMA_EXAMPLES = ROOT / "examples" / "schemas"
X, Z, PART, GREY, GREEN = "#d1495b", "#3d85c6", "#cc4d33", "#8a8a96", "#5f9482"  # seen on white and on black
SMALL = 11  # text, beside the 13 of the rest


# --- SVG --------------------------------------------------------------------------------------------------------------
def n(x: float) -> str:
    """A coordinate, short."""
    return f"{round(x, 1) + 0.0:g}"


def svg(box: tuple, width: int, says: str, *parts: str) -> str:
    """A drawing: its viewBox, how wide it gets on the page, and what it shows, for who can't see it."""
    return "\n".join([f'<svg viewBox="{" ".join(map(n, box))}" role="img" aria-label="{says}" style="display:block;width:100%;max-width:{width}px;'
                      'margin:1rem auto;font-family:var(--bodyFont);font-size:13px" fill="currentColor">', *parts, "</svg>"])


def text(x: float, y: float, said: str, at: str = "start", size: int = 13, bold: bool = False, color: str = "") -> str:
    given = {"text-anchor": at if at != "start" else "", "font-size": size if size != 13 else "", "font-weight": "600" if bold else "", "fill": color}
    more = "".join(f' {k}="{v}"' for k, v in given.items() if v)
    return f'<text x="{n(x)}" y="{n(y)}"{more}>{said}</text>'


def line(a: tuple, b: tuple, color: str = "currentColor", width: float = 1.2, dashed: bool = False) -> str:
    return (f'<line x1="{n(a[0])}" y1="{n(a[1])}" x2="{n(b[0])}" y2="{n(b[1])}" stroke="{color}" stroke-width="{width}"'
            + (' stroke-dasharray="4 3"' if dashed else "") + "/>")


def head(at: tuple, angle: float, color: str, size: float = 6) -> str:
    """The tip of an arrow that comes in at an angle, in radians on the page."""
    sides = [(at[0] - size * math.cos(angle + s), at[1] - size * math.sin(angle + s)) for s in (0.45, -0.45)]
    return f'<polygon points="{" ".join(f"{n(x)},{n(y)}" for x, y in (at, *sides))}" fill="{color}"/>'


def arrow(a: tuple, b: tuple, color: str = "currentColor", width: float = 1.6) -> str:
    return line(a, b, color, width) + head(b, math.atan2(b[1] - a[1], b[0] - a[0]), color)


def arc(centre: tuple, r: float, start: float, end: float, color: str = "currentColor") -> str:
    """A turn from one angle to another, with an arrow's tip at its end."""
    a, b = ((centre[0] + r * math.cos(t), centre[1] + r * math.sin(t)) for t in (start, end))
    large, sweep = int(abs(end - start) > math.pi), int(end > start)
    return (f'<path d="M{n(a[0])} {n(a[1])}A{n(r)} {n(r)} 0 {large} {sweep} {n(b[0])} {n(b[1])}" fill="none" stroke="{color}" stroke-width="1.6"/>'
            + head(b, end + math.copysign(math.pi / 2 - 3 / r, end - start), color))


def dot(at: tuple, r: float = 3) -> str:
    return f'<circle cx="{n(at[0])}" cy="{n(at[1])}" r="{n(r)}"/>'


# --- parts of a robot, from the side: x to the right and z up ------------------------------------------------------------
class View:
    """From metres in the plane of x and z to places on the page. `scale`: for a millimetre; `origin`: where (0, 0, 0) goes."""

    def __init__(self, scale: float, origin: tuple = (0, 0)):
        self.scale, self.origin = scale * 1000, origin

    def at(self, p) -> tuple:
        return self.origin[0] + self.scale * p[0], self.origin[1] - self.scale * p[2]


def part(view: View, robot, node: str, tf, color: str, faint: bool = False) -> str:
    """The shapes of a part, seen from the side."""
    out = []
    for shape in robot.element("nodes", node).type.field("shapes.geometry").values():
        (kind, d), = ((k, v) for k, v in shape.items() if k != "pose" and v is not None)
        at, s = tf * cdrf.pose_tf(shape["pose"]), view.scale
        look = f'fill="none" stroke="{color}" stroke-dasharray="4 3"' if faint else f'fill="{color}" fill-opacity="0.4" stroke="{color}"'
        if kind == "sphere":
            x, y = view.at(at.p)
            out.append(f'<circle cx="{n(x)}" cy="{n(y)}" r="{n(s * d["radius"])}" {look}/>')
        elif kind == "capsule":
            r, half = s * d["radius"], d["length"] / 2
            a, b = view.at(at.apply((0, 0, half))), view.at(at.apply((0, 0, -half)))
            turn = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
            out.append(f'<rect x="{n(-r)}" y="{n(-r)}" width="{n(math.dist(a, b) + 2 * r)}" height="{n(2 * r)}" rx="{n(r)}" {look} '
                       f'transform="translate({n(a[0])} {n(a[1])}) rotate({n(turn)})"/>')
        elif kind == "box":
            x, _, z = (c / 2 for c in d["size"])
            corners = [view.at(at.apply((i * x, 0, k * z))) for i, k in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            out.append(f'<polygon points="{" ".join(f"{n(a)},{n(b)}" for a, b in corners)}" {look}/>')
        else:
            raise WikiError(f"no way to draw a {kind} from the side yet")
    return "".join(out)


def frame(view: View, tf, size: float, named: bool = True) -> str:
    """The x and z axes of a frame. y points into the page."""
    o, out = view.at(tf.p), []
    for axis, name, color in (((1, 0, 0), "x", X), ((0, 0, 1), "z", Z)):
        d = tf.rotate(axis)
        end = o[0] + size * d[0], o[1] - size * d[2]
        out.append(arrow(o, end, color, 2))
        if named:
            out.append(text(o[0] + (size + 8) * d[0], o[1] - (size + 8) * d[2] + 4, name, "middle", color=color, bold=True))
    return "".join(out) + dot(o)


@lru_cache(maxsize=None)
def walker(offset: float = 0, swept: bool = False):
    """The walker; with a zero offset on the hinge between two knees, and with the range that a robot sets there."""
    data = json.loads(WALKER.read_text(encoding="utf-8"))
    edge = data["space"]["edge_types"]["knee_knee"]
    if offset:
        edge.update(joints={**edge["joints"], "zero_offset": {"hinge": offset}}, frames={})
    raw = copy.deepcopy(data["robots"]["walker"])
    raw["space"]["hash"] = cdrf.space_hash(data["space"])
    if swept:
        sweep = json.loads((SCHEMA_EXAMPLES / "limit_sweep.json").read_text(encoding="utf-8"))
        raw["edges"]["e1"]["joint_limits"] = sweep["robots"]["walker"]["edges"]["e1"]["joint_limits"]
    return cdrf.read({**data, "robots": {"walker": raw}}).robots["walker"]


# --- the drawings -----------------------------------------------------------------------------------------------------
def port_frames() -> str:
    """A knee in its own frame, with the frames of its two ports."""
    robot, view = walker(), View(4.4)
    knee = robot.element("nodes", "l0")
    length, ports = knee.feature("length"), {k: cdrf.pose_tf(p) for k, p in knee.type.field("frames.ports").items()}
    a, b = view.at(ports["in"].p), view.at(ports["out"].p)
    return svg((-95, -72, 430, 142), 480, "A knee from the side: its port in is at its near end, its port out at its far end, one length along x",
               part(view, robot, "l0", cdrf.Tf(), PART), frame(view, ports["in"], 42), frame(view, ports["out"], 42),
               text(a[0] - 34, a[1] + 5, "in", "end", bold=True), text(b[0] + 62, b[1] + 5, "out", bold=True),
               line((a[0], 34), (a[0], 54), width=0.8), line((b[0], 34), (b[0], 54), width=0.8),
               arrow(((a[0] + b[0]) / 2, 48), (a[0], 48), width=1), arrow(((a[0] + b[0]) / 2, 48), (b[0], 48), width=1),
               text((a[0] + b[0]) / 2, 64, f"length = {length:g} m", "middle"))


def layout() -> str:
    """The walker at rest, its parts numbered in the order the layout reaches them."""
    robot, view = walker(), View(3)
    lay, out = cdrf.layout(robot), []
    for k, node in enumerate(lay.order, 1):
        tf, left = lay.pose[node], lay.pose[node].p[0] < 0
        shape = next(iter(robot.element("nodes", node).type.field("shapes.geometry").values()))
        middle = view.at((tf * cdrf.pose_tf(shape["pose"])).p)
        root = node in lay.roots
        out += [part(view, robot, node, tf, GREY if root else PART if "Knee" in robot.element("nodes", node).type.id else GREEN)]
        x, y = (0, -102) if root else (middle[0] + (-46 if left else 46), middle[1] + 5)
        side = "middle" if root else "end" if left else "start"
        out += [f'<text x="{n(x)}" y="{n(y)}"' + (f' text-anchor="{side}"' if side != "start" else "") + f'><tspan font-weight="600">{k}. {node}</tspan>'
                + (", the root, at the world's origin" if root else f", by {lay.tree[node][1]}") + "</text>"]
    return svg((-230, -122, 460, 452), 520, "The walker from the side, at rest. Each part has its own frame, and a number: "
               + ", ".join(f"{k} {node}" for k, node in enumerate(lay.order, 1)), *out, *(frame(view, lay.pose[node], 30) for node in lay.order))


def hinge() -> str:
    """Two knees: the hinge between them at 0, turned, and with a zero offset."""
    by, out = 0.5, []
    plain, offset = walker(), walker(offset=by)
    key = ("edges", "e1", "hinge")
    for k, (robot, value, title) in enumerate(((plain, 0.0, "reads 0"), (plain, by, f"reads {by:g}"), (offset, 0.0, f"zero_offset {by:g}, reads 0"))):
        places, before = cdrf.poses(robot, {key: value}), cdrf.poses(plain, {})
        view = View(2.3, (k * 200 - 2.3 * 1000 * places["l0"].p[0], 0))
        joint = view.at(places["l1"].p)
        out += [part(view, robot, "l0", places["l0"], GREY), text(k * 200, -34, title, "middle", bold=True)]
        d = places["l1"].rotate((1, 0, 0))
        turned = math.atan2(-d[2], d[0])
        if turned - math.pi / 2 > 1e-6:
            out += [part(view, robot, "l1", before["l1"], "currentColor", faint=True), arc(joint, 74, math.pi / 2, turned, PART)]
        out += [part(view, robot, "l1", places["l1"], PART), f'<circle cx="{n(joint[0])}" cy="{n(joint[1])}" r="6" fill="var(--light)" stroke="currentColor" stroke-width="1.4"/>',
                *(line((joint[0] - 4, joint[1] - 4 * s), (joint[0] + 4, joint[1] + 4 * s)) for s in (1, -1))]
        if k == 0:
            out += [text(24, 60, "upper, held"), text(24, 168, "lower, moves"), text(24, 120, "axis y, into the page", size=SMALL)]
    return svg((-60, -54, 560, 286), 620, f"Three views of two knees on one hinge. At 0 they are in line. At {by:g} the lower one is turned clockwise. "
               f"With a zero offset of {by:g} it is turned as far when the hinge reads 0", *out)


def limits() -> str:
    """A hinge's stops and range on one number line, without and with a zero offset."""
    scale, out = 110, []
    for k, offset in enumerate((0.0, 0.5)):
        e, top = walker(offset=offset, swept=True).element("edges", "e1"), k * 138
        stops, allowed = e.type.field("joint_limits.stops")["hinge"], e.field("joint_limits.range")["hinge"]
        rows = (("stops", [s - offset for s in stops], GREY), ("range", allowed, Z), ("limits", e.field("joint_limits.limits")["hinge"], PART))
        out += [text(-330, top + 4, "no zero offset" if not offset else f"zero_offset {offset:g}", bold=True)]
        for i, (name, (lo, hi), color) in enumerate(rows):
            y = top + 26 + 24 * i
            out += [text(-330, y + 4, name), f'<rect x="{n(scale * lo)}" y="{n(y - 6)}" width="{n(scale * (hi - lo))}" height="12" rx="2" fill="{color}" fill-opacity="0.55"/>',
                    *(text(scale * at + side * 6, y + 4, f"{at:g}".replace("-", "−"), "end" if side < 0 else "start", SMALL) for at, side in ((lo, -1), (hi, 1)))]
        out += [line((0, top + 12), (0, top + 90), width=0.9, dashed=True), text(0, top + 103, "0", "middle", SMALL)]
    return svg((-335, -14, 540, 262), 580, "Stops, range and limits of a hinge as bars on a number line. A zero offset of 0.5 moves the stops by 0.5 and leaves the range", *out)


def shapes() -> str:
    """Every kind of shape there is, with its sizes."""
    def z(x: float, half: float) -> str:
        return line((x, half + 8), (x, -half - 8), Z, 0.9, True) + text(x + 4, -half - 8, "z", color=Z, size=SMALL)

    def length(x: float, half: float) -> str:
        return line((x, -half), (x, half)) + "".join(line((x - 3, y), (x + 3, y)) for y in (-half, half)) + text(x - 6, 4, "length", "end", SMALL)
    look = f'fill="{PART}" fill-opacity="0.35" stroke="{PART}"'
    drawn: dict[str, tuple[str, str]] = {
        "box": ("size", f'<path d="M-36 -12H20V28H-36ZM-36 -12L-20 -28H36L20 -12ZM20 -12L36 -28V12L20 28Z" {look}/>'
                + text(-8, 42, "x", "middle", SMALL) + text(33, 28, "y", size=SMALL) + text(-44, 12, "z", "end", SMALL)),
        "sphere": ("radius", f'<circle r="30" {look}/>' + dot((0, 0), 2) + line((0, 0), (30, 0)) + text(36, 4, "radius", size=SMALL)),
        "cylinder": ("radius, length", f'<path d="M-20 -24V24A20 6 0 0 0 20 24V-24" {look}/><ellipse cy="-24" rx="20" ry="6" {look}/>'
                     + z(0, 30) + line((0, -24), (20, -24)) + text(25, -24, "radius", size=SMALL) + length(-32, 24)),
        "capsule": ("radius, length", f'<rect x="-16" y="-36" width="32" height="72" rx="16" {look}/>' + z(0, 36) + line((0, -20), (16, -20)) + text(22, -18, "radius", size=SMALL) + length(-28, 20)),
        "ellipsoid": ("radii", f'<ellipse rx="40" ry="24" {look}/>' + dot((0, 0), 2) + line((0, 0), (40, 0)) + line((0, 0), (0, -24)) + text(46, 4, "radii", size=SMALL)),
        "mesh": ("file, scale", f'<path d="M-34 14L-22 -22L8 -32L36 -8L26 22L-6 30Z" {look}/>'
                 f'<path d="M-34 14L-4 -2L-22 -22M8 -32L-4 -2L36 -8M26 22L-4 -2L-6 30" fill="none" stroke="{PART}"/>')}
    there = [k for k in cdrf.standard_schemas()["shapes"].value_types["Shape"]["class"] if k != "pose"]
    if set(there) != set(drawn):
        raise WikiError(f"the drawing 'shapes' has {', '.join(drawn)}, and the schema has {', '.join(there)}")
    out = [f'<g transform="translate({190 * (k % 3)} {142 * (k // 3)})">{drawn[name][1]}{text(0, 62, name, "middle", bold=True)}{text(0, 77, drawn[name][0], "middle", SMALL)}</g>'
           for k, name in enumerate(there)]
    return svg((-90, -52, 560, 278), 600, f"The kinds of shape and their sizes: {', '.join(there)}", *out)


def symmetries() -> str:
    """A square plate before and after a quarter turn, and a knee, round about its length."""
    given = json.loads((SCHEMA_EXAMPLES / "symmetries.json").read_text(encoding="utf-8"))["space"]["node_types"]
    (turn,), (_,) = given["Plate"]["symmetries"]["turns"], given["Knee"]["symmetries"]["round"]
    order, out, r = turn["order"], [], 40
    if order != 4:
        raise WikiError("the drawing 'symmetries' shows a plate of order 4")
    for k, title in enumerate(("a plate", "after 1/4 of a turn")):
        ports = [(190 * k + sx * r, sy * r) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        out += [f'<rect x="{190 * k - r}" y="{-r}" width="{2 * r}" height="{2 * r}" rx="3" fill="{PART}" fill-opacity="0.35" stroke="{PART}"/>', dot((190 * k, 0)),
                text(190 * k, 78, title, "middle", bold=True)]
        for i, (x, y) in enumerate(ports):
            out += [f'<circle cx="{n(x)}" cy="{n(y)}" r="9" fill="var(--light)" stroke="currentColor"/>', text(x, y + 4, "abcd"[(i - k) % 4], "middle", SMALL)]
    out += [arc((0, 0), 20, -math.pi / 2, 0, Z), arrow((74, 0), (114, 0)),
            f'<rect x="335" y="-13" width="100" height="26" rx="13" fill="{PART}" fill-opacity="0.35" stroke="{PART}"/>', line((315, 0), (462, 0), Z, 1.2, True),
            f'<path d="M444 -19A7 19 0 1 1 441 17" fill="none" stroke="{Z}" stroke-width="1.6"/>', head((441, 17), math.pi * 1.15, Z), text(468, 4, "x", color=Z),
            text(385, 78, "a knee", "middle", bold=True), text(0, 95, f"turns: order {order}", "middle", SMALL), text(190, 95, "a port wherever there was one", "middle", SMALL),
            text(385, 95, "round: any turn about x", "middle", SMALL)]
    return svg((-65, -58, 550, 162), 600, "A square plate with a port at each corner looks the same after a quarter turn; a knee looks the same after any turn about its length", *out)


def sensor() -> str:
    """The sensor of the walker's second knee, and which way is towards the root."""
    robot, view = walker(), View(3.4)
    lay, s = cdrf.layout(robot), robot.element("nodes", "l1").type.field("sensors.sensors")["tip"]
    base = lay.pose["l1"].p
    places = {k: cdrf.Tf(lay.pose[k].R, tuple(a - b for a, b in zip(lay.pose[k].p, base))) for k in ("l1", "f0")}
    at = places["l1"] * cdrf.pose_tf(s["pose"])
    x, y = view.at(at.p)
    return svg((-190, -42, 430, 268), 460, "A knee with its sensor at its far end. The sensor's x axis points on along the leg, and the root is the other way",
               part(view, robot, "l1", places["l1"], PART), part(view, robot, "f0", places["f0"], GREEN), frame(view, at, 44),
               arrow((-52, y - 20), (-52, 0), width=2), text(-62, y / 2 - 6, "towards the root", "end"), text(-62, y / 2 + 10, "the way a load goes", "end", SMALL),
               text(34, 60, "l1, the knee"), text(x + 62, y + 5, f"tip, a {s['kind']} sensor", bold=True), text(34, y + 52, "f0, the foot"))


DRAWINGS: dict[str, Callable[[], str]] = {"port-frames": port_frames, "layout": layout, "hinge": hinge, "limits": limits, "shapes": shapes,
                                          "symmetries": symmetries, "sensor": sensor}


def drawing(name: str) -> str:
    if name not in DRAWINGS:
        raise WikiError(f"there is no drawing {name!r}: there are {', '.join(DRAWINGS)}")
    return DRAWINGS[name]()


def make(site: pages.Site) -> None:
    for page in site.pages():
        old = site.read(page)
        try:
            new = pages.fill(old, "drawing", lambda r: drawing(r.args))
        except WikiError as e:
            raise WikiError(f"{pages.said(page)}: {e}") from None
        if new != old:
            site.write(page, new)


if __name__ == "__main__":
    sys.exit(pages.main(make))
