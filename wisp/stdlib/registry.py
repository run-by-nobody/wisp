"""How the standard library plugs into the interpreter (see team/INTERFACE.md).

A library module does:

    from wisp.stdlib.registry import builtin
    from wisp.values import Ok, Err, Panic

    @builtin("parse_int", 1)
    def parse_int(text):
        ...

and is listed in MODULES in wisp/stdlib/__init__.py. The interpreter calls
wisp.stdlib.load() once and puts every entry of the returned dict in the
global scope. Arity is an int, a (min, max) pair, or None for "any number".
Builtin.__call__ checks the arity; the function checks types and raises Panic
on a wrong one.
"""

REGISTRY = {}

# The interpreter sets this to the list of command-line arguments after the file name.
PROGRAM_ARGS = []


class Builtin:
    __slots__ = ("name", "arity", "fn")

    def __init__(self, name, arity, fn):
        self.name = name
        self.arity = arity
        self.fn = fn

    def accepts(self, n):
        a = self.arity
        if a is None:
            return True
        if isinstance(a, int):
            return n == a
        return a[0] <= n <= a[1]

    def __call__(self, *args):
        if not self.accepts(len(args)):
            from wisp.values import Panic
            raise Panic("%s() takes %s argument(s), got %d" % (self.name, self.arity, len(args)))
        return self.fn(*args)


def builtin(name, arity=None):
    def deco(fn):
        if name in REGISTRY:
            raise RuntimeError("builtin defined twice: " + name)
        REGISTRY[name] = Builtin(name, arity, fn)
        return fn
    return deco
