"""maps: read and rebuild immutable, insertion-ordered maps. (get and put work on lists too and live in lists.py.)"""
from wisp.stdlib.registry import builtin
from wisp.stdlib._check import want
from wisp.values import map_key, key_value


@builtin("keys", 1)
def keys(m):
    want("keys", m, "map")
    return tuple(key_value(k) for k in m)


@builtin("values", 1)
def values(m):
    want("values", m, "map")
    return tuple(m.values())


@builtin("entries", 1)
def entries(m):
    want("entries", m, "map")
    return tuple((key_value(k), v) for k, v in m.items())


@builtin("has", 2)
def has(m, k):
    want("has", m, "map")
    return map_key(k) in m


@builtin("update", 4)
def update(m, k, default, f):
    want("update", m, "map")
    want("update", f, "fn")
    pk = map_key(k)
    out = dict(m)
    out[pk] = f(m[pk] if pk in m else default)
    return out


@builtin("remove", 2)
def remove(m, k):
    want("remove", m, "map")
    pk = map_key(k)
    out = dict(m)
    out.pop(pk, None)
    return out


@builtin("merge", 2)
def merge(a, b):
    want("merge", a, "map")
    want("merge", b, "map")
    out = dict(a)
    out.update(b)
    return out
