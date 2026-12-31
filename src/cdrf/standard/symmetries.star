"""The symmetries schema's rules: a part's turns make a group that can be worked out, and take its ports to its ports."""

load("cdrf", "atan2", "cos", "floor", "pi", "sin", "sqrt")

NEAR = 1e-5     # metres: points closer than this are one point
ALIGNED = 1e-4  # radians: directions and turns closer than this are the same
MOST = 120      # places turns may take their axis of highest order to; a regular solid's take it to at most 30

# --- vectors and lines ---

def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]

def _cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]

def _add(p, a, by=1):
    return [p[i] + by * a[i] for i in range(3)]

def _length(a):
    return sqrt(_dot(a, a))

def _off(line, point):
    """How far a point is from a line."""
    return _length(_cross(_add(point, line["through"], -1), line["axis"]))

def _near(a, b):
    return _length(_add(a, b, -1)) <= NEAR

def _parallel(a, b):
    return _length(_cross(a["axis"], b["axis"])) <= ALIGNED

def _line(turn, order):
    size = _length(turn["axis"])
    return {"axis": [c / size for c in turn["axis"]], "through": turn["through"], "order": order}

def _written(x):
    """Every entry as a line, a round one with order 0."""
    return ([_line(t, t["order"]) for t in x.field("symmetries.turns")] +
            [_line(r, 0) for r in x.field("symmetries.round")])

def _together(a, b):
    """The order that turns of orders a and b about one line make: their least common multiple."""
    x, y = a, b
    for _ in range(2000):  # Euclid's steps; far more than any number in a file needs
        if y == 0:
            break
        x, y = y, x % y
    return 0 if x == 0 else a // x * b

def _lines(x):
    """Each axis once, with the order that all the turns about it make together."""
    lines = []
    for new in _written(x):
        same = [old for old in lines if _parallel(old, new) and _off(old, new["through"]) <= NEAR]
        if same:
            same[0]["order"] = _together(same[0]["order"], new["order"])
        else:
            lines.append(new)
    return lines

def _centre(lines):
    """The point nearest to all the lines (least squares), or None when they are parallel."""
    rows, right = [[0, 0, 0] for _ in range(3)], [0, 0, 0]
    for line in lines:  # each adds what is across it: 1 - a * a'
        a = line["axis"]
        across = _add(line["through"], a, -_dot(line["through"], a))
        for i in range(3):
            rows[i] = [rows[i][k] + (1 if i == k else 0) - a[i] * a[k] for k in range(3)]
            right[i] += across[i]
    x, y, z = _cross(rows[1], rows[2]), _cross(rows[2], rows[0]), _cross(rows[0], rows[1])
    det = _dot(rows[0], x)
    if det <= ALIGNED * ALIGNED:
        return None
    return [(right[0] * x[i] + right[1] * y[i] + right[2] * z[i]) / det for i in range(3)]

# --- turns, as quaternions x, y, z, w ---

def _turn(line):
    half = pi / line["order"]
    return [c * sin(half) for c in line["axis"]] + [cos(half)]

def _after(a, b):
    """The turn b, then the turn a."""
    v = _add(_add(_cross(a, b), b, a[3]), a, b[3])
    return v + [a[3] * b[3] - _dot(a, b)]

def _differ_about(line, a, b):
    """Whether a is b after some turn about a line that the line's own order makes."""
    d = _after([-b[0], -b[1], -b[2], b[3]], a)
    if _length(_cross(d, line["axis"])) > ALIGNED:
        return False
    one = 2 * pi / line["order"]
    steps = 2 * atan2(_dot(d, line["axis"]), d[3]) / one
    return abs(steps - floor(steps + 0.5)) * one <= ALIGNED

def _closes(lines):
    """Whether turns about several lines through one point come back to the start.

    It counts them a line's worth at a time, all the turns about the line of highest order counting as one. So a
    part with a high order that may also be turned over is no slower than any other.
    """
    main = lines[0]
    for line in lines:
        if line["order"] > main["order"]:
            main = line
    turns, found = [_turn(line) for line in lines], [[0, 0, 0, 1]]
    for i in range(MOST + 1):
        if i == len(found):
            return True
        for turn in turns:
            new = _after(turn, found[i])
            if not any([_differ_about(main, new, old) for old in found]):
                found.append(new)
    return False

# --- the rules ---

def turns_fit_together(x):
    """The turns make a finite set of motions, every turn about one axis, or every turn about one point."""
    lines = _lines(x)
    if len(lines) < 2:
        return []
    centre = _centre(lines)
    if centre == None or any([_off(line, centre) > NEAR for line in lines]):
        return ["the axes of a part's symmetries must all cross in one point, and these do not"]
    round = [line for line in lines if line["order"] == 0]
    if len(round) > 1:
        return []  # a ball
    if round:
        fits = [line == round[0] or line["order"] == 2 and abs(_dot(line["axis"], round[0]["axis"])) <= ALIGNED for line in lines]
        return [] if all(fits) else ["with one round axis, any other must be at a right angle to it and of order 2; " +
                                     "a ball has two round axes"]
    return [] if _closes(lines) else ["the turns do not fit together: one after another, they take the part to more than %d places" % MOST]

def _image(line, point):
    """Where a turn takes a point."""
    q, p = _turn(line), _add(point, line["through"], -1)
    twice = [2 * c for c in _cross(q, p)]
    return _add(_add(point, twice, q[3]), _cross(q, twice))

def ports_land_on_ports(x):
    """Every turn takes each port to the place of a port of the same type."""
    poses, problems = x.field("frames.ports", default={}), []
    ports = [(name, port["type"], poses[name]["xyz"]) for name, port in x.field("graph.ports").items() if name in poses]
    for line in _written(x):
        for name, type, at in ports:
            if line["order"] == 0:
                if _off(line, at) > NEAR:
                    problems.append("port '%s' is not on the round axis, so a turn takes it to where there is no port" % name)
                continue
            same = [other[2] for other in ports if other[1] == type]
            to, says = _image(line, at), "a turn of order %d takes port '%s' " % (line["order"], name)
            there = [other[0] for other in ports if _near(other[2], to)]
            if not there:
                problems.append(says + "to %s, where there is no port" % to)
            elif len([p for p in same if _near(p, to)]) < len([p for p in same if _near(p, at)]):
                problems.append(says + "to port '%s', but not every port there has one of the same type to go to" % there[0])
            elif _off(line, at) > NEAR and line["order"] > len(same):  # steps too small to see, one by one
                problems.append(says + "to more places than there are ports of its type")
    return problems
