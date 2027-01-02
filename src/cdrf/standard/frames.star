"""The frames schema's checks, and the functions constraints and expressions call as frames.<name>."""

load("cdrf", "sqrt")

def unit_length(v):
    """A direction has length 1, to within a millionth."""
    length = sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])
    return [] if abs(length - 1) <= 1e-6 else ["a direction has length 1, and this has %s" % length]

def every_port_has_a_pose(x):
    """Every port of a node type has a pose, which may be an empty one."""
    poses = x.field("frames.ports", default={})
    return ["port '%s' has no pose in frames.ports" % port for port in x.field("graph.ports") if port not in poses]

def _pieces(x):
    """The ids of the nodes of each separate piece, in the order of nodes."""
    joined = {n.id: [] for n in x.elements("nodes")}
    for edge in x.elements("edges"):
        ends = [end["node"] for end in edge.field("graph.ends").values()]
        for a in ends:
            joined[a].extend(ends)
    pieces, seen = [], {}
    for start in joined:
        if start in seen:
            continue
        seen[start] = len(pieces)
        reached = [start]
        for _ in joined:
            if not reached:
                break
            now, reached = reached, []
            for a in now:
                for b in joined[a]:
                    if b not in seen:
                        seen[b] = len(pieces)
                        reached.append(b)
        pieces.append([])
    for node in joined:
        pieces[seen[node]].append(node)
    return pieces

def one_root_a_piece(x):
    """Each separate piece of a robot has exactly one node marked as its root."""
    problems = []
    marked = {n.id: True for n in x.elements("nodes") if n.field("frames.root", default=False)}
    for piece in _pieces(x):
        roots = [n for n in piece if n in marked]
        if not roots:
            some = ", ".join(piece[:5]) + (", …" if len(piece) > 5 else "")
            problems.append("no root is marked in the piece of %s: one of its nodes needs \"frames\": {\"root\": true}" % some)
        elif len(roots) > 1:
            problems.append("%s are marked as roots, and are in one piece: a piece has one root" % ", ".join(roots))
    return problems

# --- functions ---

def _placed(x):
    return x.robot().field("frames.layout")

def _place(x, node):
    """Where the layout has a node."""
    _node(x, node)
    for p in _placed(x):
        if p["node"] == node:
            return p
    fail("node '%s' has no place: its piece of the robot marks no root" % node)

def _node(x, id):
    return x.robot().element("nodes", id)

def roots(x):
    """The nodes marked as roots, one for each separate piece."""
    return [_node(x, p["node"]) for p in _placed(x) if p["parent"] == None]

def parent(x, node):
    """The node that the one with this id was reached from, or None for a root."""
    up = _place(x, node)["parent"]
    return None if up == None else _node(x, up)

def children(x, node):
    """The nodes reached from the one with this id."""
    _node(x, node)
    return [_node(x, p["node"]) for p in _placed(x) if p["parent"] == node]

def subtree(x, node):
    """The node with this id and all that hangs from it."""
    _node(x, node)
    inside = {node: True}
    for p in _placed(x):  # a parent comes before its children
        if p["parent"] in inside:
            inside[p["node"]] = True
    return [_node(x, id) for id in inside]

def depth(x, node=None):
    """How many edges a node is from its root; without a node, the most of any."""
    if node != None:
        _place(x, node)
    far = {}
    for p in _placed(x):
        far[p["node"]] = 0 if p["parent"] == None else far[p["parent"]] + 1
    return max([0] + list(far.values())) if node == None else far[node]

def position(x, node, point=[0, 0, 0]):
    """Where a point given in a node's frame is in the world, with every joint at rest."""
    p = _place(x, node)
    return [p["position"][i] + sum([p["rotation"][i][k] * point[k] for k in range(3)]) for i in range(3)]
