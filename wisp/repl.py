"""The REPL: `python -m wisp` with no file, on a terminal (SPEC section 10).

One entry is one statement or more, read line by line until the text parses;
an entry whose text stops before a bracket, a block or an operator is finished
asks for more ("... "). Every entry runs in a new top-level scope whose parent
is the previous entry's: names stay, a name can be declared again (it hides
the old one, closures keep what they saw).

The value of every expression statement typed at the prompt is shown in its
quoted form (nothing shows nothing), and showing it handles every result in it
(SPEC 7, "What handles a result", item 7). A panic or a top-level `?` is shown
and the session goes on with what was already bound. After each entry, a
result that nobody handled and no name can reach any more is reported as the
drop rule says; when the session ends, a name that still holds an unhandled
result is the end-of-program panic of point 3 (exit code 2).

Positions are counted over the whole session, so a panic inside a function typed
ten lines ago points at its line and shows it.
"""
import sys

from wisp import values
from wisp.lexer import WispSyntaxError
from wisp.values import Panic, fmt, handle_deep, unhandled_ids, unhandled_in

FILE = "<repl>"
PROMPT = "wisp> "
MORE = "...   "
BANNER = ("Wisp 0.2. Type a statement; its value is shown. "
          "Leave with Ctrl-D (on Windows: Ctrl-Z, then Enter).")


def _unfinished(error, text):
    """True when the syntax error is only that the text stops too early: the parser
    reached the end of the text (an open bracket, block, match or a line ending
    with an operator). Then the next line continues the entry."""
    pos = error.line
    lines = text.split("\n")
    last = len(lines)
    while last > 1 and not lines[last - 1].strip():
        last -= 1
    try:
        line, col = int(pos), getattr(pos, "col", 0)
    except (TypeError, ValueError):
        return False
    if line > last:
        return True
    return line == last and col > len(lines[last - 1].rstrip())


class Session:
    """A REPL session. feed() takes one entry's text; tests drive it without a terminal."""

    def __init__(self, out=None, err=None, interp=None):
        from wisp.interp import Interpreter, TopScope
        self.out = out or sys.stdout
        self.err = err or sys.stderr
        self.interp = interp or Interpreter()
        self.scope = TopScope(self.interp.globals)
        self.lines = []          # every line typed so far: positions count over the session
        values.forget_results()

    # ---- reading

    def needs_more(self, text):
        """None when text is a whole entry (or a real syntax error), else True."""
        from wisp.parser import parse
        try:
            parse(self._padded(text), FILE)
        except WispSyntaxError as e:
            return _unfinished(e, self._padded(text))
        except RecursionError:
            return False
        return False

    def _padded(self, text):
        return "\n" * len(self.lines) + text

    # ---- running one entry

    def feed(self, text):
        """Run one entry. Returns False when it ended on an error (syntax, panic, ?)."""
        from wisp.cli import excerpt, result_note
        from wisp.interp import PropagateSignal, TopScope
        from wisp.parser import parse
        from wisp import tree as T

        source = self._padded(text)
        self.lines.extend(text.split("\n"))
        session_text = "\n".join(self.lines)
        try:
            stmts = parse(source, FILE)
        except WispSyntaxError as e:
            return self._say("syntax error: %s" % e, excerpt(e.line, session_text, FILE))
        except RecursionError:
            return self._say("syntax error: the program is nested too deeply")

        scope = TopScope(self.scope)
        self.scope = scope
        ok = True
        try:
            self._run(stmts, scope, T)
        except Panic as p:
            line = getattr(p, "line", None)
            notes = excerpt(line, session_text, FILE) + result_note(getattr(p, "result", None), line)
            from wisp.lexer import where
            ok = self._say("panic: %s%s" % (where(line) + ": " if line else "", p), notes)
        except PropagateSignal as p:
            ok = self._say("error: " + fmt(p.err.value))
        except RecursionError:
            ok = self._say("panic: stack overflow: the recursion is too deep")
        except Exception as e:  # a bug of ours: say it, keep the session
            ok = self._say("panic: internal error (a bug in the interpreter or the library): %s: %s"
                           % (type(e).__name__, e))
        lost = self._lost_since()
        if lost is not None and ok:
            p = self.interp.lost(lost, ": no name can reach it any more", None, True)
            from wisp.lexer import where
            line = getattr(p, "line", None)
            ok = self._say("panic: %s%s" % (where(line) + ": " if line else "", p),
                           excerpt(line, session_text, FILE) + result_note(lost, line))
        return ok

    def _run(self, stmts, scope, T):
        interp = self.interp
        for s in stmts:
            if type(s) is T.FnDecl:
                from wisp.interp import Function
                try:
                    scope.declare(s.name, Function(s.name, s.params, s.body, scope, interp))
                except Panic as p:
                    p.line = s.line
                    raise
        table = interp.stmt_table
        for s in stmts:
            if type(s) is T.ExprStmt:
                v = interp.eval(s.expr, scope)
                handle_deep(v)      # SPEC 7 item 7: what the prompt shows is handled
                if v is not None:
                    self.out.write(fmt(v, False) + "\n")
                    self.out.flush()
            elif type(s) is not T.FnDecl:
                try:
                    table[type(s)](s, scope)
                except Panic as p:
                    if getattr(p, "line", None) is None:
                        p.line = s.line
                    raise

    # ---- the drop rule between entries

    def _reachable(self):
        ids = set()
        s = self.scope
        while s is not None and s is not self.interp.globals:
            for v in s.vars.values():
                t = type(v)
                if t is values.Ok or t is values.Err or t is tuple or t is dict:
                    unhandled_ids(v, ids)
            s = s.parent
        return ids

    def _lost_since(self):
        """The first unhandled result that no name reaches any more (values.LOST);
        a loss is reported once."""
        return values.first_lost()

    def holder(self):
        """(name, result) of the first name that still holds an unhandled result, or None."""
        s = self.scope
        while s is not None and s is not self.interp.globals:
            for name, v in s.vars.items():
                r = unhandled_in(v) if type(v) in (values.Ok, values.Err, tuple, dict) else None
                if r is not None:
                    return name, r
            s = s.parent
        return None

    def finish(self):
        """The session ends: point 3 of the drop rule. Returns the exit code."""
        from wisp.cli import excerpt, result_note
        from wisp.lexer import where
        held = self.holder()
        if held is None:
            return 0
        name, r = held
        p = self.interp.lost(r, ": the session ended and %s still holds it" % name, None, True)
        line = getattr(p, "line", None)
        self._say("panic: %s%s" % (where(line) + ": " if line else "", p),
                  excerpt(line, "\n".join(self.lines), FILE) + result_note(r, line))
        return 2

    def _say(self, message, notes=()):
        try:
            self.out.flush()
        except (OSError, ValueError):
            pass
        self.err.write("\n".join([message] + list(notes)) + "\n")
        self.err.flush()
        return False


def run(read=None, out=None, err=None, banner=True):
    """The loop. read(prompt) returns a line without its end, or None at the end of input."""
    if read is None:
        def read(prompt):
            try:
                return input(prompt)
            except EOFError:
                return None
    session = Session(out, err)
    if banner:
        session.out.write(BANNER + "\n")
        session.out.flush()
    while True:
        line = read(PROMPT)
        if line is None:
            break
        if not line.strip():
            continue
        text = line
        while session.needs_more(text):
            more = read(MORE)
            if more is None:
                break
            text += "\n" + more
        session.feed(text)
    if banner:
        session.out.write("\n")
    return session.finish()
