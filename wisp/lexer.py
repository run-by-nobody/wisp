"""Wisp lexer: source text -> list of Token (SPEC section 2).

Newline handling done here:
  - consecutive statement ends (newlines, ';') collapse into one NL token;
  - a newline after a binary operator, ',', '=', '=>' or '|>' is dropped (rule 2);
  - a newline before a line that starts with '|>' is dropped (rule 3).
Rule 1 (newlines inside ( ), [ ] and map literals) needs to know whether a '{'
is a block or a map, so the parser does it.
"""

KEYWORDS = frozenset(
    "let var fn if else while for in match return break continue true false "
    "nothing and or not ok err catch import as".split()
)

# Token kinds: INT FLOAT STRING IDENT NL EOF, '_' , every keyword (kind == the word)
# and every operator / punctuation (kind == its text).
OPERATORS = [
    "|>", "=>", "==", "!=", "<=", ">=", "..",
    "+", "-", "*", "/", "%", "<", ">", "=", "(", ")", "[", "]", "{", "}",
    ",", ":", ".", "?",
]

# A newline right after one of these is ignored (rule 2).
CONTINUES = frozenset(
    ["+", "-", "*", "/", "%", "==", "!=", "<", "<=", ">", ">=", "and", "or", ",", "=", "=>", "|>"]
)

ESCAPES = {"n": "\n", "t": "\t", "\\": "\\", '"': '"', "{": "{", "}": "}"}


class Pos(int):
    """A place in a source text. It IS the line number (an int), and also carries
    .col (1-based column, 0 when unknown) and .file (None: standard input).
    Every token and every tree node has one in .line, so old code that reads
    .line as a number keeps working."""

    def __new__(cls, line, col=0, file=None):
        self = int.__new__(cls, line)
        self.col = col
        self.file = file
        return self

    def where(self):
        """file:line:column, the form used in every message on standard error."""
        return "%s:%d:%d" % (self.file or "<stdin>", self, self.col)


def where(line):
    """The text of a position: file:line:column, or 'line N' for a bare int."""
    return line.where() if isinstance(line, Pos) else "line %d" % line


class WispSyntaxError(Exception):
    def __init__(self, message, line):
        Exception.__init__(self, message)
        self.message = message
        self.line = line        # a Pos (or a plain int line number)

    def __str__(self):
        return "%s: %s" % (where(self.line), self.message)


class Token:
    __slots__ = ("kind", "value", "line", "nl_before", "offsets")

    def __init__(self, kind, value, line, nl_before=False):
        self.kind = kind
        self.value = value      # int, float, identifier text, string parts, or the text
        self.line = line        # a Pos: line, .col, .file
        self.nl_before = nl_before  # a real newline sits between the previous token and this one
        self.offsets = None     # STRING only: for each interpolation, how far its text starts after the quote

    def __repr__(self):
        return "Token(%s, %r, line %d)" % (self.kind, self.value, self.line)


def _is_ident_start(c):
    return c == "_" or ("a" <= c <= "z") or ("A" <= c <= "Z")


def _is_ident_part(c):
    return _is_ident_start(c) or ("0" <= c <= "9")


def _is_digit(c):
    return "0" <= c <= "9"


def tokenize(src, line=1, file=None, col0=0):
    """Return the tokens of a program, ending with one EOF token.

    `line` is the number of the first line, `file` its name (None: standard input),
    `col0` the number of columns before the text on that first line (an interpolation
    is lexed on its own and still reports its true column)."""
    tokens = []
    i = 0
    n = len(src)
    saw_newline = False
    line_start = -col0     # index of the first character of the current line

    def at(k):
        return Pos(line, k - line_start + 1, file)

    def add(kind, value, ln):
        nonlocal saw_newline
        tokens.append(Token(kind, value, ln, saw_newline))
        saw_newline = False

    def add_nl(text, ln):
        if not tokens or tokens[-1].kind == "NL":
            return
        if text == "\n" and tokens[-1].kind in CONTINUES:
            return
        tokens.append(Token("NL", text, ln))

    while i < n:
        c = src[i]
        if c == "\n":
            add_nl("\n", at(i))
            saw_newline = True
            line += 1
            i += 1
            line_start = i
        elif c in " \t\r":
            i += 1
        elif c == "#":
            while i < n and src[i] != "\n":
                i += 1
        elif c == ";":
            add_nl(";", at(i))
            i += 1
        elif _is_digit(c):
            i = _number(src, i, at(i), add)
        elif _is_ident_start(c):
            j = i + 1
            while j < n and _is_ident_part(src[j]):
                j += 1
            word = src[i:j]
            if word == "_":
                add("_", word, at(i))
            elif word in KEYWORDS:
                add(word, word, at(i))
            else:
                add("IDENT", word, at(i))
            i = j
        elif c == '"':
            start = at(i)
            i, parts, offsets = _string(src, i, start, at)
            add("STRING", parts, start)
            tokens[-1].offsets = offsets
        else:
            for op in OPERATORS:
                if src.startswith(op, i):
                    if op == "|>" and tokens and tokens[-1].kind == "NL" and tokens[-1].value == "\n":
                        tokens.pop()  # rule 3
                    add(op, op, at(i))
                    i += len(op)
                    break
            else:
                raise WispSyntaxError("unexpected character %r" % c, at(i))
    if tokens and tokens[-1].kind != "NL":
        tokens.append(Token("NL", "\n", at(n)))
    tokens.append(Token("EOF", None, at(n), saw_newline))
    return tokens


def _number(src, i, line, add):
    n = len(src)
    j = i
    while j < n and (_is_digit(src[j]) or src[j] == "_"):
        j += 1
    is_float = False
    if j + 1 < n and src[j] == "." and _is_digit(src[j + 1]):
        is_float = True
        j += 1
        while j < n and (_is_digit(src[j]) or src[j] == "_"):
            j += 1
    if j < n and src[j] in "eE":
        k = j + 1
        if k < n and src[k] in "+-":
            k += 1
        if k < n and _is_digit(src[k]):
            is_float = True
            while k < n and _is_digit(src[k]):
                k += 1
            j = k
    text = src[i:j]
    if j < n and _is_ident_start(src[j]):
        raise WispSyntaxError("bad number: %s%s" % (text, src[j]), line)
    if text.endswith("_") or "__" in text or "_." in text or "._" in text:
        raise WispSyntaxError("bad number: " + text, line)
    clean = text.replace("_", "")
    if is_float:
        add("FLOAT", float(clean), line)
    else:
        add("INT", int(clean), line)
    return j


def _string(src, i, line, at):
    """Lex a string starting at the opening quote. Returns (index after it, parts, offsets).

    offsets has, for each interpolation in order, the distance from the opening
    quote to the first character of its text (the parser turns it into a column).
    An error points at the character that is wrong (`at(index)` gives its position).

    parts is a list whose items are either a str (literal text) or a tuple
    ("expr", source_text) for an interpolation. Adjacent text is merged.
    """
    n = len(src)
    j = i + 1
    parts = []
    offsets = []
    buf = []
    while True:
        if j >= n or src[j] == "\n":
            raise WispSyntaxError("string is not closed on its line", line)
        c = src[j]
        if c == '"':
            j += 1
            break
        if c == "\\":
            if j + 1 >= n or src[j + 1] not in ESCAPES:
                bad = src[j + 1] if j + 1 < n else ""
                raise WispSyntaxError("unknown escape \\%s in string" % bad, at(j))
            buf.append(ESCAPES[src[j + 1]])
            j += 2
        elif c == "{":
            k = j + 1
            while k < n and src[k] not in '}{"\n':
                k += 1
            if k >= n or src[k] != "}":
                raise WispSyntaxError('an interpolation may not contain ", { or } and must close with }', at(j))
            inner = src[j + 1:k]
            if not inner.strip():
                raise WispSyntaxError("empty interpolation {} in string", at(j))
            if buf:
                parts.append("".join(buf))
                buf = []
            parts.append(("expr", inner))
            offsets.append(j + 1 - i)
            j = k + 1
        elif c == "}":
            raise WispSyntaxError("a lone } in a string: write \\}", at(j))
        else:
            buf.append(c)
            j += 1
    if buf or not parts:
        parts.append("".join(buf))
    return j, parts, offsets
