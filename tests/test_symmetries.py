"""The symmetries schema: what a part's turns may be, and a search's test for duplicate attachments rebuilt from a file."""
import itertools
import json
import math
import time
from collections import Counter

import cdrf
import pytest
from cdrf.frames import rpy_matrix

from attachments import Symmetry, attachments, distinct
from newform import ROOT, edit, problems, read

PARTS = json.loads((ROOT / "tests" / "fixtures" / "symmetric.cdrf").read_text())
T = "space|node_types"
X, Y, Z = [1, 0, 0], [0, 1, 0], [0, 0, 1]


def turn(axis, order, through=(0, 0, 0)):
    size = math.hypot(*axis)
    return {"axis": [a / size for a in axis], "through": list(through), "order": order}


def round_(axis, through=(0, 0, 0)):
    return {"axis": axis, "through": list(through)}


def part(turns=(), rounds=(), ports=None):
    """A file with one part, with no ports unless they are given as name → (type, place)."""
    ports = ports or {}
    return {"cdrf": "5.0", "space": {"name": "t/part", "schemas": {s: {"version": "1.0"} for s in ("graph", "frames", "symmetries")}, "node_types": {
        "P": {"graph": {"ports": {n: {"type": t} if t else {} for n, (t, _) in ports.items()}},
              "frames": {"ports": {n: {"xyz": list(at)} for n, (_, at) in ports.items()}},
              "symmetries": {"turns": list(turns), "round": list(rounds)}}}}}


# --- the duplicate test, from the file alone ------------------------------------------------------------------------------
# Each part that hangs on the hub: the ways to attach it, and the motions of its own, which each make those ways alike.
WAYS = {"Block": (4, 1), "Plate": (4, 4), "Clamp": (8, 2), "Cube": (24, 24), "Rod": (8, 8)}


def test_the_duplicate_test_can_be_rebuilt_from_the_file():
    file = read(PARTS)
    found = attachments(file)
    count = lambda some: Counter((a.parent, a.child) for a in some)
    # A part on the hub: one of each set of ways that its symmetries make alike. The hub on a part: all of them.
    assert count(found) == {pair: ways for p, (ways, _) in WAYS.items() for pair in (("Hub", p), (p, "Hub"))}
    assert count(distinct(file, found)) == {**{("Hub", p): ways // alike for p, (ways, alike) in WAYS.items()},
                                            **{(p, "Hub"): ways for p, (ways, _) in WAYS.items()}}
    assert (len(found), len(distinct(file, found))) == (96, 59)
    assert len(distinct(file, found, symmetries=False)) == 96, "no two are in the same place"


def test_without_its_symmetries_the_file_gives_no_duplicates():
    data = PARTS
    for p in ("Plate", "Clamp", "Cube", "Rod"):
        data = edit(data, f"{T}|{p}|symmetries")
    file = read(data)
    assert len(distinct(file, attachments(file))) == 96


# --- which turns fit together ---------------------------------------------------------------------------------------------
GOLDEN = (1 + math.sqrt(5)) / 2
GROUPS = {  # the turns that are written → how many motions they make
    "none": ([], 1),
    "a half turn": ([turn(Y, 2)], 2), "one line twice": ([turn(Z, 4), turn([0, 0, -1], 6, (0, 0, 3))], 12),
    "a high order": ([turn(Z, 97)], 97), "a plate that turns over": ([turn(Z, 5), turn(X, 2)], 10),
    "a gear that turns over": ([turn(X, 2, (0, 0, 1)), turn(Z, 200)], 400), "two half turns": ([turn(X, 2), turn([1, 1, 0], 2)], 8),
    "tetrahedron": ([turn([1, 1, 1], 3), turn(Z, 2)], 12), "cube": ([turn(X, 4), turn(Y, 4)], 24),
    "cube by a corner and an edge": ([turn([1, 1, 1], 3), turn([1, 1, 0], 2)], 24), "icosahedron": ([turn([0, 1, GOLDEN], 5), turn([1, 1, 1], 3)], 60),
    "icosahedron by half turns": ([turn(X, 2), turn([GOLDEN, 1, GOLDEN - 1], 2), turn([1, GOLDEN - 1, GOLDEN], 2), turn(Y, 2)], 60),
}


@pytest.mark.parametrize("name", GROUPS)
def test_turns_that_fit_together(name):
    turns, motions = GROUPS[name]
    file = read(part(turns))
    assert len(Symmetry(file.types["node_types"]["P"]).motions) == motions


def test_turns_about_a_point_away_from_the_origin():
    at = (0.3, -0.2, 0.1)
    assert problems(part([turn([1, 1, 1], 3, at), turn(Z, 4, (0.3, -0.2, 7))])) == ""
    assert problems(part([turn(X, 2, (5, 0.2, 0.1)), turn(Y, 2, (1, 3, 0.1)), turn(Z, 2, (1, 0.2, 9))])) == ""


@pytest.mark.parametrize("turns, round, message", [
    ([turn(Z, 2), turn(Z, 2, (1, 0, 0))], [], "must all cross in one point"),
    ([turn(X, 2), turn(Y, 2, (0, 0, 3e-5))], [], "must all cross in one point"),
    ([turn(X, 2), turn(Y, 2), turn(Z, 2, (0.1, 0, 0))], [], "must all cross in one point"),
    ([turn(Z, 3), turn([0, 1, 1], 3)], [], "more than 120 places"),
    ([turn(X, 2), turn([math.cos(1), math.sin(1), 0], 2)], [], "more than 120 places"),
    ([turn(Z, 4), turn(Z, 3), turn([1, 1, 1], 3)], [], "more than 120 places"),
    ([turn(Z, 3)], [round_(X)], "with one round axis"),
    ([turn([1, 0, 0.001], 2)], [round_(Z)], "with one round axis"),
    ([turn([0, 1, 1], 2)], [round_(Z)], "with one round axis"),
    ([], [round_(Z), round_(Z, (1, 0, 0))], "must all cross in one point"),
])
def test_turns_that_do_not(turns, round, message):
    said = problems(part(turns, round))
    assert message in said and said.count("\n") == 0


@pytest.mark.parametrize("turns, round", [
    ([], [round_(Z)]), ([turn(Z, 7)], [round_(Z)]), ([turn(X, 2, (0, 0, 5)), turn(Y, 2, (0, 0, 5))], [round_(Z)]),
    ([], [round_(Z), round_(X)]), ([turn([1, 2, 3], 5)], [round_(Z), round_(X)]), ([], [round_(Z), round_([0, 0, -1], (0, 0, 2))])])
def test_round_parts(turns, round):
    assert problems(part(turns, round)) == ""


def test_what_the_symmetries_of_round_parts_hold():
    group = lambda *p: Symmetry(read(part(*p)).types["node_types"]["P"])
    spin, over = cdrf.Tf(rpy_matrix(0, 0, 1.234)), cdrf.Tf(rpy_matrix(math.pi, 0, 0.4))
    assert group([], [round_(Z)]).has(spin) and not group([], [round_(Z)]).has(over)
    both = group([turn(X, 2), turn([math.cos(1), math.sin(1), 0], 2)], [round_(Z)])
    assert len(both.motions) == 2 and both.has(spin) and both.has(over) and not both.has(cdrf.Tf(rpy_matrix(1, 0, 0)))
    ball = group([], [round_(Z, (1, 0, 5)), round_(X, (3, 0, 2))])
    at = cdrf.Tf(p=(1, 0, 2))
    assert ball.has(at * cdrf.Tf(rpy_matrix(1, 2, 3)) * at.inverse()) and not ball.has(spin)


def test_how_fine_half_turns_may_be():
    at = lambda degrees: [turn(X, 2), turn([math.cos(math.radians(degrees)), math.sin(math.radians(degrees)), 0], 2)]
    assert problems(part(at(1.5))) == "" and "more than 120 places" in problems(part(at(1)))
    assert problems(part([turn(X, 2), turn(Z, 360)])) == "", "the same part, written with the turn of high order"


ROUNDED = [0.57735, 0.57735, 0.577351], [0.707107, 0.707107, 0]


@pytest.mark.parametrize("turns, motions", [
    ([{"axis": ROUNDED[0], "order": 3}, {"axis": ROUNDED[1], "order": 2}, {"axis": Z, "order": 4}], 24),
    ([{"axis": [0.267261, 0.534522, 0.801784], "order": 4}, {"axis": [0.948683, 0, -0.316228], "order": 2}], 8),
])
def test_axes_written_to_six_digits_fit_together(turns, motions):
    assert len(Symmetry(read(part(turns)).types["node_types"]["P"]).motions) == motions


def test_points_written_to_a_micrometre_fit_together_in_any_order():
    """Axes at a small angle leave the point where they cross uncertain along them, which must not refuse the part."""
    axes = [(math.cos(math.radians(a)), math.sin(math.radians(a)), 0) for a in (0, 3, 90)]
    centre = (0.1234567, -0.0765432, 0.0333333)
    lines = [turn(a, 2, [round(c + by * x, 6) for c, x in zip(centre, a)]) for a, by in zip(axes, (0.2, -0.3, 0.1))]
    for some in itertools.permutations(lines):
        assert problems(part(some)) == ""


def test_the_check_is_quick_enough_to_run_in_every_robot():
    file = read(part([turn([0, 1, GOLDEN], 5), turn([1, 1, 1], 3)]))
    robot = {"space": {"name": "t/part", "hash": file.space_hash}, "nodes": {str(i): {"type": "P", "frames": {"root": True}} for i in range(10)}}
    start = time.perf_counter()
    file.robot(robot)
    assert time.perf_counter() - start < 2, "ten icosahedra, with much to spare"


# --- ports ----------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("turns, round, ports, message", [
    ([turn(Z, 4)], [], {"a": ("s", X), "b": ("s", Y)}, "a turn of order 4 takes port 'b' to"),
    ([turn(Z, 4)], [], {"a": ("s", X), "b": ("s", Y)}, "where there is no port"),
    ([turn(Z, 2)], [], {"a": ("s", X), "b": ("t", [-1, 0, 0])}, "a turn of order 2 takes port 'a' to port 'b', but not every port"),
    ([turn(Z, 2)], [], {"a": ("s", X), "b": (None, [-1, 0, 0])}, "of the same type"),
    ([turn(Z, 2)], [], {"a": ("s", X), "b": ("s", X), "c": ("s", [-1, 0, 0])}, "not every port there has one"),
    ([turn(Z, 70000)], [], {"a": ("s", [0.01, 0, 0])}, "to more places than there are ports of its type"),
    ([turn(Z, 2), turn(X, 2)], [], {"a": ("s", [0, 1, 0.2]), "b": ("s", [0, -1, 0.2])}, "a turn of order 2 takes port 'a' to [0"),
    ([turn(Z, 2), turn(Z, 3)], [], {"a": ("s", X), "b": ("s", [-1, 0, 0])}, "a turn of order 3 takes port 'a'"),
    ([turn(Z, 4)], [], {n: ("s", at) for n, at in zip("abcd", ([0.010001, 0, 0], [0, 0.01, 0], [-0.01, 0, 0], [0, -0.01, 0]))}, ""),
    ([], [round_(Z)], {"a": ("s", X)}, "port 'a' is not on the round axis"),
    ([turn(Z, 2)], [], {"a": ("s", X), "b": ("s", [-1, 0, 0])}, ""),
    ([turn(Z, 2, (0.5, 0, 0))], [], {"a": (None, X), "b": (None, [0, 0, 0])}, ""),
    ([turn(Z, 2)], [], {"a": ("s", X), "b": ("t", [-1, 0, 0]), "c": ("s", [-1, 0, 0]), "d": ("t", X)}, ""),
    ([], [round_(Z)], {"a": ("s", [0, 0, 2]), "b": ("t", [0, 0, 0])}, ""),
])
def test_every_turn_takes_the_ports_to_ports(turns, round, ports, message):
    said = problems(part(turns, round, ports))
    assert message in said and bool(said) == bool(message)


def test_an_axis_may_point_either_way():
    """A turn the other way round is one of the same motions."""
    third = [(math.cos(a), math.sin(a), 0) for a in (0, 2 * math.pi / 3, 4 * math.pi / 3)]
    ports = {f"p{i}": ("s", at) for i, at in enumerate(third)}
    assert problems(part([turn(Z, 3)], ports=ports)) == problems(part([turn([0, 0, -1], 3)], ports=ports)) == ""


# --- in a file --------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("path, value, message", [
    (f"{T}|Plate|symmetries|turns|0|order", 1, "outside"),
    (f"{T}|Plate|symmetries|turns|0|order", 2.5, "expected integer"),
    (f"{T}|Plate|symmetries|turns|0|axis", [0, 0, 2], "a direction has length 1"),
    (f"{T}|Plate|symmetries|turns", [{"axis": Z}], "order"),
    (f"{T}|Rod|symmetries|round", [{"through": Z}], "axis"),
    (f"{T}|Rod|symmetries|mirror", [], "unknown entry 'mirror'"),
])
def test_what_is_refused(path, value, message):
    assert message in problems(edit(PARTS, path, value))


def test_a_turn_may_follow_a_feature_and_is_checked_in_each_robot():
    """A rod whose half turn is about a fixed point is the same after it at one length only."""
    data = edit(PARTS, f"{T}|Rod|symmetries|turns|0|through", [0, 0, 0.05])
    rod = lambda length: {"nodes": {"r": {"type": "Rod", "frames": {"root": True}, "features": {"length": length}}}}
    assert problems(edit(data, "robots", {"r": rod(0.1)})) == ""
    assert "/robots/r/nodes/r: a turn of order 2 takes port 'near' to" in problems(edit(data, "robots", {"r": rod(0.2)}))
    assert problems(edit(PARTS, "robots", {"r": rod(0.2)})) == "", "with the point at half the length"


def test_symmetries_count_in_the_hash_and_their_defaults_do_not():
    hash = lambda data: cdrf.space_hash(data["space"])
    assert hash(PARTS) != hash(edit(PARTS, f"{T}|Plate|symmetries|turns|0|order", 2))
    assert hash(PARTS) == hash(edit(PARTS, f"{T}|Cube|symmetries|turns|0|through", [0, 0, 0]))
    assert hash(PARTS) == hash(edit(PARTS, f"{T}|Cube|symmetries|round", []))
