"""lists: build, read, search and transform immutable lists.

get also accepts a map; contains, slice and reverse also accept a str.
"""
import functools

from wisp.stdlib.registry import builtin
from wisp.stdlib._check import want, want_num, want_bool
from wisp.values import Ok, Err, Panic, fmt, type_name, wisp_eq, map_key


@builtin("push", 2)
def push(xs, v):
    want("push", xs, "list")
    return xs + (v,)


@builtin("put", 3)
def put(c, k, v):
    want("put", c, "list", "map")
    if isinstance(c, tuple):
        want("put", k, "int")
        if k < 0 or k >= len(c):
            raise Panic("put: index %d out of range for length %d" % (k, len(c)))
        return c[:k] + (v,) + c[k + 1:]
    out = dict(c)
    out[map_key(k)] = v
    return out


@builtin("get", 2)
def get(c, k):
    want("get", c, "list", "map")
    if isinstance(c, tuple):
        want("get", k, "int")
        if 0 <= k < len(c):
            return Ok(c[k])
        return Err("index out of range: %d" % k)
    pk = map_key(k)
    if pk in c:
        return Ok(c[pk])
    return Err("no key: " + fmt(k, False))


@builtin("first", 1)
def first(xs):
    want("first", xs, "list")
    return Ok(xs[0]) if xs else Err("empty list")


@builtin("last", 1)
def last(xs):
    want("last", xs, "list")
    return Ok(xs[-1]) if xs else Err("empty list")


@builtin("slice", (2, 3))
def slice_(xs, a, b=None):
    want("slice", xs, "list", "str")
    want("slice", a, "int")
    if b is None:
        b = max(a, len(xs))
    want("slice", b, "int")
    if a < 0 or b < 0:
        raise Panic("slice: negative index")
    if a > b:
        raise Panic("slice: start %d is after end %d" % (a, b))
    return xs[a:b]


@builtin("concat", None)
def concat(*lists):
    out = ()
    for xs in lists:
        out += want("concat", xs, "list")
    return out


@builtin("flatten", 1)
def flatten(xss):
    want("flatten", xss, "list")
    out = ()
    for xs in xss:
        out += want("flatten", xs, "list")
    return out


@builtin("reverse", 1)
def reverse(xs):
    want("reverse", xs, "list", "str")
    return xs[::-1]


def _cmp(fname):
    def cmp(a, b):
        ta, tb = type_name(a), type_name(b)
        nums = ("int", "float")
        if not ((ta in nums and tb in nums) or (ta == "str" and tb == "str")):
            raise Panic("%s: cannot order %s and %s" % (fname, ta, tb))
        return -1 if a < b else (1 if a > b else 0)
    return cmp


def _sorted(fname, xs):
    if len(xs) == 1:
        want(fname, xs[0], "int", "float", "str")
    return tuple(sorted(xs, key=functools.cmp_to_key(_cmp(fname))))


@builtin("sort", 1)
def sort(xs):
    want("sort", xs, "list")
    return _sorted("sort", xs)


@builtin("sort_by", 2)
def sort_by(xs, f):
    want("sort_by", xs, "list")
    want("sort_by", f, "fn")
    cmp = _cmp("sort_by")
    keyed = [(f(x), x) for x in xs]
    keyed.sort(key=functools.cmp_to_key(lambda p, q: cmp(p[0], q[0])))
    return tuple(x for _, x in keyed)


@builtin("contains", 2)
def contains(c, v):
    want("contains", c, "list", "str")
    if isinstance(c, str):
        want("contains", v, "str")
        return v in c
    return any(wisp_eq(x, v) for x in c)


@builtin("index_of", 2)
def index_of(xs, v):
    want("index_of", xs, "list")
    for i, x in enumerate(xs):
        if wisp_eq(x, v):
            return Ok(i)
    return Err("not found")


@builtin("map", 2)
def map_(xs, f):
    want("map", xs, "list")
    want("map", f, "fn")
    return tuple(f(x) for x in xs)


@builtin("filter", 2)
def filter_(xs, f):
    want("filter", xs, "list")
    want("filter", f, "fn")
    return tuple(x for x in xs if want_bool("filter", f(x)))


@builtin("fold", 3)
def fold(xs, start, f):
    want("fold", xs, "list")
    want("fold", f, "fn")
    acc = start
    for x in xs:
        acc = f(acc, x)
    return acc


@builtin("find", 2)
def find(xs, f):
    want("find", xs, "list")
    want("find", f, "fn")
    for x in xs:
        if want_bool("find", f(x)):
            return Ok(x)
    return Err("not found")


@builtin("any", 2)
def any_(xs, f):
    want("any", xs, "list")
    want("any", f, "fn")
    for x in xs:
        if want_bool("any", f(x)):
            return True
    return False


@builtin("all", 2)
def all_(xs, f):
    want("all", xs, "list")
    want("all", f, "fn")
    for x in xs:
        if not want_bool("all", f(x)):
            return False
    return True


@builtin("sum", 1)
def sum_(xs):
    want("sum", xs, "list")
    total = 0
    for x in xs:
        total += want_num("sum", x)
    return total


@builtin("min_of", 1)
def min_of(xs):
    want("min_of", xs, "list")
    if not xs:
        return Err("empty list")
    return Ok(_sorted("min_of", xs)[0])


@builtin("max_of", 1)
def max_of(xs):
    want("max_of", xs, "list")
    if not xs:
        return Err("empty list")
    return Ok(_sorted("max_of", xs)[-1])


@builtin("zip", 2)
def zip_(xs, ys):
    want("zip", xs, "list")
    want("zip", ys, "list")
    return tuple((x, y) for x, y in zip(xs, ys))


@builtin("join", 2)
def join(xs, sep):
    want("join", xs, "list")
    want("join", sep, "str")
    for x in xs:
        if not isinstance(x, str):
            raise Panic("join: every element must be a str, got %s (use map(str) first)" % type_name(x))
    return sep.join(xs)
