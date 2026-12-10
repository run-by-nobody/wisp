"""Syntax tree of Wisp. Every node has .line (1-based) and the fields listed in FIELDS.

.line is a wisp.lexer.Pos: an int (the line) that also carries .col and .file.

Statements:  Let Var Assign FnDecl While For Return Break Continue Import ExprStmt
Expressions: Lit Str Name ListLit MapLit Lambda If Match Catch Binary Logic Not Neg
             Call Index Field Try MkOk MkErr Paren
Patterns:    PWild PBind PLit POk PErr PList
"""


class Node:
    __slots__ = ("line",)
    FIELDS = ()

    def __init__(self, line, *args):
        self.line = line
        if len(args) != len(self.FIELDS):
            raise TypeError("%s takes %d fields" % (type(self).__name__, len(self.FIELDS)))
        for name, value in zip(self.FIELDS, args):
            setattr(self, name, value)

    def dump(self):
        """A compact nested-list form, used by the parser tests: ["Binary", "+", [...], [...]]."""
        return [type(self).__name__] + [_dump(getattr(self, f)) for f in self.FIELDS]

    def __repr__(self):
        return repr(self.dump())


def _dump(v):
    if isinstance(v, Node):
        return v.dump()
    if isinstance(v, (list, tuple)):
        return [_dump(x) for x in v]
    return v


def _node(name, fields):
    fields = tuple(fields.split())
    return type(name, (Node,), {"__slots__": fields, "FIELDS": fields})


# statements
Let = _node("Let", "name value")            # name is None for `let _ = e`
Var = _node("Var", "name value")
Assign = _node("Assign", "name value")
FnDecl = _node("FnDecl", "name params body")  # params: list of names (None for `_`); body: list of statements
While = _node("While", "cond body")
For = _node("For", "first second iterable body")  # second is False when there is one name; a name is None for `_`
Return = _node("Return", "value")           # value may be None
Break = _node("Break", "")
Continue = _node("Continue", "")
Import = _node("Import", "path name file")       # file: the source file that holds the statement (None: standard input)
ExprStmt = _node("ExprStmt", "expr")

# expressions
Lit = _node("Lit", "value")                 # int, float, bool or None (nothing)
Str = _node("Str", "parts")                 # list of str or expression nodes


class Name(Node):
    """A name being read. hops, epoch and prelude belong to the evaluator (wisp/interp.py,
    e_name): how many scopes up the name was found the last time, when that was noted,
    and the value itself when it was found in the prelude (a library function)."""
    __slots__ = ("name", "hops", "epoch", "prelude")
    FIELDS = ("name",)

    def __init__(self, line, name):
        self.line = line
        self.name = name
        self.hops = -1
        self.epoch = 0
        self.prelude = None


ListLit = _node("ListLit", "items")
MapLit = _node("MapLit", "entries")         # list of (key expression, value expression)
Lambda = _node("Lambda", "params body")
If = _node("If", "cond then otherwise")     # then: statements; otherwise: statements, an If node, or None
Match = _node("Match", "subject arms")      # arms: list of (pattern, body, is_block)
Catch = _node("Catch", "expr name body")
Binary = _node("Binary", "op left right")   # + - * / % == != < <= > >=
Logic = _node("Logic", "op left right")     # and / or
Not = _node("Not", "operand")
Neg = _node("Neg", "operand")
Call = _node("Call", "callee args")
Index = _node("Index", "target index")
Field = _node("Field", "target name")
Try = _node("Try", "expr")                  # e?
MkOk = _node("MkOk", "expr")
MkErr = _node("MkErr", "expr")
Paren = _node("Paren", "expr")              # kept so that `x |> (f(a))` is not read as f(x, a)

# patterns
PWild = _node("PWild", "")
PBind = _node("PBind", "name")
PLit = _node("PLit", "value")
POk = _node("POk", "inner")
PErr = _node("PErr", "inner")
PList = _node("PList", "items rest")        # rest: False (exact length), None (`.._`) or a name
