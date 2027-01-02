"""The solver schema's check."""

def above_zero(v):
    """The number is more than 0."""
    return [] if v > 0 else ["must be more than 0, not %s" % v]
