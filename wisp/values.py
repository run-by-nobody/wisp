"""Wisp runtime values: the contract between the interpreter and the standard library.

Wisp value      Python representation
int             int   (never bool)
float           float
bool            bool  (check bool BEFORE int: bool is a subclass of int in Python)
str             str
list            tuple (immutable)
map             dict  (insertion ordered; NEVER mutate one: copy, change the copy, return it)
                keys go through map_key() / key_value() so true and 1 stay different keys
nothing         None
result          Ok(value) / Err(value). Each one also carries the drop-rule state:
                .handled (False until `?`, `catch`, an ok()/err() pattern, `==`, `let _ =`,
                its text (fmt: print, str, interpolation) or a library function that
                looks inside has seen it), .origin (the
                place in the source where it was made, or None) and .by (the name of
                the function that first returned it). Library code never sets these:
                build results with Ok(v) / Err(v), and say you need a result with
                want(fname, v, "result"), which marks it handled.
fn              any Python callable taking Wisp values and returning a Wisp value;
                it has a .name attribute (None for a lambda). Builtins and
                user functions look the same to library code: just call them.

A bug in the Wisp program (wrong type, bad arity...) is raised as Panic(message).
"""


import gc as _gc

# The drop rule (SPEC 7) without keeping results alive. A result is not remembered
# anywhere by the runtime: when the last reference to one goes away while it is still
# unhandled, its __del__ puts it in LOST, and the interpreter panics when the statement
# that lost it ends (SPEC 7 allows that earlier panic for a result nothing can reach).
# Memory therefore holds only the results the program can still reach.
#
# Deaths during a cyclic garbage collection come at moments that depend on the
# collector, not on the program; those go to LATE and are reported only at the end of
# the program (point 3), so the output never depends on when the collector ran.
#
# Each result carries a serial number n: the oldest one is the one reported, and
# results of an earlier run in the same process (n < RUN[0]) never count.
LOST = []
LATE = []
RUN = [0]
_SERIAL = [0]
_COLLECTING = [False]


def _gc_phase(phase, info):
    _COLLECTING[0] = phase == "start"


_gc.callbacks.append(_gc_phase)


def serial():
    """The serial number the next result will get: results made from now on have n >= it."""
    return _SERIAL[0]


def _lost(r):
    if r.n >= RUN[0]:
        (LATE if _COLLECTING[0] else LOST).append(r)


def first_lost():
    """The oldest result lost (no longer reachable, unhandled) since the last call, or
    None. LOST is emptied: a loss is reported once."""
    if not LOST:
        return None
    r = min(LOST, key=_n)
    del LOST[:]
    return r


def _n(r):
    return r.n


def first_unhandled():
    """End of program (point 3): the oldest result of this run that nobody handled,
    reachable or not, or None. Reachable ones are found among the objects the garbage
    collector tracks (results are such objects); this runs once per program."""
    best = None
    for r in LOST:
        if not r.handled and (best is None or r.n < best.n):
            best = r
    for r in LATE:
        if not r.handled and (best is None or r.n < best.n):
            best = r
    lo = RUN[0]
    for r in _gc.get_objects():
        t = type(r)
        if (t is Ok or t is Err) and not r.handled and r.n >= lo and (best is None or r.n < best.n):
            best = r
    return best


def forget_results():
    """A new run starts: results of an earlier run in this process do not count."""
    del LOST[:]
    del LATE[:]
    RUN[0] = _SERIAL[0]


class Panic(Exception):
    """A bug in the running Wisp program. The interpreter prints 'panic: msg', exit code 2."""


class Ok:
    __slots__ = ("value", "handled", "origin", "by", "n")

    def __init__(self, value, origin=None):
        self.value = value
        self.handled = False
        self.origin = origin
        self.by = None
        self.n = _SERIAL[0]
        _SERIAL[0] += 1

    def __del__(self):
        if not self.handled:
            _lost(self)

    def __repr__(self):
        return fmt(self)


class Err:
    __slots__ = ("value", "handled", "origin", "by", "n")

    def __init__(self, value, origin=None):
        self.value = value
        self.handled = False
        self.origin = origin
        self.by = None
        self.n = _SERIAL[0]
        _SERIAL[0] += 1

    def __del__(self):
        if not self.handled:
            _lost(self)

    def __repr__(self):
        return fmt(self)


def is_result(v):
    return isinstance(v, (Ok, Err))


def handle(v):
    """Mark v as handled if it is a result (only v itself, not what it holds). Returns v."""
    t = type(v)
    if t is Ok or t is Err:
        v.handled = True
    return v


def place_new_results(v, since, pos):
    """SPEC 7, ruling of 25 Nov: a result made inside a library call (map(xs, parse_int))
    was made at that call. Give pos to every result made since serial() was `since`
    that has no place yet: those that v holds, and those the call already lost."""
    _place_deep(v, pos, since)
    for r in LOST:
        if r.origin is None and r.n >= since:
            r.origin = pos


def _place_deep(v, pos, since):
    t = type(v)
    if t is Ok or t is Err:
        if v.origin is None and v.n >= since:
            v.origin = pos
        _place_deep(v.value, pos, since)
    elif t is tuple:
        for x in v:
            _place_deep(x, pos, since)
    elif t is dict:
        for x in v.values():
            _place_deep(x, pos, since)


def handle_deep(v):
    """`let _ = e`, `==`: mark every result in v handled, also inside lists, maps and results."""
    t = type(v)
    if t is Ok or t is Err:
        v.handled = True
        handle_deep(v.value)
    elif t is tuple:
        for x in v:
            handle_deep(x)
    elif t is dict:
        for x in v.values():
            handle_deep(x)


def unhandled_in(v, keep=None):
    """The first unhandled result that v is or holds (inside lists, maps and results), or None.

    keep: a set of id()s of results that do not count (they leave the block as its value)."""
    t = type(v)
    if t is Ok or t is Err:
        if not (v.handled or (keep is not None and id(v) in keep)):
            return v
        x = v.value
        tx = type(x)
        if tx is Ok or tx is Err or tx is tuple or tx is dict:
            return unhandled_in(x, keep)
        return None
    if t is tuple:
        for x in v:
            tx = type(x)
            if tx is Ok or tx is Err or tx is tuple or tx is dict:
                r = unhandled_in(x, keep)
                if r is not None:
                    return r
    elif t is dict:
        for x in v.values():
            tx = type(x)
            if tx is Ok or tx is Err or tx is tuple or tx is dict:
                r = unhandled_in(x, keep)
                if r is not None:
                    return r
    return None


def unhandled_ids(v, into=None):
    """The set of id()s of every unhandled result that v is or holds."""
    if into is None:
        into = set()
    t = type(v)
    if t is Ok or t is Err:
        if not v.handled:
            into.add(id(v))
        unhandled_ids(v.value, into)
    elif t is tuple:
        for x in v:
            unhandled_ids(x, into)
    elif t is dict:
        for x in v.values():
            unhandled_ids(x, into)
    return into


def type_name(v):
    if v is None:
        return "nothing"
    if isinstance(v, bool):
        return "bool"
    if isinstance(v, int):
        return "int"
    if isinstance(v, float):
        return "float"
    if isinstance(v, str):
        return "str"
    if isinstance(v, tuple):
        return "list"
    if isinstance(v, dict):
        return "map"
    if isinstance(v, (Ok, Err)):
        return "result"
    if callable(v):
        return "fn"
    raise Panic("not a Wisp value: %r" % (v,))


class _BoolKey:
    """Keeps the bool keys true/false apart from the int keys 1/0 inside a dict."""
    __slots__ = ("b",)

    def __init__(self, b):
        self.b = b

    def __eq__(self, other):
        return isinstance(other, _BoolKey) and other.b == self.b

    def __hash__(self):
        return hash(("bool", self.b))


def map_key(k):
    """Turn a Wisp value into the Python key used inside a map dict. Panics on a bad key type."""
    if isinstance(k, bool):
        return _BoolKey(k)
    if isinstance(k, (int, str)):
        return k
    raise Panic("a map key must be str, int or bool, not " + type_name(k))


def key_value(k):
    """The Wisp value of a Python dict key (the reverse of map_key)."""
    return k.b if isinstance(k, _BoolKey) else k


def has_key(m, k):
    return map_key(k) in m


def wisp_eq(a, b):
    """Structural equality of SPEC section 6. 1 == 1.0, but true != 1."""
    ta, tb = type_name(a), type_name(b)
    if ta != tb:
        return ta in ("int", "float") and tb in ("int", "float") and a == b
    if ta == "list":
        return len(a) == len(b) and all(wisp_eq(x, y) for x, y in zip(a, b))
    if ta == "map":
        if len(a) != len(b):
            return False
        for k, v in a.items():
            if k not in b or not wisp_eq(v, b[k]):
                return False
        return True
    if ta == "result":
        return type(a) is type(b) and wisp_eq(a.value, b.value)
    if ta == "fn":
        return a is b
    return a == b


def _quote(s):
    out = ['"']
    for ch in s:
        if ch == "\\":
            out.append("\\\\")
        elif ch == '"':
            out.append('\\"')
        elif ch == "\n":
            out.append("\\n")
        elif ch == "\t":
            out.append("\\t")
        else:
            out.append(ch)
    out.append('"')
    return "".join(out)


def fmt(v, top=True):
    """The text of a value (SPEC section 3). Used by print, str and interpolation."""
    if v is None:
        return "nothing"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, int):
        return str(v)
    if isinstance(v, float):
        if v != v:
            return "nan"
        if v in (float("inf"), float("-inf")):
            return "inf" if v > 0 else "-inf"
        return repr(v)
    if isinstance(v, str):
        return v if top else _quote(v)
    if isinstance(v, tuple):
        return "[" + ", ".join(fmt(x, False) for x in v) + "]"
    if isinstance(v, dict):
        return "{" + ", ".join(fmt(key_value(k), False) + ": " + fmt(x, False) for k, x in v.items()) + "}"
    if isinstance(v, Ok):
        # fmt only makes text: str(r) and "{r}" do not handle r (SPEC 7 item 4, 25 Nov).
        # print, write and eprint handle what they wrote, by handle_deep after the write.
        return "ok(" + fmt(v.value, False) + ")"
    if isinstance(v, Err):
        return "err(" + fmt(v.value, False) + ")"
    if callable(v):
        name = getattr(v, "name", None)
        return "<fn %s>" % name if name else "<fn>"
    raise Panic("not a Wisp value: %r" % (v,))
