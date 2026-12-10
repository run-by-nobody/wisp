"""Wisp evaluator: walks the syntax tree (SPEC sections 5 to 7).

Values are the plain Python objects of wisp/values.py. A user function is a
Function object: a Python callable with a .name, so library code calls it like
any builtin. A Panic raised anywhere gets the position of the innermost expression
being evaluated (attribute .line, a lexer.Pos: line, .col, .file) unless it already has one.

The drop rule (SPEC section 7) is checked at three fixed points: an expression
statement (exec_block), the end of a block for its let/var names (end_block; not
the top level of a program or of a module), the end of the program (run_tree:
any result made during the run and still unhandled, see values.first_unhandled).
Between them, the earlier panic SPEC 7 allows: a result freed while unhandled
(values.LOST, filled by Ok/Err.__del__) is reported when the statement that lost
it ends. That moment comes from Python's reference counting, which is exact and
repeatable; frees by the cyclic collector are kept for the end (values.LATE).

Reading a name (e_name) does not walk the scopes every time. Scope is lexical, so
a name read at one place is found the same number of scopes up each time that place
runs: the Name node keeps that number once the place has run twice, and the next
reads go straight there. A name found in the prelude (len, push, print...) keeps the
function itself: the prelude never changes. One thing can make the number wrong: a let, var, import
or pattern that declares, later, the same name in a scope nearer than the one that
was found. Scope.declare sees that and moves EPOCH on, which makes every kept
number be looked up again.
"""
import os

from wisp import tree as T
from wisp.lexer import WispSyntaxError
from wisp.parser import parse
from wisp.values import Ok, Err, Panic, fmt, map_key, key_value, type_name, wisp_eq
from wisp.values import handle_deep, unhandled_in, unhandled_ids, first_unhandled, forget_results
from wisp.values import LOST, first_lost, serial, place_new_results


class ReturnSignal(Exception):
    def __init__(self, value):
        self.value = value


class BreakSignal(Exception):
    pass


class ContinueSignal(Exception):
    pass


class PropagateSignal(Exception):
    """`?` met an err: carries the Err up to the enclosing function (or the top level)."""
    def __init__(self, err):
        self.err = err


class ModuleFailed(Panic):
    """A panic that happened while an imported file was running; the message already says where."""
    def __init__(self, message, file):
        Panic.__init__(self, message)
        self.file = file


LOADING = object()
MISSING = object()
EPOCH = [0]             # moved on when a declaration may hide a name already found further out
OUTER = set()           # the names that some place found in an enclosing scope (hops > 0)


class Scope:
    __slots__ = ("vars", "mutable", "parent", "watch", "opened")

    def __init__(self, parent=None):
        self.vars = {}
        self.mutable = None     # set of the names declared with var, created on demand
        self.parent = parent
        self.watch = None       # let/var names that were given a result, a list or a map (drop rule)
        self.opened = False     # a scope was opened under this one (a block, a call of a closure)
        if parent is not None:
            parent.opened = True

    def watch_name(self, name):
        if self.watch is None:
            self.watch = [name]
        elif name not in self.watch:
            self.watch.append(name)

    def declare(self, name, value, mutable=False):
        if name in self.vars:
            raise Panic("%s is already declared in this scope" % name)
        self.vars[name] = value
        if self.opened and name in OUTER:
            # this name was found further out by some place, and code has run under this
            # scope: that place may be here, so its number may now be one scope too far.
            # (Nothing opened under this scope yet: no place below it has run, none to fix.)
            EPOCH[0] += 1
        if mutable:
            if self.mutable is None:
                self.mutable = set()
            self.mutable.add(name)

    def lookup(self, name):
        s = self
        while s is not None:
            if name in s.vars:
                return s.vars[name]
            s = s.parent
        raise Panic("unknown name: " + name)

    def assign(self, name, value):
        s = self
        while s is not None:
            if name in s.vars:
                if s.mutable is None or name not in s.mutable:
                    raise Panic("cannot assign to %s: it was not declared with var" % name)
                s.vars[name] = value
                t = type(value)
                if t is Ok or t is Err or t is tuple or t is dict:
                    s.watch_name(name)
                return
            s = s.parent
        raise Panic("cannot assign to unknown name: " + name)


class TopScope(Scope):
    """The top level of a program or of a module: its names are not checked when it
    ends (a module's names leave with it; a program's are checked at its end, point 3)."""
    __slots__ = ()

    def watch_name(self, name):
        pass


class Function:
    """A Wisp function value (declaration or lambda) with the scope it closes over."""
    __slots__ = ("name", "params", "body", "scope", "interp")

    def __init__(self, name, params, body, scope, interp):
        self.name = name
        self.params = params
        self.body = body
        self.scope = scope
        self.interp = interp

    def __call__(self, *args):
        params = self.params
        if len(args) != len(params):
            raise Panic("%s takes %d argument(s), got %d" % (
                (self.name + "()") if self.name else "this function", len(params), len(args)))
        scope = Scope(self.scope)
        for name, value in zip(params, args):
            if name is not None:
                scope.vars[name] = value
        try:
            return self.interp.exec_block(self.body, scope, True)
        except ReturnSignal as r:
            return r.value
        except PropagateSignal as p:
            # `?` handled p.err; what the function returns is a new, unhandled err made at the same place
            return Err(p.err.value, p.err.origin)

    def __repr__(self):
        return fmt(self)


def _is_num(v):
    t = type(v)
    return t is int or t is float


class Interpreter:
    def __init__(self, builtins=None):
        """builtins: {name: callable}. Default: the standard library (wisp.stdlib.load())."""
        if builtins is None:
            from wisp import stdlib
            builtins = stdlib.load()
        self.globals = Scope()
        self.globals.vars.update(builtins)
        self.modules = {}       # resolved path -> the module's map, or LOADING while it runs
        self.table = {
            T.Lit: self.e_lit, T.Str: self.e_str, T.Name: self.e_name, T.ListLit: self.e_list,
            T.MapLit: self.e_map, T.Lambda: self.e_lambda, T.If: self.e_if, T.Match: self.e_match,
            T.Catch: self.e_catch, T.Binary: self.e_binary, T.Logic: self.e_logic, T.Not: self.e_not,
            T.Neg: self.e_neg, T.Call: self.e_call, T.Index: self.e_index, T.Field: self.e_field,
            T.Try: self.e_try, T.MkOk: self.e_ok, T.MkErr: self.e_err, T.Paren: self.e_paren,
        }
        self.stmt_table = {
            T.Let: self.s_let, T.Var: self.s_var, T.Assign: self.s_assign, T.FnDecl: self.s_nop,
            T.While: self.s_while, T.For: self.s_for, T.Return: self.s_return,
            T.Break: self.s_break, T.Continue: self.s_continue, T.Import: self.s_import,
        }

    # ---- entry points

    def run(self, source, filename=None):
        """Parse and run a program. Raises WispSyntaxError, Panic or PropagateSignal (top-level `?`)."""
        self.run_tree(parse(source, filename))

    def run_tree(self, stmts):
        forget_results()
        try:
            self.exec_block(stmts, TopScope(self.globals), False)
        except RecursionError:
            raise Panic("stack overflow: the recursion is too deep")
        r = first_unhandled()
        if r is not None:
            # drop rule, point 3: the program would end normally with a result nobody handled
            raise self.lost(r, ": the program ended and nobody had handled it", None, True)

    # ---- statements

    def exec_block(self, stmts, scope, want_value):
        """Run statements in `scope` (already created by the caller).

        want_value: the block's value is used, so a result in the last expression
        statement is fine. Every other expression statement obeys the drop rule.
        """
        for s in stmts:
            if type(s) is T.FnDecl:
                try:
                    scope.declare(s.name, Function(s.name, s.params, s.body, scope, self))
                except Panic as p:
                    p.line = s.line
                    raise
        last = len(stmts) - 1
        table = self.stmt_table
        value = None
        try:
            for i, s in enumerate(stmts):
                if type(s) is T.ExprStmt:
                    v = self.eval(s.expr, scope)
                    if i == last and want_value:
                        value = v
                        break
                    t = type(v)
                    if t is Ok or t is Err or t is tuple or t is dict:
                        r = unhandled_in(v)
                        if r is not None:
                            how = "" if r is v else ": it is inside a %s that nobody uses" % type_name(v)
                            raise self.lost(r, how, s.line, r is not v)
                else:
                    try:
                        table[type(s)](s, scope)
                    except Panic as p:
                        if getattr(p, "line", None) is None:
                            p.line = s.line
                        raise
                if LOST:
                    # an unhandled result that nothing can reach any more: report it now,
                    # when the statement that lost it ends (SPEC 7, earlier panic)
                    raise self.lost(first_lost(), ": nothing can reach it any more", s.line, True)
        except Panic:
            raise
        except ReturnSignal as r:
            if scope.watch is not None:
                self.end_block(scope, r.value)
            raise
        except (BreakSignal, ContinueSignal, PropagateSignal):
            if scope.watch is not None:
                self.end_block(scope, None)
            raise
        if scope.watch is not None:
            self.end_block(scope, value)
        return value

    def end_block(self, scope, leaving):
        """Drop rule, point 2: a let/var name of this block that still holds an unhandled
        result (directly or inside a list or map) is a panic, unless that result leaves
        the block as its value (`leaving`). Only the names in scope.watch can hold one."""
        keep = None
        vars = scope.vars
        for name in scope.watch:
            v = vars[name]
            t = type(v)
            if t is Ok or t is Err or t is tuple or t is dict:
                r = unhandled_in(v)
                if r is None:
                    continue
                if keep is None:
                    keep = unhandled_ids(leaving)
                if keep:
                    r = unhandled_in(v, keep)
                    if r is None:
                        continue
                raise self.lost(r, ": %s still holds it at the end of its block" % name, None, True)

    def lost(self, r, how, pos, at_origin):
        """The panic of the drop rule for result r. It points at the place where r was
        made when at_origin is true and that place is known, otherwise at pos."""
        p = Panic("unhandled result" + how)
        p.result = r
        if at_origin and r.origin is not None:
            p.line = r.origin
        elif pos is not None:
            p.line = pos
        return p

    def s_nop(self, s, scope):
        pass

    def s_let(self, s, scope):
        v = self.eval(s.value, scope)
        if s.name is not None:
            scope.declare(s.name, v)
            t = type(v)
            if t is Ok or t is Err or t is tuple or t is dict:
                scope.watch_name(s.name)
        else:
            handle_deep(v)      # `let _ = e` is the one way to throw a result away

    def s_var(self, s, scope):
        v = self.eval(s.value, scope)
        scope.declare(s.name, v, True)
        t = type(v)
        if t is Ok or t is Err or t is tuple or t is dict:
            scope.watch_name(s.name)

    def s_assign(self, s, scope):
        # assigning over a var that holds an unhandled result is NOT checked (ruled out: it
        # would cost a walk of the old value at every assignment)
        scope.assign(s.name, self.eval(s.value, scope))

    def s_return(self, s, scope):
        raise ReturnSignal(None if s.value is None else self.eval(s.value, scope))

    def s_break(self, s, scope):
        raise BreakSignal()

    def s_continue(self, s, scope):
        raise ContinueSignal()

    def s_import(self, s, scope):
        scope.declare(s.name, self.load_module(s.path, s.file))

    def load_module(self, path, importer):
        """SPEC section 9: run path.wisp once, give the map of its top-level let and fn names."""
        base = os.path.dirname(os.path.abspath(importer)) if importer else os.getcwd()
        full = os.path.realpath(os.path.join(base, *path.split("/")) + ".wisp")
        # SPEC 7: an imported file is named by the path the importer resolved, written
        # relative to the directory of the main file's name, never by a path of the machine.
        # importer is already such a name, so the module's name is built from it.
        shown = os.path.normpath(os.path.join(os.path.dirname(importer) if importer else "",
                                              *path.split("/")) + ".wisp").replace(os.sep, "/")
        if full in self.modules:
            module = self.modules[full]
            if module is LOADING:
                raise Panic("import cycle: %s is still being imported" % path)
            return module
        try:
            with open(full, "r", encoding="utf-8-sig") as f:
                source = f.read()
        except (OSError, UnicodeDecodeError):
            hint = ""
            if path.endswith(".wisp"):
                hint = " (write import \"%s\": .wisp is added for you)" % path[:-5]
            raise Panic("cannot import %s: no readable file %s%s" % (path, shown, hint))
        try:
            stmts = parse(source, shown)
        except WispSyntaxError as e:
            raise Panic("cannot import %s: syntax error: %s" % (path, e))
        self.modules[full] = LOADING
        top = TopScope(self.globals)
        try:
            self.exec_block(stmts, top, False)
        except PropagateSignal as p:
            raise ModuleFailed("module %s stopped on an unhandled err: %s" % (path, fmt(p.err.value)), full)
        except ModuleFailed:
            raise
        except Panic as p:
            failed = ModuleFailed("in module %s: %s" % (path, p), full)
            line = getattr(p, "line", None)
            if line is not None:
                failed.line = line      # the place inside the module, with its file name
            failed.result = getattr(p, "result", None)
            raise failed
        finally:
            del self.modules[full]
        hidden = top.mutable or ()
        module = {name: value for name, value in top.vars.items()
                  if not name.startswith("_") and name not in hidden}
        self.modules[full] = module
        return module

    def s_while(self, s, scope):
        while True:
            c = self.eval(s.cond, scope)
            if c is not True and c is not False:
                raise Panic("while needs a bool, got " + type_name(c))
            if not c:
                return
            try:
                self.exec_block(s.body, Scope(scope), False)
            except BreakSignal:
                return
            except ContinueSignal:
                pass

    def s_for(self, s, scope):
        it = self.eval(s.iterable, scope)
        two = s.second is not False
        if type(it) is tuple or type(it) is str:
            pairs = enumerate(it) if two else ((None, x) for x in it)
        elif type(it) is dict:
            if two:
                pairs = [(key_value(k), v) for k, v in it.items()]
            else:
                pairs = [(None, key_value(k)) for k in it]
        else:
            raise Panic("for needs a list, a str or a map, got " + type_name(it))
        first, second, body = s.first, s.second, s.body
        for a, b in pairs:
            inner = Scope(scope)
            if two:
                if first is not None:
                    inner.vars[first] = a
                if second is not None:
                    if second == first:
                        raise Panic("%s is already declared in this scope" % second)
                    inner.vars[second] = b
            elif first is not None:
                inner.vars[first] = b
            try:
                self.exec_block(body, inner, False)
            except BreakSignal:
                return
            except ContinueSignal:
                pass

    # ---- expressions

    def eval(self, node, scope):
        try:
            return self.table[type(node)](node, scope)
        except Panic as p:
            if getattr(p, "line", None) is None:
                p.line = node.line
            raise

    def e_lit(self, n, scope):
        return n.value

    def e_paren(self, n, scope):
        return self.eval(n.expr, scope)

    def e_str(self, n, scope):
        parts = n.parts
        if len(parts) == 1 and type(parts[0]) is str:
            return parts[0]
        return "".join([p if type(p) is str else fmt(self.eval(p, scope)) for p in parts])

    def e_name(self, n, scope):
        hops = n.hops
        if hops >= 0 and n.epoch == EPOCH[0]:
            v = n.prelude
            if v is not None:
                return v
            s = scope
            while hops:
                s = s.parent
                hops -= 1
            v = s.vars.get(n.name, MISSING)
            if v is not MISSING:
                return v
        name = n.name
        s = scope
        hops = 0
        while s is not None:
            if name in s.vars:
                if n.hops == -1:
                    n.hops = -2         # first time here: most places of a program run once
                else:
                    n.hops = hops
                    n.epoch = EPOCH[0]
                    n.prelude = s.vars[name] if s.parent is None else None
                    if hops:
                        OUTER.add(name)
                return s.vars[name]
            s = s.parent
            hops += 1
        raise Panic("unknown name: " + name)

    def e_list(self, n, scope):
        return tuple([self.eval(x, scope) for x in n.items])

    def e_map(self, n, scope):
        d = {}
        for k, v in n.entries:
            kv = self.eval(k, scope)
            key = map_key(kv)
            if key in d:
                raise Panic("key %s is written twice in a map literal" % fmt(kv, False))
            d[key] = self.eval(v, scope)
        return d

    def e_lambda(self, n, scope):
        return Function(None, n.params, n.body, scope, self)

    def e_if(self, n, scope):
        c = self.eval(n.cond, scope)
        if c is True:
            return self.exec_block(n.then, Scope(scope), True)
        if c is not False:
            raise Panic("if needs a bool, got " + type_name(c))
        other = n.otherwise
        if other is None:
            return None
        if type(other) is T.If:
            return self.eval(other, scope)
        return self.exec_block(other, Scope(scope), True)

    def e_match(self, n, scope):
        v = self.eval(n.subject, scope)
        for pattern, body, is_block in n.arms:
            inner = Scope(scope)
            if self.match(pattern, v, inner):
                if is_block:
                    return self.exec_block(body, inner, True)
                return self.eval(body, inner)
        raise Panic("no match arm for " + fmt(v, False))

    def match(self, p, v, scope):
        t = type(p)
        if t is T.PWild:
            return True
        if t is T.PBind:
            scope.declare(p.name, v)
            return True
        if t is T.PLit:
            return wisp_eq(p.value, v)
        if t is T.POk:
            if type(v) is Ok:
                v.handled = True
                return self.match(p.inner, v.value, scope)
            if type(v) is Err:
                v.handled = True    # an ok()/err() pattern looked at it: that is handling
            return False
        if t is T.PErr:
            if type(v) is Err:
                v.handled = True
                return self.match(p.inner, v.value, scope)
            if type(v) is Ok:
                v.handled = True
            return False
        if t is T.PList:
            if type(v) is not tuple:
                return False
            k = len(p.items)
            if p.rest is False:
                if len(v) != k:
                    return False
            elif len(v) < k:
                return False
            for sub, x in zip(p.items, v):
                if not self.match(sub, x, scope):
                    return False
            if p.rest:
                scope.declare(p.rest, v[k:])
            return True
        raise Panic("unknown pattern")

    def e_catch(self, n, scope):
        v = self.eval(n.expr, scope)
        if type(v) is Ok:
            v.handled = True
            return v.value
        if type(v) is Err:
            v.handled = True
            inner = Scope(scope)
            if n.name is not None:
                inner.vars[n.name] = v.value
            return self.exec_block(n.body, inner, True)
        raise Panic("catch needs a result, got " + type_name(v))

    def e_try(self, n, scope):
        v = self.eval(n.expr, scope)
        if type(v) is Ok:
            v.handled = True
            return v.value
        if type(v) is Err:
            v.handled = True
            raise PropagateSignal(v)
        raise Panic("? needs a result, got " + type_name(v))

    def e_ok(self, n, scope):
        return Ok(self.eval(n.expr, scope), n.line)

    def e_err(self, n, scope):
        return Err(self.eval(n.expr, scope), n.line)

    def e_logic(self, n, scope):
        left = self.eval(n.left, scope)
        if left is not True and left is not False:
            raise Panic("%s needs a bool on the left, got %s" % (n.op, type_name(left)))
        if n.op == "and":
            if not left:
                return False
        elif left:
            return True
        right = self.eval(n.right, scope)
        if right is not True and right is not False:
            raise Panic("%s needs a bool on the right, got %s" % (n.op, type_name(right)))
        return right

    def e_not(self, n, scope):
        v = self.eval(n.operand, scope)
        if v is True:
            return False
        if v is False:
            return True
        raise Panic("not needs a bool, got " + type_name(v))

    def e_neg(self, n, scope):
        v = self.eval(n.operand, scope)
        if not _is_num(v):
            raise Panic("unary - needs a number, got " + type_name(v))
        return -v

    def e_call(self, n, scope):
        f = self.eval(n.callee, scope)
        args = [self.eval(a, scope) for a in n.args]
        if not callable(f):
            raise Panic("cannot call a value of type " + type_name(f))
        library = type(f) is not Function
        if library:
            since = serial()
        try:
            v = f(*args)
        except Panic as p:
            if getattr(p, "line", None) is None:
                p.line = n.line
            raise
        if library and serial() > since:
            place_new_results(v, since, n.line)
        t = type(v)
        if (t is Ok or t is Err) and v.by is None:
            # remember who returned it first, and where, for the message of the drop rule
            v.by = getattr(f, "name", None) or ""
            if v.origin is None:
                v.origin = n.line
        return v

    def e_index(self, n, scope):
        target = self.eval(n.target, scope)
        i = self.eval(n.index, scope)
        t = type(target)
        if t is tuple or t is str:
            if type(i) is not int:
                raise Panic("a %s index must be an int, got %s" % (type_name(target), type_name(i)))
            if i < 0 or i >= len(target):
                raise Panic("index %d out of range (length %d)" % (i, len(target)))
            return target[i]
        if t is dict:
            key = map_key(i)
            if key not in target:
                raise Panic("no key %s in map" % fmt(i, False))
            return target[key]
        raise Panic("cannot index a value of type " + type_name(target))

    def e_field(self, n, scope):
        target = self.eval(n.target, scope)
        if type(target) is not dict:
            raise Panic("cannot read field .%s of a value of type %s" % (n.name, type_name(target)))
        if n.name not in target:
            raise Panic('no key "%s" in map' % n.name)
        return target[n.name]

    def e_binary(self, n, scope):
        a = self.eval(n.left, scope)
        b = self.eval(n.right, scope)
        op = n.op
        ta, tb = type(a), type(b)
        if op == "==" or op == "!=":
            # comparing tells ok from err: it handles every result inside both operands
            if ta is Ok or ta is Err or ta is tuple or ta is dict:
                handle_deep(a)
            if tb is Ok or tb is Err or tb is tuple or tb is dict:
                handle_deep(b)
            return wisp_eq(a, b) if op == "==" else not wisp_eq(a, b)
        nums = (ta is int or ta is float) and (tb is int or tb is float)
        try:
            if op == "+":
                if nums or (ta is tb and (ta is str or ta is tuple)):
                    return a + b
            elif op == "-":
                if nums:
                    return a - b
            elif op == "*":
                if nums:
                    return a * b
            elif op == "/":
                if nums:
                    if b == 0:
                        raise Panic("division by zero")
                    if ta is int and tb is int:
                        return a // b
                    return a / b
            elif op == "%":
                if nums:
                    if b == 0:
                        raise Panic("division by zero")
                    return a % b
            elif nums or (ta is str and tb is str):
                if op == "<":
                    return a < b
                if op == "<=":
                    return a <= b
                if op == ">":
                    return a > b
                return a >= b
        except OverflowError:
            raise Panic("number too large for a float")
        raise Panic("cannot use %s on %s and %s" % (op, type_name(a), type_name(b)))
