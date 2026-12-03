"""results: is_ok, is_err, unwrap_or, map_ok, map_err, and_then."""
from wisp.stdlib.registry import builtin
from wisp.stdlib._check import want
from wisp.values import Ok, Err, Panic, type_name


@builtin("is_ok", 1)
def is_ok(r):
    want("is_ok", r, "result")
    return isinstance(r, Ok)


@builtin("is_err", 1)
def is_err(r):
    want("is_err", r, "result")
    return isinstance(r, Err)


@builtin("unwrap_or", 2)
def unwrap_or(r, default):
    want("unwrap_or", r, "result")
    return r.value if isinstance(r, Ok) else default


@builtin("map_ok", 2)
def map_ok(r, f):
    want("map_ok", r, "result")
    want("map_ok", f, "fn")
    # never give back r itself: r is handled now, the result we return is a new one that is not
    return Ok(f(r.value)) if isinstance(r, Ok) else Err(r.value)


@builtin("map_err", 2)
def map_err(r, f):
    want("map_err", r, "result")
    want("map_err", f, "fn")
    return Err(f(r.value)) if isinstance(r, Err) else Ok(r.value)


@builtin("and_then", 2)
def and_then(r, f):
    want("and_then", r, "result")
    want("and_then", f, "fn")
    if isinstance(r, Err):
        return Err(r.value)
    out = f(r.value)
    if not isinstance(out, (Ok, Err)):
        raise Panic("and_then: the function must return a result, got " + type_name(out))
    return out
