"""math: abs, min, max, floor, ceil, round, sqrt, pow."""
import math

from wisp.stdlib.registry import builtin
from wisp.stdlib._check import want_num
from wisp.values import Ok, Err, Panic, fmt


def _finite(fname, x):
    if isinstance(x, float) and (math.isnan(x) or math.isinf(x)):
        raise Panic("%s: cannot round %s" % (fname, fmt(x)))
    return x


@builtin("abs", 1)
def abs_(x):
    return abs(want_num("abs", x))


@builtin("min", 2)
def min_(a, b):
    want_num("min", a)
    want_num("min", b)
    return b if b < a else a


@builtin("max", 2)
def max_(a, b):
    want_num("max", a)
    want_num("max", b)
    return b if b > a else a


@builtin("floor", 1)
def floor(x):
    return math.floor(_finite("floor", want_num("floor", x)))


@builtin("ceil", 1)
def ceil(x):
    return math.ceil(_finite("ceil", want_num("ceil", x)))


@builtin("round", 1)
def round_(x):
    _finite("round", want_num("round", x))
    if isinstance(x, int):
        return x
    # Compare the fraction exactly: floor(x + 0.5) rounds 0.49999999999999994 up to 1.
    mag = abs(x)
    whole = math.floor(mag)
    nearest = whole + 1 if mag - whole >= 0.5 else whole
    return nearest if x >= 0 else -nearest


@builtin("sqrt", 1)
def sqrt(x):
    want_num("sqrt", x)
    if x < 0:
        return Err("sqrt of a negative number: " + fmt(x))
    return Ok(math.sqrt(x))


@builtin("pow", 2)
def pow_(a, b):
    want_num("pow", a)
    want_num("pow", b)
    if isinstance(a, int) and isinstance(b, int) and b >= 0:
        return a ** b
    if a == 0 and b < 0:
        raise Panic("pow: zero to a negative power")
    try:
        r = float(a) ** float(b)
    except OverflowError:
        raise Panic("pow: result too large for a float")
    if isinstance(r, complex):
        raise Panic("pow: negative base with a fractional exponent")
    return r
