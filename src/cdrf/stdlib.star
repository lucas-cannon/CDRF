# CDRF standard library; Python numerical callbacks are explicit runtime capabilities.
def checked(value):
    """The value itself, with tuples as lists; it fails when a number in it is not finite."""
    kind = type(value)
    if kind == "float" and (value != value or value > 1.7976931348623157e308 or value < -1.7976931348623157e308):
        fail("result is not a finite number")
    if kind == "list" or kind == "tuple":
        return [checked(v) for v in value]
    if kind == "dict":
        return {checked(k): checked(v) for k, v in value.items()}
    return value

def distinct(values):
    """The values in the order they first come, each once."""
    return list({v: True for v in values})

def average(values, **options):
    """The mean of the values. Of no values it is the default, and without one it fails."""
    if not values:
        if "default" in options:
            return options["default"]
        fail("average requires a nonempty collection or default")
    return sum(values) / len(values)
