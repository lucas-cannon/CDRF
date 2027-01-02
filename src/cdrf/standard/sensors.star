"""The sensors schema's check."""

def fits_its_kind(v):
    """A camera has camera settings and no other sensor does, and only a rangefinder has a max_range."""
    said = []
    if (v["camera"] != None) != (v["kind"] == "camera"):
        said.append("a sensor has 'camera' settings when it is a camera, and only then")
    if v["max_range"] != None and v["kind"] != "rangefinder":
        said.append("only a rangefinder has a max_range")
    return said
