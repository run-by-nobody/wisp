"""Type checks shared by the library modules. A wrong type is a bug: Panic."""
from wisp.values import Panic, type_name


def want(fname, v, *types):
    t = type_name(v)
    if t not in types:
        raise Panic("%s: expected %s, got %s" % (fname, " or ".join(types), t))
    if t == "result":
        v.handled = True    # the drop rule: a library function that asks for a result has looked at it
    return v


def want_num(fname, v):
    return want(fname, v, "int", "float")


def want_bool(fname, v):
    if not isinstance(v, bool):
        raise Panic("%s: the function must return a bool, got %s" % (fname, type_name(v)))
    return v
