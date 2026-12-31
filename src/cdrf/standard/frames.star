"""The frames schema's checks, and the functions constraints and expressions call as frames.<name>."""

load("cdrf", "sqrt")

def unit_length(v):
    length = sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])
    return [] if abs(length - 1) <= 1e-6 else ["a direction has length 1, and this has %s" % length]

def _unplaced(type):
    poses = type.field("frames.ports", default={})
    return ["port '%s' of '%s' has no pose in frames.ports" % (port, type.id)
            for port in type.field("graph.ports") if port not in poses]

def every_port_has_a_pose(x):
    return [problem for type in x.elements("node_types") for problem in _unplaced(type)]

def every_port_used_has_a_pose(x):
    """The same in a robot, for a type whose poses are known only there."""
    return [problem for node in x.elements("nodes") for problem in _unplaced(node.type())]

# --- functions ---

def _placed(x):
    return x.robot().field("frames.layout")

def _node(x, id):
    return x.robot().element("nodes", id)

def roots(x):
    """The nodes the robot is built out from, one for each separate piece."""
    return [_node(x, p["node"]) for p in _placed(x) if p["parent"] == None]

def parent(x, node):
    """The node that the one with this id was reached from, or None for a root."""
    up = {p["node"]: p["parent"] for p in _placed(x)}[node]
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
    far = {}
    for p in _placed(x):
        far[p["node"]] = 0 if p["parent"] == None else far[p["parent"]] + 1
    return max([0] + list(far.values())) if node == None else far[node]

def position(x, node, point=[0, 0, 0]):
    """Where a point given in a node's frame is in the world, with every joint at rest."""
    p = {p["node"]: p for p in _placed(x)}[node]
    return [p["position"][i] + sum([p["rotation"][i][k] * point[k] for k in range(3)]) for i in range(3)]
