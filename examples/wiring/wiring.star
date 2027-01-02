def enough_sockets(x):
    """Every cable of the joins at a part has a socket there."""
    used = 0
    for edge in x.robot().elements("edges"):
        if x.id in [end["node"] for end in edge.field("graph.ends").values()]:
            used += edge.field("wiring.cables", default=0)
    sockets = x.field("wiring.sockets")
    return [] if used <= sockets else ["%d cables, but %d sockets" % (used, sockets)]

def cables(x):
    """The cables in the whole robot."""
    return sum([edge.field("wiring.cables", default=0) for edge in x.robot().elements("edges")])
