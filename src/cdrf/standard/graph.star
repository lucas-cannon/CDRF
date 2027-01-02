"""The graph schema's rules, and the functions constraints and expressions call as graph.<name>."""

def two_ends(x):
    """An edge type has exactly two ends, and each takes at least one port type."""
    n = len(x.field("graph.ends"))
    problems = [] if n == 2 else ["an edge type has two ends, and this has %d" % n]
    return problems + ["end '%s' takes no port type" % name for name, end in x.field("graph.ends").items() if not end["port_type"]]

def ends_take_port_types_there_are(x):
    """Every port type an end takes is the type of some port in the space."""
    there = {port["type"]: True for n in x.elements("node_types") for port in n.field("graph.ports").values()}
    return ["edge type '%s': end '%s' takes port type '%s', and no port has it" % (e.id, name, t)
            for e in x.elements("edge_types") for name, end in e.field("graph.ends").items()
            for t in end["port_type"] if t not in there]

def fits_its_type(x):
    """An edge attaches every end of its type, each to a port of a type that end takes."""
    problems = []
    ends = x.field("graph.ends")
    for name, allowed in x.type().field("graph.ends").items():
        end = ends.get(name)
        if end == None:
            problems.append("end '%s' is not attached" % name)
            continue
        type = x.element("nodes", end["node"]).field("graph.ports")[end["port"]]["type"]
        if type not in allowed["port_type"]:
            problems.append("end '%s' takes port type %s, and %s.%s is of type '%s'" % (
                name, ", ".join(allowed["port_type"]), end["node"], end["port"], type))
    return problems

def port_once(x):
    """No port takes two edges."""
    problems, used = [], {}
    for edge in x.elements("edges"):
        for end in edge.field("graph.ends").values():
            port = end["node"] + "." + end["port"]
            if port in used:
                problems.append("port %s is used twice: by %s and %s" % (port, used[port], edge.id))
            used[port] = edge.id
    return problems

def one_kind_a_role(x):
    """A role says which nodes or which edges can play it: one of the two, and not both."""
    return ["role '%s' must say either 'node' or 'edge'" % name
            for name, role in x.field("graph.roles").items()
            if (role["node"] == None) == (role["edge"] == None)]

def members_play_their_roles(x):
    """Every role of a hyperedge's type has one member, a node or an edge of a type the role allows."""
    problems = []
    members = x.field("graph.members")
    for name, role in x.type().field("graph.roles").items():
        kind = "node" if role["node"] != None else "edge"
        other = "edge" if kind == "node" else "node"
        member = members.get(name)
        if member == None:
            problems.append("role '%s' has no member" % name)
        elif member[kind] == None or member[other] != None:
            problems.append("role '%s' takes one %s" % (name, kind))
        else:
            type = (x.element("nodes", member[kind]) if kind == "node" else x.element("edges", member[kind])).type().id
            if type not in role[kind]:
                problems.append("role '%s' takes %s, and '%s' is a %s" % (name, ", ".join(role[kind]), member[kind], type))
    return problems

# --- functions ---

def nodes(x, types=None):
    """The robot's nodes, or those of the types that match."""
    return x.robot().elements("nodes", types=types)

def edges(x, types=None):
    """The robot's edges, or those of the types that match."""
    return x.robot().elements("edges", types=types)

def hyperedges(x, types=None):
    """The robot's hyperedges, or those of the types that match."""
    return x.robot().elements("hyperedges", types=types)

def _joined(x):
    """Each node's id with the ids of the nodes it is joined to, once per edge."""
    joined = {n.id: [] for n in x.robot().elements("nodes")}
    for edge in x.robot().elements("edges"):
        a, b = [end["node"] for end in edge.field("graph.ends").values()]
        joined[a].append(b)
        joined[b].append(a)
    return joined

def neighbors(x, node):
    """The nodes joined to the node with this id, each once."""
    return [x.robot().element("nodes", id) for id in {id: True for id in _joined(x)[node]}]

def is_connected(x):
    """Whether edges join all the nodes into one piece. A robot with no nodes is not connected."""
    joined = _joined(x)
    if not joined:
        return False
    reached = list(joined)[:1]
    seen = {reached[0]: True}
    for _ in range(len(joined)):
        reached = [b for a in reached for b in joined[a] if b not in seen]
        seen.update({b: True for b in reached})
    return len(seen) == len(joined)

def is_tree(x):
    """Whether it is connected and has no loop."""
    return is_connected(x) and len(x.robot().elements("edges")) == len(x.robot().elements("nodes")) - 1
