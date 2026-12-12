"""json: parse_json and to_json (docs/STDLIB.md, section json).

The parser is written here rather than taken from Python's json module, so that
every err reason is ours and fixed by the spec (decision dc_e3249edd5759): a
second implementation of Wisp can give the same text, and the suite can test it.

parse_json reads outside data, so a bad document is an err. to_json only sees
values the program built itself, so a value JSON cannot hold is a bug: Panic.
"""
import math

from wisp.stdlib.registry import builtin
from wisp.stdlib._check import want
from wisp.values import Ok, Err, Panic, type_name, key_value, _quote

MAX_DEPTH = 200
_WS = " \t\n\r"
_ESC = {'"': '"', "\\": "\\", "/": "/", "b": "\b", "f": "\f", "n": "\n", "r": "\r", "t": "\t"}


class _Bad(Exception):
    def __init__(self, at, what):
        Exception.__init__(self, what)
        self.at = at
        self.what = what


def _show(ch):
    """A character inside an err reason, quoted so that a space or a quote is visible."""
    if ch == "'":
        return '"\'"'
    if ch < " " or ch == "\x7f":
        return "U+%04X" % ord(ch)
    return "'" + ch + "'"


class _Parser:
    def __init__(self, text):
        self.s = text
        self.i = 0
        self.n = len(text)

    def where(self, at):
        line = self.s.count("\n", 0, at) + 1
        col = at - (self.s.rfind("\n", 0, at) + 1) + 1
        return "line %d, column %d" % (line, col)

    def ws(self):
        s, i, n = self.s, self.i, self.n
        while i < n and s[i] in _WS:
            i += 1
        self.i = i

    def unexpected(self):
        if self.i >= self.n:
            raise _Bad(self.i, "unexpected end of input")
        raise _Bad(self.i, "unexpected character " + _show(self.s[self.i]))

    def value(self, depth):
        self.ws()
        if self.i >= self.n:
            self.unexpected()
        c = self.s[self.i]
        if c == "{":
            return self.obj(depth)
        if c == "[":
            return self.arr(depth)
        if c == '"':
            return self.string()
        if c == "-" or "0" <= c <= "9":
            return self.number()
        for word, v in (("true", True), ("false", False), ("null", None)):
            if self.s.startswith(word, self.i):
                self.i += len(word)
                return v
        self.unexpected()

    def obj(self, depth):
        if depth >= MAX_DEPTH:      # a container at level 201 is refused; 200 levels are allowed
            raise _Bad(self.i, "nested more than %d deep" % MAX_DEPTH)
        self.i += 1
        out = {}
        self.ws()
        if self.i < self.n and self.s[self.i] == "}":
            self.i += 1
            return out
        while True:
            self.ws()
            if self.i >= self.n or self.s[self.i] != '"':
                self.unexpected()
            at = self.i
            k = self.string()
            if k in out:
                raise _Bad(at, "duplicate key " + _quote(k))
            self.ws()
            if self.i >= self.n or self.s[self.i] != ":":
                self.unexpected()
            self.i += 1
            out[k] = self.value(depth + 1)
            self.ws()
            if self.i < self.n and self.s[self.i] == ",":
                self.i += 1
                continue
            if self.i < self.n and self.s[self.i] == "}":
                self.i += 1
                return out
            self.unexpected()

    def arr(self, depth):
        if depth >= MAX_DEPTH:
            raise _Bad(self.i, "nested more than %d deep" % MAX_DEPTH)
        self.i += 1
        out = []
        self.ws()
        if self.i < self.n and self.s[self.i] == "]":
            self.i += 1
            return ()
        while True:
            out.append(self.value(depth + 1))
            self.ws()
            if self.i < self.n and self.s[self.i] == ",":
                self.i += 1
                continue
            if self.i < self.n and self.s[self.i] == "]":
                self.i += 1
                return tuple(out)
            self.unexpected()

    def hex4(self):
        h = self.s[self.i:self.i + 4]
        if len(h) < 4 or any(c not in "0123456789abcdefABCDEF" for c in h):
            raise _Bad(self.i - 2, "bad escape \\u" + h[:4])
        self.i += 4
        return int(h, 16)

    def string(self):
        s, n = self.s, self.n
        self.i += 1
        out = []
        while True:
            j = self.i
            while j < n and s[j] != '"' and s[j] != "\\" and s[j] >= " ":
                j += 1
            out.append(s[self.i:j])
            self.i = j
            if j >= n:
                raise _Bad(j, "unexpected end of input")
            c = s[j]
            if c == '"':
                self.i = j + 1
                return "".join(out)
            if c < " ":
                raise _Bad(j, "control character " + _show(c) + " in a string")
            # a backslash
            if j + 1 >= n:
                raise _Bad(j + 1, "unexpected end of input")
            e = s[j + 1]
            if e in _ESC:
                out.append(_ESC[e])
                self.i = j + 2
                continue
            if e != "u":
                raise _Bad(j, "bad escape \\" + e)
            self.i = j + 2
            cp = self.hex4()
            if 0xD800 <= cp <= 0xDBFF and s.startswith("\\u", self.i):
                save = self.i
                self.i += 2
                lo = self.hex4()
                if 0xDC00 <= lo <= 0xDFFF:
                    cp = 0x10000 + ((cp - 0xD800) << 10) + (lo - 0xDC00)
                else:
                    self.i = save
            if 0xD800 <= cp <= 0xDFFF:
                raise _Bad(j, "lone surrogate \\u%04x" % cp)
            out.append(chr(cp))

    def number(self):
        s, n, start = self.s, self.n, self.i
        i = start
        if s[i] == "-":
            i += 1
        if i < n and s[i] == "0":
            i += 1
        elif i < n and "1" <= s[i] <= "9":
            while i < n and "0" <= s[i] <= "9":
                i += 1
        else:
            self.i = i
            self.unexpected()
        is_float = False
        if i < n and s[i] == ".":
            i += 1
            if not (i < n and "0" <= s[i] <= "9"):
                self.i = i
                self.unexpected()
            while i < n and "0" <= s[i] <= "9":
                i += 1
            is_float = True
        if i < n and s[i] in "eE":
            i += 1
            if i < n and s[i] in "+-":
                i += 1
            if not (i < n and "0" <= s[i] <= "9"):
                self.i = i
                self.unexpected()
            while i < n and "0" <= s[i] <= "9":
                i += 1
            is_float = True
        self.i = i
        text = s[start:i]
        if not is_float:
            return int(text)
        try:
            v = float(text)
        except OverflowError:
            v = math.inf
        if math.isinf(v):
            raise _Bad(start, "number out of range: " + text)
        return v


@builtin("parse_json", 1)
def parse_json(text):
    want("parse_json", text, "str")
    p = _Parser(text)
    try:
        v = p.value(0)
        p.ws()
        if p.i < p.n:
            raise _Bad(p.i, "text after the value")
    except _Bad as b:
        return Err("json: %s: %s" % (p.where(b.at), b.what))
    return Ok(v)


def _enc(v, indent, depth, out):
    if v is None:
        out.append("null")
    elif v is True:
        out.append("true")
    elif v is False:
        out.append("false")
    elif isinstance(v, int):
        out.append(str(v))
    elif isinstance(v, float):
        if math.isnan(v) or math.isinf(v):
            raise Panic("to_json: JSON has no " + ("nan" if v != v else ("inf" if v > 0 else "-inf")))
        out.append(repr(v))
    elif isinstance(v, str):
        out.append(_json_str(v))
    elif isinstance(v, (tuple, dict)):
        if depth >= MAX_DEPTH:
            raise Panic("to_json: nested more than %d deep" % MAX_DEPTH)
        is_map = isinstance(v, dict)
        items = list(v.items()) if is_map else list(v)
        open_, close = ("{", "}") if is_map else ("[", "]")
        if not items:
            out.append(open_ + close)
            return
        out.append(open_)
        for n, item in enumerate(items):
            if n:
                out.append(",")
            if indent:
                out.append("\n" + " " * (indent * (depth + 1)))
            if is_map:
                k = key_value(item[0])
                if not isinstance(k, str):
                    raise Panic("to_json: a JSON key must be a str, not %s %s" % (type_name(k), _txt(k)))
                out.append(_json_str(k) + (": " if indent else ":"))
                _enc(item[1], indent, depth + 1, out)
            else:
                _enc(item, indent, depth + 1, out)
        if indent:
            out.append("\n" + " " * (indent * depth))
        out.append(close)
    else:
        raise Panic("to_json: JSON has no " + type_name(v))


def _txt(k):
    return "true" if k is True else "false" if k is False else str(k)


def _json_str(s):
    out = ['"']
    for ch in s:
        if ch == '"':
            out.append('\\"')
        elif ch == "\\":
            out.append("\\\\")
        elif ch == "\n":
            out.append("\\n")
        elif ch == "\r":
            out.append("\\r")
        elif ch == "\t":
            out.append("\\t")
        elif ch < " " or ch == "\x7f":
            out.append("\\u%04x" % ord(ch))
        else:
            out.append(ch)
    out.append('"')
    return "".join(out)


@builtin("to_json", (1, 2))
def to_json(v, indent=0):
    want("to_json", indent, "int")
    if indent < 0:
        raise Panic("to_json: negative indent")
    out = []
    _enc(v, indent, 0, out)
    return "".join(out)
