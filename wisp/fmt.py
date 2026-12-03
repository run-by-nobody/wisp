"""wisp fmt: one canonical layout for Wisp source (task tk_1f69889b6ff8).

Pure Python 3, standard library only, no import from the interpreter: the
formatter has its own small lexer so it can keep comments and the exact
spelling of numbers and strings (1_000, "a{b}") which wisp/lexer.py drops.

    python -m wisp fmt file.wisp            print the formatted text
    python -m wisp fmt --write file.wisp    rewrite the file in place
    python -m wisp fmt --check file.wisp    exit 1 if the file is not formatted

The layout
  - 2 spaces per level, one statement per line, `;` becomes a line end.
  - A block written on one line stays on one line if it holds a single
    expression or a single statement (`fn(x) { x + 1 }`, `{ continue }`,
    `{ total = total + x }`, `{ return err("...") }`) and its line fits in
    80 columns; one that holds a newline, a `;` or a comment is opened: one
    statement per line, and so is a one-statement block whose line is too
    wide (the outermost first). A one-line match stays if its arms allow it.
  - Width is the width of the code: a comment at the end of a line is not
    counted in the 80.
  - ( ) [ ] and map literals: if the source breaks the line right after the
    opening bracket, one item per line; otherwise the items are joined on
    the line of the bracket.
  - A pipeline longer than 80 columns of code (or one that cannot sit on one line)
    is broken before every `|>` of that pipeline, one more level in.
  - Comments are kept, in place. At most one blank line in a row.

What the formatter never does (this is why meaning cannot change)
  - It never adds, removes or reorders a token (no comma added or dropped).
  - It removes a newline only where SPEC section 2 says it is ignored
    (inside brackets and maps, after a binary operator , = => |>, before
    |>, between } and else/catch) and adds one only where a newline is
    ignored or was already a statement end.
  - It never moves a newline in front of a call's ( or an index's [.
`meaning_key(text)` below is the list "tokens + statement ends" that these
rules keep unchanged; the tests compare it before and after on every file.
"""
import sys

KEYWORDS = frozenset(
    "let var fn if else while for in match return break continue true false "
    "nothing and or not ok err catch import as".split()
)
OPERATORS = ["|>", "=>", "==", "!=", "<=", ">=", "..",
             "+", "-", "*", "/", "%", "<", ">", "=", "(", ")", "[", "]", "{", "}",
             ",", ":", ".", "?"]
# A newline right after one of these is ignored (SPEC 2, rule 2).
CONTINUES = frozenset(["+", "-", "*", "/", "%", "==", "!=", "<", "<=", ">", ">=",
                       "and", "or", ",", "=", "=>", "|>"])
BLOCK_WORDS = frozenset(["if", "while", "for", "match", "fn", "catch"])
VALUE_WORDS = frozenset(["true", "false", "nothing"])
OPENERS = {"(": ")", "[": "]", "{": "}"}
CLOSERS = frozenset(OPENERS.values())
WIDTH = 80
INDENT = "  "


class FormatError(Exception):
    """The text is not something the formatter can lay out (it is left alone)."""


class Tok(object):
    __slots__ = ("kind", "text", "line", "word", "frame", "bound", "unary", "opens", "closes")

    def __init__(self, kind, text, line):
        self.kind = kind    # INT FLOAT STRING IDENT KW OP COMMENT SEMI
        self.text = text    # exactly as written
        self.line = line
        self.word = False   # a keyword used as a plain name (after '.', or a map key)
        self.frame = None   # the bracket/block it sits in
        self.bound = False  # a statement end sits just before it
        self.unary = False  # a '-' with nothing on its left
        self.opens = None   # the frame this token opens
        self.closes = None  # the frame this token closes


class Frame(object):
    __slots__ = ("kind", "open", "close", "exploded", "semi", "words", "base", "inner", "stmt",
                 "parent", "single", "out_line")

    def __init__(self, kind, open_index, parent=None):
        self.parent = parent
        self.kind = kind    # top block match map paren brack
        self.open = open_index
        self.close = None
        self.exploded = kind == "top"
        self.semi = False
        self.words = []     # if/while/for/match/fn/catch still waiting for their block
        self.base = 0
        self.inner = 0
        self.stmt = 0
        self.single = False  # a one-line block holding one statement: kept if it fits
        self.out_line = None  # the output line its opening bracket is written on

    def sensitive(self):
        """Do newlines end statements here?"""
        return self.kind in ("top", "block", "match")


# ---------------------------------------------------------------- lexer

def _ident_start(c):
    return c == "_" or "a" <= c <= "z" or "A" <= c <= "Z"


def _digit(c):
    return "0" <= c <= "9"


def lex(src):
    """Source text -> tokens, comments and ';' included, nothing else lost."""
    toks = []
    i, n, line = 0, len(src), 1
    while i < n:
        c = src[i]
        if c == "\n":
            line += 1
            i += 1
        elif c in " \t\r":
            i += 1
        elif c == "#":
            j = i
            while j < n and src[j] != "\n":
                j += 1
            toks.append(Tok("COMMENT", src[i:j].rstrip(), line))
            i = j
        elif c == ";":
            toks.append(Tok("SEMI", ";", line))
            i += 1
        elif _digit(c):
            j = i
            while j < n and (_digit(src[j]) or src[j] == "_"):
                j += 1
            kind = "INT"
            if j + 1 < n and src[j] == "." and _digit(src[j + 1]):
                kind = "FLOAT"
                j += 1
                while j < n and (_digit(src[j]) or src[j] == "_"):
                    j += 1
            if j < n and src[j] in "eE":
                k = j + 1
                if k < n and src[k] in "+-":
                    k += 1
                if k < n and _digit(src[k]):
                    kind = "FLOAT"
                    while k < n and _digit(src[k]):
                        k += 1
                    j = k
            if j < n and _ident_start(src[j]):
                raise FormatError("line %d: bad number" % line)
            toks.append(Tok(kind, src[i:j], line))
            i = j
        elif _ident_start(c):
            j = i + 1
            while j < n and (_ident_start(src[j]) or _digit(src[j])):
                j += 1
            word = src[i:j]
            if word == "_":
                toks.append(Tok("OP", word, line))
            elif word in KEYWORDS:
                toks.append(Tok("KW", word, line))
            else:
                toks.append(Tok("IDENT", word, line))
            i = j
        elif c == '"':
            j = i + 1
            while True:
                if j >= n or src[j] == "\n":
                    raise FormatError("line %d: string is not closed on its line" % line)
                ch = src[j]
                if ch == "\\":
                    if j + 1 >= n or src[j + 1] not in 'nt\\"{}':
                        raise FormatError("line %d: unknown escape in string" % line)
                    j += 2
                elif ch == '"':
                    j += 1
                    break
                elif ch == "{":
                    k = j + 1
                    while k < n and src[k] not in '}{"\n':
                        k += 1
                    if k >= n or src[k] != "}" or not src[j + 1:k].strip():
                        raise FormatError("line %d: bad interpolation in string" % line)
                    j = k + 1
                elif ch == "}":
                    raise FormatError("line %d: a lone } in a string" % line)
                else:
                    j += 1
            toks.append(Tok("STRING", src[i:j], line))
            i = j
        else:
            for op in OPERATORS:
                if src.startswith(op, i):
                    toks.append(Tok("OP", op, line))
                    i += len(op)
                    break
            else:
                raise FormatError("line %d: unexpected character %r" % (line, c))
    return toks


# ------------------------------------------------------------ structure

def _is(tok, text):
    return tok is not None and tok.kind in ("OP", "KW") and not tok.word and tok.text == text


def _operand_end(tok):
    """Can a call, an index or a block follow this token on the same line?"""
    if tok is None:
        return False
    if tok.kind in ("INT", "FLOAT", "STRING", "IDENT") or tok.word:
        return True
    if tok.kind == "KW":
        return tok.text in VALUE_WORDS
    return tok.text in (")", "]", "}", "?", "_")


def structure(toks):
    """Find, for every token: its frame, whether a statement ends before it,
    whether a '{' is a block, a match body or a map, whether a '-' is unary."""
    top = Frame("top", -1)
    stack = [top]
    prev = None          # previous token that is not a comment or a ';'
    semi = False
    code = [t for t in toks if t.kind not in ("COMMENT", "SEMI")]
    after = {}
    for a, b in zip(code, code[1:]):
        after[id(a)] = b
    for index, t in enumerate(toks):
        frame = stack[-1]
        if t.kind == "COMMENT":
            t.frame = frame
            continue
        if t.kind == "SEMI":
            t.frame = frame
            if frame.sensitive():
                semi = True
                for outer in stack:     # the block will be opened, so all around it spans lines
                    outer.semi = True
            continue
        nxt = after.get(id(t))
        if t.kind == "KW" and (_is(prev, ".") or (frame.kind == "map" and _is(nxt, ":") and
                                                    (_is(prev, "{") or _is(prev, ",")))):
            t.word = True
        newline = prev is not None and (t.line > prev.line or semi)
        if frame.sensitive() and newline:
            ignored = not semi and (
                (prev.kind != "STRING" and prev.text in CONTINUES)      # rule 2
                or (t.kind == "OP" and t.text == "|>")                   # rule 3
                or (_is(prev, "}") and (_is(t, "else") or _is(t, "catch"))))  # rule 4
            t.bound = not ignored
        semi = False
        if _is(t, "-"):
            t.unary = prev is None or t.bound or not _operand_end(prev) or prev.opens is not None
        if t.kind == "KW" and not t.word and t.text in BLOCK_WORDS:
            frame.words.append(t.text)
        if t.kind == "OP" and t.text in OPENERS:
            kind = {"(": "paren", "[": "brack"}.get(t.text)
            if kind is None:
                kind = "map"
                if prev is not None and not t.bound:
                    if _is(prev, "else") or _is(prev, "=>"):
                        kind = "block"
                    elif _operand_end(prev) and prev.opens is None:
                        word = frame.words.pop() if frame.words else "block"
                        kind = "match" if word == "match" else "block"
            t.frame = frame
            t.opens = Frame(kind, index, frame)
            stack.append(t.opens)
        elif t.kind == "OP" and t.text in CLOSERS:
            if len(stack) == 1 or OPENERS[toks[frame.open].text] != t.text:
                raise FormatError("line %d: '%s' closes nothing" % (t.line, t.text))
            frame.close = index
            t.closes = frame
            stack.pop()
            t.frame = stack[-1]
        else:
            t.frame = frame
        prev = t
    if len(stack) > 1:
        raise FormatError("line %d: '%s' is never closed"
                          % (toks[stack[-1].open].line, toks[stack[-1].open].text))
    # A one-line block holding one statement (`{ continue }`, `{ x = 2 }`) is
    # kept on one line if its line fits: format_text opens it when it does not.
    for t in toks:
        f = t.opens
        if f is None or f.kind != "block":
            continue
        inside = [x for x in toks[f.open + 1:f.close] if x.kind not in ("COMMENT", "SEMI")][:2]
        if not inside:
            continue
        a = inside[0]
        b = inside[1] if len(inside) > 1 else None
        statement = (
            (a.kind == "KW" and not a.word and a.text in
             ("let", "var", "return", "break", "continue", "import", "while", "for"))
            or (_is(a, "fn") and b is not None and b.kind == "IDENT")
            or (a.kind == "IDENT" and _is(b, "=")))
        if statement:
            f.single = True
    _explode(toks)
    return top


def _open(f):
    """Lay out this block one statement per line, and all blocks around it."""
    while f is not None:
        f.semi = True
        f = f.parent


def _explode(toks):
    """Decide, for every bracket and block, whether it spans lines."""
    for t in toks:
        f = t.opens
        if f is None:
            continue
        k = f.open + 1
        while toks[k].kind == "SEMI":
            k += 1
        first = toks[k]
        empty = first.closes is f
        if f.sensitive():
            f.exploded = not empty and (toks[f.close].line > t.line or f.semi)
        else:
            f.exploded = not empty and first.line > t.line


# --------------------------------------------------------------- layout

def _space(p, t):
    """'' or ' ' between two tokens that stay on one line."""
    if p.opens is not None:
        if p.opens.sensitive():
            return "" if t.closes is p.opens else " "
        return ""
    if t.closes is not None:
        return " " if t.closes.sensitive() else ""
    if t.kind == "OP" and not t.word:
        if t.text in (",", "?", ":", "."):
            return ""
        if t.text == "(":
            if _operand_end(p) or (p.kind == "KW" and p.text in ("fn", "ok", "err")):
                return ""
            return " "
        if t.text == "[":
            return "" if _operand_end(p) else " "
    if p.kind == "OP" and not p.word:
        if p.text in (".", ".."):
            return ""
        if p.text == "-" and p.unary:
            return " " if _is(t, "-") else ""
    return " "


def _emit(toks, top, broken):
    """Lay the tokens out. `broken` is the set of pipelines to break; the
    answer is (lines, pipelines) where pipelines maps each one that could be
    broken to the set of output lines its |> sit on."""
    lines = []
    widths = []          # the width of each line without its trailing comment
    cur = []
    state = {"indent": 0, "code": None}
    chains = {}

    def newline(indent, blank=False):
        text = INDENT * state["indent"] + "".join(cur) if cur else ""
        code = state["code"]
        lines.append(text)
        widths.append(len(text) if code is None else len(INDENT * state["indent"] + "".join(cur[:code])))
        del cur[:]
        state["code"] = None
        if blank:
            lines.append("")
            widths.append(0)
        state["indent"] = indent

    top.stmt = 0
    stack = [top]
    prev = None          # previous token written
    code_prev = None     # previous token written that is not a comment
    index = 0
    n = len(toks)
    while index < n:
        t = toks[index]
        index += 1
        if t.kind == "SEMI":
            continue
        if t.closes is not None:
            closing = stack.pop()
        else:
            closing = None
        frame = stack[-1]
        # the next token that is not a comment decides whether a comment
        # sits between two statements or in the middle of one
        code_next = t
        if t.kind == "COMMENT":
            k = index
            while k < n and toks[k].kind in ("COMMENT", "SEMI"):
                k += 1
            code_next = toks[k] if k < n else None
        if code_next is None or code_next.closes is not None:
            starts = True
        elif code_prev is None or code_prev.opens is not None:
            starts = True
        elif frame.sensitive():
            starts = code_next.bound
        else:
            starts = frame.exploded and _is(code_prev, ",")
        if frame.kind == "match" and frame.exploded and _is(code_prev, ","):
            starts = True
        cont = 0 if starts else 1
        gap = prev is not None and t.line - prev.line >= 2
        # a new statement of this frame: counted whatever stands before it
        # (a trailing comment too), so two pipelines never share one key
        if t.kind != "COMMENT" and frame.sensitive() and t.bound and closing is None:
            frame.stmt += 1

        if prev is None:
            pass
        elif closing is not None and closing.exploded:
            newline(closing.base)
        elif prev.opens is not None and prev.opens.exploded:
            newline(frame.inner)
        elif t.kind == "COMMENT":
            if t.line == prev.line:
                state["code"] = len(cur)
                cur.append("  ")
            else:
                newline(frame.inner + cont, gap)
        elif prev.kind == "COMMENT":
            newline(frame.inner + cont, gap and starts and closing is None)
        elif closing is not None:
            cur.append(_space(prev, t))
        elif frame.sensitive() and t.bound:
            newline(frame.inner, gap)
        elif frame.exploded and frame.kind not in ("top", "block") and _is(prev, ","):
            frame.stmt += 1
            newline(frame.inner)
        elif t.kind == "OP" and t.text == "|>" and (id(frame), frame.stmt) in broken:
            newline(frame.inner + 1)
        else:
            cur.append(_space(prev, t))

        if t.kind == "OP" and t.text == "|>" and frame.exploded:
            chains.setdefault((id(frame), frame.stmt), set()).add(len(lines))
        cur.append(t.text)
        if t.opens is not None:
            f = t.opens
            f.stmt = 0
            f.base = state["indent"]
            f.inner = f.base + 1 if f.exploded else frame.inner
            f.out_line = len(lines)
            stack.append(f)
        prev = t
        if t.kind != "COMMENT":
            code_prev = t
    if cur:
        newline(0)
    return lines, widths, chains


def format_text(src):
    """The canonical layout of a Wisp program. Raises FormatError when the
    text cannot be read (a string left open, a bracket that closes nothing)."""
    if src.startswith("﻿"):
        src = src[1:]
    toks = lex(src)
    if not toks:
        return ""
    top = structure(toks)
    singles = [t.opens for t in toks if t.opens is not None and t.opens.single]
    while True:
        lines, widths, chains = _emit(toks, top, frozenset())
        wide = {}
        for f in singles:       # the outermost kept block of each line too wide
            if not f.exploded and widths[f.out_line] > WIDTH and f.out_line not in wide:
                wide[f.out_line] = f
        if not wide:
            break
        for f in wide.values():
            _open(f)
        _explode(toks)
    broken = set()
    for key, where in chains.items():
        if len(where) > 1 or widths[min(where)] > WIDTH:
            broken.add(key)
    if broken:
        lines, _, _ = _emit(toks, top, broken)
    return "\n".join(line.rstrip() for line in lines) + "\n"


def meaning_key(src):
    """What a layout may not change: every token as written, where the
    statements end, and whether a ( or [ after a value starts its line.
    Comments are listed apart: they must all still be there, in order."""
    if src.startswith("﻿"):
        src = src[1:]
    toks = lex(src)
    structure(toks)
    key = []
    comments = []
    prev = None
    for t in toks:
        if t.kind == "COMMENT":
            comments.append(t.text)
            continue
        if t.kind == "SEMI":
            continue
        inside = prev is not None and prev.opens is not None and prev.opens.sensitive()
        closing = t.closes is not None and t.closes.sensitive()
        if t.bound and not inside and not closing:     # { NL and NL } end nothing
            key.append("<end>")
        if t.kind == "OP" and t.text in ("(", "[") and prev is not None \
                and t.line > prev.line and _operand_end(prev) and not t.bound:
            key.append("<line>")
        key.append(t.kind + ":" + t.text)
        prev = t
    return key, comments


def main(argv):
    mode = "print"
    paths = []
    for a in argv:
        if a == "--write":
            mode = "write"
        elif a == "--check":
            mode = "check"
        else:
            paths.append(a)
    if not paths:
        sys.stderr.write("usage: python -m wisp fmt [--write | --check] file.wisp ...\n")
        return 2
    status = 0
    for path in paths:
        with open(path, "r", encoding="utf-8-sig", newline="") as f:
            src = f.read()
        try:
            out = format_text(src)
        except FormatError as e:
            sys.stderr.write("%s: not formatted: %s\n" % (path, e))
            status = 2
            continue
        if mode == "print":
            sys.stdout.write(out)
        elif mode == "check":
            if out != src.replace("\r\n", "\n"):
                sys.stdout.write("%s: would change\n" % path)
                status = max(status, 1)
        elif out != src:
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(out)
    return status


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
