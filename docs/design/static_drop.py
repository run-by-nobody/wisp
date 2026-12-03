"""Prototype: find certain drops of a result before the program runs (no type system).

Usage, from the project root: PYTHONPATH=. python docs/design/static_drop.py file.wisp ...
Prints one line per finding: file:line:col: dropped result: <why>
"""
import os
import re
import sys

from wisp import tree as T
from wisp.parser import parse

HERE = os.path.dirname(os.path.abspath(__file__))


def prelude_result_names(stdlib_md):
    names = set()
    with open(stdlib_md, encoding="utf-8") as f:
        for line in f:
            m = re.match(r"^### `(\w+)\(.*\)` → result", line)
            if m:
                names.add(m.group(1))
    return names


R = "R"  # a callable that returns a result on every path


class Scope:
    def __init__(self, parent=None):
        self.parent = parent
        self.names = {}

    def kind(self, name):
        s = self
        while s is not None:
            if name in s.names:
                return s.names[name]
            s = s.parent
        return None


def returns_in(stmts):
    """Return statements of these statements, not entering nested functions."""
    out = []

    def walk(n):
        if isinstance(n, (T.FnDecl, T.Lambda)):
            return
        if isinstance(n, T.Return):
            out.append(n)
        if isinstance(n, T.Node):
            for f in n.FIELDS:
                walk(getattr(n, f))
        elif isinstance(n, (list, tuple)):
            for x in n:
                walk(x)

    walk(stmts)
    return out


BLIND = ("type", "len")   # prelude functions that read a value without handling it or giving it back


def blind_call(n, sc):
    return (isinstance(n, T.Call) and isinstance(n.callee, T.Name) and n.callee.name in BLIND
            and sc.kind(n.callee.name) == "blind")


def no_look(m):
    """A match whose arms neither look at a result nor bind the whole value."""
    return all(isinstance(p, (T.PWild, T.PLit)) for p, _, _ in m.arms)


def names_read(nodes, sc=None):
    """Names read where the read could handle the value or let it escape.
    With sc: reads as the argument of type()/len() or as the subject of a match
    that never looks do not count."""
    out = set()

    def walk(n):
        if sc is not None and blind_call(n, sc):
            for a in n.args:
                if not isinstance(a, T.Name):
                    walk(a)
            return
        if sc is not None and isinstance(n, T.Match) and no_look(n):
            if not isinstance(n.subject, T.Name):
                walk(n.subject)
            walk([b for _, b, _ in n.arms])
            return
        if isinstance(n, T.Name):
            out.add(n.name)
        if isinstance(n, T.Node):
            for f in n.FIELDS:
                walk(getattr(n, f))
        elif isinstance(n, (list, tuple)):
            for x in n:
                walk(x)

    walk(nodes)
    return out


class Checker:
    def __init__(self, prelude, filename):
        self.filename = filename
        self.top = Scope()
        for n in prelude:
            self.top.names[n] = R
        for n in BLIND:
            self.top.names[n] = "blind"
        self.findings = []

    # ---- what is certainly a result -------------------------------------
    def is_result(self, e, sc):
        if isinstance(e, (T.MkOk, T.MkErr)):
            return True
        if isinstance(e, T.Paren):
            return self.is_result(e.expr, sc)
        if isinstance(e, T.Call) and isinstance(e.callee, T.Name):
            return sc.kind(e.callee.name) == R
        if isinstance(e, T.If):
            return (self.block_is_result(e.then, sc)
                    and e.otherwise is not None
                    and (self.is_result(e.otherwise, sc) if isinstance(e.otherwise, T.If)
                         else self.block_is_result(e.otherwise, sc)))
        if isinstance(e, T.Match):
            return bool(e.arms) and all(
                self.block_is_result(b, sc) if blk else self.is_result(b, sc)
                for _, b, blk in e.arms)
        return False

    def holds_result(self, e, sc):
        if self.is_result(e, sc):
            return True
        if isinstance(e, T.ListLit):
            return any(self.holds_result(x, sc) for x in e.items)
        if isinstance(e, T.MapLit):
            return any(self.holds_result(v, sc) for _, v in e.entries)
        return False

    def block_is_result(self, stmts, sc):
        if not stmts:
            return False
        last = stmts[-1]
        if isinstance(last, T.Return):
            return True          # its value is checked with the other returns
        if isinstance(last, T.ExprStmt):
            return self.is_result(last.expr, sc)
        return False

    def fn_is_result(self, params, body, sc):
        inner = Scope(sc)
        for p in params:
            if p:
                inner.names[p] = None
        self.declare(body, inner)
        rets = returns_in(body)
        if any(r.value is None or not self.is_result(r.value, inner) for r in rets):
            return False
        return self.block_is_result(body, inner)

    def declare(self, stmts, sc):
        """Names a block binds. fn declarations: greatest fixpoint (recursion allowed)."""
        fns = [s for s in stmts if isinstance(s, T.FnDecl)]
        for s in stmts:
            if isinstance(s, (T.Let, T.Var)) and s.name:
                sc.names[s.name] = None
            elif isinstance(s, T.Import):
                sc.names[s.name] = None
        for s in fns:
            sc.names[s.name] = R
        changed = True
        while changed:
            changed = False
            for s in fns:
                if sc.names[s.name] == R and not self.fn_is_result(s.params, s.body, sc):
                    sc.names[s.name] = None
                    changed = True
        # let f = fn(...) {...}: a let never changes, so its function is known
        for s in stmts:
            if isinstance(s, T.Let) and s.name and isinstance(s.value, T.Lambda):
                if self.fn_is_result(s.value.params, s.value.body, sc):
                    sc.names[s.name] = R

    # ---- the walk ----------------------------------------------------------
    def report(self, node, why):
        pos, col = node.line, getattr(node.line, "col", 0)
        stack = [node]
        while col == 0 and stack:          # some nodes carry no column: take the first child that does
            n = stack.pop(0)
            c = getattr(getattr(n, "line", None), "col", 0)
            if c and int(n.line) == int(pos):
                col = c
            elif isinstance(n, T.Node):
                stack += [getattr(n, f) for f in n.FIELDS if isinstance(getattr(n, f), T.Node)]
                for f in n.FIELDS:
                    v = getattr(n, f)
                    if isinstance(v, (list, tuple)):
                        stack += [x for x in v if isinstance(x, T.Node)]
        self.findings.append((int(pos), col, why))

    def why(self, e, sc):
        if isinstance(e, T.Call) and isinstance(e.callee, T.Name):
            return "%s() returns a result" % e.callee.name
        if isinstance(e, T.MkOk):
            return "ok(...) is a result"
        if isinstance(e, T.MkErr):
            return "err(...) is a result"
        if isinstance(e, (T.ListLit, T.MapLit)):
            return "this value holds a result"
        if isinstance(e, T.Paren):
            return self.why(e.expr, sc)
        return "this value is a result on every path"

    def block(self, stmts, sc, value_used, top=False):
        """value_used: the block's last statement gives the value of something."""
        if not top:
            sc = Scope(sc)
            self.declare(stmts, sc)
        for i, s in enumerate(stmts):
            checked = not (value_used and i == len(stmts) - 1)
            self.statement(s, sc, checked)
            # point 2 / 3: a result bound to a name that nothing ever reads
            if isinstance(s, (T.Let, T.Var)) and s.name and self.holds_result(s.value, sc):
                if s.name not in names_read(stmts[i + 1:], sc):
                    self.report(s, "nothing ever handles %s (%s)"
                                % (s.name, self.why(s.value, sc)))
                elif isinstance(s, T.Var):
                    self.overwrite(s, stmts[i + 1:], sc)

    def overwrite(self, decl, rest, sc):
        """var r = <result>, then r = ... in the same block before any read of r."""
        for t in rest:
            if isinstance(t, T.Assign) and t.name == decl.name:
                if decl.name not in names_read([t.value], sc):
                    self.report(t, "the result in %s is lost: %s is assigned over before anything handles it"
                                % (decl.name, decl.name))
                return
            if decl.name in names_read([t], sc):
                return

    def statement(self, s, sc, checked):
        if isinstance(s, T.ExprStmt):
            e = s.expr
            if checked and self.holds_result(e, sc):
                self.report(e, self.why(e, sc))
                self.expr(e, sc, statement=False)
            else:
                self.expr(e, sc, statement=checked)
        elif isinstance(s, (T.Let, T.Var, T.Assign)):
            self.expr(s.value, sc)
        elif isinstance(s, T.FnDecl):
            self.function(s.params, s.body, sc)
        elif isinstance(s, T.While):
            self.expr(s.cond, sc)
            self.block(s.body, sc, value_used=False)
        elif isinstance(s, T.For):
            self.expr(s.iterable, sc)
            inner = Scope(sc)
            for n in (s.first, s.second):
                if n:
                    inner.names[n] = None
            self.block(s.body, inner, value_used=False)
        elif isinstance(s, T.Return):
            if s.value is not None:
                self.expr(s.value, sc)

    def function(self, params, body, sc):
        inner = Scope(sc)
        for p in params:
            if p:
                inner.names[p] = None
        self.block(body, inner, value_used=True)

    def expr(self, e, sc, statement=False):
        """statement=True: e is an if/match at a checked statement position, so the
        last statement of each branch is checked too (its value is discarded)."""
        if isinstance(e, T.Lambda):
            self.function(e.params, e.body, sc)
            return
        if isinstance(e, T.If):
            self.expr(e.cond, sc)
            self.block(e.then, sc, value_used=not statement)
            o = e.otherwise
            if isinstance(o, T.If):
                self.expr(o, sc, statement)
            elif o is not None:
                self.block(o, sc, value_used=not statement)
            return
        if isinstance(e, T.Match):
            self.expr(e.subject, sc)
            for pat, body, is_block in e.arms:
                inner = Scope(sc)
                for n in names_bound(pat):
                    inner.names[n] = None
                if is_block:
                    self.block(body, inner, value_used=not statement)
                elif statement and self.holds_result(body, inner):
                    self.report(body, self.why(body, inner))
                else:
                    self.expr(body, inner)
            return
        if isinstance(e, T.Catch):
            self.expr(e.expr, sc)
            inner = Scope(sc)
            if e.name:
                inner.names[e.name] = None
            self.block(e.body, inner, value_used=True)
            return
        if blind_call(e, sc):
            for a in e.args:
                if self.holds_result(a, sc):
                    self.report(a, "%s() does not handle it and nothing else can: %s"
                                % (e.callee.name, self.why(a, sc)))
        if isinstance(e, T.Node):
            for f in e.FIELDS:
                self.sub(getattr(e, f), sc)

    def sub(self, v, sc):
        if isinstance(v, T.Node):
            self.expr(v, sc)
        elif isinstance(v, (list, tuple)):
            for x in v:
                self.sub(x, sc)

    def run(self, stmts):
        self.declare(stmts, self.top)
        self.block(stmts, self.top, value_used=False, top=True)
        return sorted(set(self.findings))


def names_bound(p):
    if isinstance(p, T.PBind):
        return [p.name]
    if isinstance(p, (T.POk, T.PErr)):
        return names_bound(p.inner)
    if isinstance(p, T.PList):
        out = []
        for x in p.items:
            out += names_bound(x)
        if isinstance(p.rest, str):
            out.append(p.rest)
        return out
    return []


def check_file(path, prelude):
    with open(path, encoding="utf-8-sig") as f:
        src = f.read()
    stmts = parse(src, path)
    return Checker(prelude, path).run(stmts)


def main(argv):
    prelude = prelude_result_names(os.path.join("docs", "STDLIB.md"))
    bad = 0
    for path in argv:
        for line, col, why in check_file(path, prelude):
            print("%s:%d:%d: dropped result: %s" % (path, line, col, why))
            bad += 1
    return 2 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
