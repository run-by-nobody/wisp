"""core: print, str, type, len, range, int, float."""
import math
import sys

from wisp.stdlib.registry import builtin
from wisp.stdlib._check import want, want_num
from wisp.values import Panic, fmt, handle_deep, type_name


@builtin("print", None)
def print_(*args):
    sys.stdout.write(" ".join(fmt(a) for a in args) + "\n")
    for a in args:
        handle_deep(a)      # SPEC 7 item 4: a failure that reached the output has not vanished
    return None


@builtin("str", 1)
def str_(v):
    return fmt(v)


@builtin("type", 1)
def type_(v):
    return type_name(v)


@builtin("len", 1)
def len_(v):
    want("len", v, "str", "list", "map")
    return len(v)


@builtin("range", (1, 2))
def range_(a, b=None):
    want("range", a, "int")
    if b is None:
        return tuple(range(a))
    want("range", b, "int")
    return tuple(range(a, b))


@builtin("int", 1)
def int_(v):
    want_num("int", v)
    if isinstance(v, float):
        if math.isnan(v) or math.isinf(v):
            raise Panic("int: cannot convert " + fmt(v))
        return int(v)
    return v


@builtin("float", 1)
def float_(v):
    want_num("float", v)
    try:
        return float(v)
    except OverflowError:
        raise Panic("float: integer too large")
