"""The rigid_body schema's rule."""

def has_a_mass(x):
    """A rigid body has a mass of more than 0, stated or worked out from its shapes."""
    inertial = x.field("rigid_body.inertial", default=None)
    if inertial != None:
        return [] if inertial["mass"] > 0 else ["a rigid body has a mass of more than 0"]
    solid = x.field("rigid_body.solid")
    shapes = x.field("collision.shapes", default={}) if solid == "collision" else x.field("visual.shapes", default={})
    if not shapes:
        return ["a rigid body needs a mass: it states none, and has no %s shape to work one out from" % solid]
    if x.field("rigid_body.density", default=None) == None:
        made = x.field("materials.shapes", default={})
        bare = [s for s in shapes
                if s not in made or x.element("material_types", made[s]["material"]).field("materials.density", default=None) == None]
        if bare:
            return ["a rigid body needs a mass: it states none, and has no density for shape %s" % ", ".join(["'%s'" % s for s in bare])]
    meshes = [s for s in shapes if x.field("shapes.geometry")[s]["mesh"] != None]
    return ["a rigid body needs a mass: it states none, and a mesh can't be filled (%s): it must be readable, closed, and have its triangles facing outward"
            % ", ".join(["'%s'" % s for s in meshes])]
