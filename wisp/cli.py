"""Command line of the interpreter and the mapping from outcomes to exit codes (SPEC section 7)."""
import sys
import threading

from wisp.lexer import Pos, WispSyntaxError, where
from wisp.values import Panic, fmt

USAGE = ("usage: python -m wisp [file.wisp] [args...]   (no file: the program is read from standard input;\n"
         "                                              on a terminal, the REPL starts)\n"
         "       python -m wisp fmt [--check | --write] file.wisp ...   (one canonical layout)\n"
         "       python -m wisp --version                              (print the version and exit)")


def run_source(source, args, filename=None):
    """Run program text; return the exit code. Never lets a Python traceback out for a Wisp bug."""
    from wisp.interp import Interpreter, PropagateSignal
    from wisp.parser import parse
    from wisp.stdlib import registry

    registry.PROGRAM_ARGS[:] = list(args)   # in place: library code may hold a reference
    try:
        tree = parse(source, filename)
    except WispSyntaxError as e:
        return _fail("syntax error: %s" % e, 2, excerpt(e.line, source, filename))
    except RecursionError:
        return _fail("syntax error: the program is nested too deeply", 2)
    try:
        Interpreter().run_tree(tree)
    except Panic as p:
        if getattr(p, "syntax", False):     # a syntax error in an imported file (SPEC 9)
            return _fail("syntax error: %s" % p, 2)
        line = getattr(p, "line", None)
        notes = excerpt(line, source, filename) + result_note(getattr(p, "result", None), line)
        return _fail("panic: %s%s" % (where(line) + ": " if line else "", p), 2, notes)
    except PropagateSignal as p:
        return _fail("error: " + fmt(p.err.value), 1)
    except Exception as e:  # a bug of ours, not of the Wisp program: still no traceback, still exit 2
        return _fail("panic: internal error (a bug in the interpreter or the library): %s: %s"
                     % (type(e).__name__, e), 2)
    _flush()
    return 0


def _flush():
    try:
        sys.stdout.flush()
    except (OSError, ValueError):
        pass


def excerpt(pos, source, filename):
    """The source line of a position and a caret under its column, as text lines (maybe none).

    source/filename: the main program, already read. A position in another file
    (a module) is shown by reading that file again."""
    if not isinstance(pos, Pos) or pos.col < 1:
        return []
    if pos.file != filename:
        try:
            with open(pos.file, "r", encoding="utf-8-sig") as f:
                source = f.read()
        except (OSError, UnicodeDecodeError, TypeError):
            return []
    lines = source.split("\n")
    if not 1 <= pos <= len(lines):
        return []
    text = lines[pos - 1].rstrip("\r")
    number = "%d" % pos
    pad = "".join("\t" if c == "\t" else " " for c in text[:pos.col - 1])
    pad += " " * (pos.col - 1 - len(pad))
    return ["  %s | %s" % (number, text), "  %s | %s^" % (" " * len(number), pad)]


def result_note(r, pos):
    """One more line for the drop rule: which result was lost, who returned it, where it was made."""
    if r is None:
        return []
    note = "  the result is " + fmt(r, False)
    if r.by:
        note += ", returned by %s()" % r.by
    o = r.origin
    if isinstance(o, Pos) and not (isinstance(pos, Pos) and (int(o), o.col, o.file) == (int(pos), pos.col, pos.file)):
        note += ", made at " + o.where()
    return [note]


def _fail(message, code, notes=()):
    _flush()
    sys.stderr.write("\n".join([message] + list(notes)) + "\n")
    return code


def main(argv):
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", newline="\n")
        except (AttributeError, ValueError):
            pass
    if argv and argv[0] in ("-h", "--help"):
        print(USAGE)
        return 0
    if argv and argv[0] in ("-V", "--version"):
        from wisp import __version__
        print("wisp %s" % __version__)
        return 0
    if argv and argv[0] == "fmt":      # python -m wisp fmt [--check | --write] file.wisp ...
        from wisp.fmt import main as fmt_main
        return fmt_main(argv[1:])
    filename = None
    if argv and argv[0] != "-":
        filename = argv[0]
        try:
            with open(argv[0], "r", encoding="utf-8-sig", newline=None) as f:
                source = f.read()
        except (OSError, UnicodeDecodeError) as e:
            sys.stderr.write("wisp: cannot read %s: %s\n" % (argv[0], e))
            return 2
    elif _is_terminal(sys.stdin):
        return _start(_repl)
    else:
        try:
            sys.stdin.reconfigure(encoding="utf-8-sig")
        except (AttributeError, ValueError):
            pass
        source = sys.stdin.read()
    args = argv[1:]
    return _start(lambda: run_source(source, args, filename))


def _is_terminal(stream):
    try:
        return stream is not None and stream.isatty()
    except (AttributeError, ValueError, OSError):
        return False


def _repl():
    from wisp import repl
    return repl.run()


def _start(work):
    """Deep recursion in a Wisp program is deep recursion here: run work() in a thread
    with a big stack. Ctrl-C ends the process with code 130, without a Python traceback."""
    result = []
    sys.setrecursionlimit(3000)
    for megabytes in (255, 128, 64, 16):
        try:
            threading.stack_size(megabytes * 1024 * 1024)
        except (ValueError, RuntimeError):
            continue
        sys.setrecursionlimit(megabytes * 800)
        break
    t = threading.Thread(target=lambda: result.append(work()), daemon=True)
    t.start()
    try:
        while t.is_alive():
            t.join(0.2)
    except KeyboardInterrupt:
        _flush()
        sys.stderr.write("\ninterrupted\n")
        return 130
    return result[0] if result else 2
