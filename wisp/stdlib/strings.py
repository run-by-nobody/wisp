"""strings: cut, clean, test, format and parse text."""
import re
import unicodedata

from wisp.stdlib.registry import builtin
from wisp.stdlib._check import want, want_num
from wisp.values import Ok, Err, Panic, fmt, type_name

_INT = re.compile(r"-?[0-9]+\Z")
_WORD = re.compile(r"[^ \t\r\n]+")
_FLOAT = re.compile(r"-?[0-9]+(\.[0-9]+)?([eE][+-]?[0-9]+)?\Z")


@builtin("split", 2)
def split(s, sep):
    want("split", s, "str")
    want("split", sep, "str")
    if sep == "":
        return tuple(s)
    return tuple(s.split(sep))


@builtin("lines", 1)
def lines(s):
    want("lines", s, "str")
    parts = s.replace("\r\n", "\n").split("\n")
    if parts[-1] == "":
        parts.pop()
    return tuple(parts)


@builtin("words", 1)
def words(s):
    want("words", s, "str")
    # Only the separators the reference names: str.split() would also cut at U+001C to U+001F.
    return tuple(_WORD.findall(s))


@builtin("trim", 1)
def trim(s):
    return want("trim", s, "str").strip()


@builtin("upper", 1)
def upper(s):
    return want("upper", s, "str").upper()


@builtin("lower", 1)
def lower(s):
    return want("lower", s, "str").lower()


@builtin("replace", 3)
def replace(s, old, new):
    want("replace", s, "str")
    want("replace", old, "str")
    want("replace", new, "str")
    if old == "":
        raise Panic("replace: the text to replace is empty")
    return s.replace(old, new)


@builtin("starts_with", 2)
def starts_with(s, prefix):
    want("starts_with", s, "str")
    return s.startswith(want("starts_with", prefix, "str"))


@builtin("ends_with", 2)
def ends_with(s, suffix):
    want("ends_with", s, "str")
    return s.endswith(want("ends_with", suffix, "str"))


@builtin("chars", 1)
def chars(s):
    return tuple(want("chars", s, "str"))


@builtin("repeat", 2)
def repeat(s, n):
    want("repeat", s, "str")
    want("repeat", n, "int")
    if n < 0:
        raise Panic("repeat: negative count")
    return s * n


def _pad(fname, s, width, fill):
    want(fname, s, "str")
    want(fname, width, "int")
    want(fname, fill, "str")
    if len(fill) != 1:
        raise Panic("%s: the fill must be one character" % fname)
    return fill * max(0, width - len(s))


@builtin("pad_left", (2, 3))
def pad_left(s, width, fill=" "):
    return _pad("pad_left", s, width, fill) + s


@builtin("pad_right", (2, 3))
def pad_right(s, width, fill=" "):
    return s + _pad("pad_right", s, width, fill)


@builtin("fixed", 2)
def fixed(x, digits):
    want_num("fixed", x)
    want("fixed", digits, "int")
    if digits < 0:
        raise Panic("fixed: negative number of digits")
    if isinstance(x, int):
        # An int is written exactly; going through float would change its digits.
        return str(x) + ("." + "0" * digits if digits else "")
    return "%.*f" % (digits, x)


@builtin("parse_int", 1)
def parse_int(s):
    want("parse_int", s, "str")
    if _INT.match(s):
        return Ok(int(s))
    return Err("not an integer: " + s)


@builtin("parse_float", 1)
def parse_float(s):
    want("parse_float", s, "str")
    if _FLOAT.match(s):
        return Ok(float(s))
    return Err("not a number: " + s)


@builtin("thousands", 1)
def thousands(n):
    """An int with a comma between groups of three digits: 1234567 -> "1,234,567"."""
    want("thousands", n, "int")
    return "{:,}".format(n)


def _cell(v):
    return v if isinstance(v, str) else fmt(v)


@builtin("table", (1, 2))
def table(rows, align=None):
    """Rows of cells as aligned text: numbers to the right, everything else to the left.

    align: optional, one letter per column, "l" (left) or "r" (right), e.g. "lrr"."""
    want("table", rows, "list")
    if align is not None:
        want("table", align, "str")
        if any(c not in "lr" for c in align):
            raise Panic("table: align may only hold l and r, got " + fmt(align, False))
    if not rows:
        return ""
    width = None
    for n, row in enumerate(rows, 1):
        if type_name(row) != "list":
            raise Panic("table: row %d is a %s, not a list" % (n, type_name(row)))
        if width is None:
            width = len(row)
        elif len(row) != width:
            raise Panic("table: row %d has %d cells, row 1 has %d" % (n, len(row), width))
    if align is not None and len(align) != width:
        raise Panic("table: align has %d letters for %d columns" % (len(align), width))
    cells = [[_cell(v) for v in row] for row in rows]
    sizes = [max(len(r[c]) for r in cells) for c in range(width)]
    out = []
    for row, texts in zip(rows, cells):
        parts = []
        for c, (v, t, w) in enumerate(zip(row, texts, sizes)):
            if align is not None:
                right = align[c] == "r"
            else:
                right = isinstance(v, (int, float)) and not isinstance(v, bool)
            parts.append(t.rjust(w) if right else t.ljust(w))
        out.append("  ".join(parts).rstrip())
    return "\n".join(out)


@builtin("parse_csv_line", (1, 2))
def parse_csv_line(line, sep=","):
    """One line of a spreadsheet file (RFC 4180) as its cells.

    A cell that starts with a quote ends at the next lone quote; inside it the
    separator is plain text and "" is one quote. A quote inside a cell that did
    not start with one is kept as it is. Nothing is trimmed."""
    want("parse_csv_line", line, "str")
    want("parse_csv_line", sep, "str")
    if len(sep) != 1 or sep in "\"\r\n":
        raise Panic("parse_csv_line: the separator must be one character other than a quote "
                    "or a line end, got " + fmt(sep, False))
    cells = []
    i, n = 0, len(line)
    while True:
        if i < n and line[i] == '"':
            start = i
            i += 1
            text = []
            while True:
                if i >= n:
                    return Err("csv: column %d: unclosed quote" % (start + 1))
                c = line[i]
                if c == '"':
                    if i + 1 < n and line[i + 1] == '"':
                        text.append('"')
                        i += 2
                        continue
                    i += 1
                    break
                text.append(c)
                i += 1
            if i < n and line[i] != sep:
                return Err("csv: column %d: text after a closing quote" % (i + 1))
            cells.append("".join(text))
        else:
            j = line.find(sep, i)
            if j < 0:
                j = n
            cells.append(line[i:j])
            i = j
        if i >= n:
            return Ok(tuple(cells))
        i += 1          # past the separator: a cell follows, empty if the line ends here
        if i >= n:
            cells.append("")
            return Ok(tuple(cells))


def _every(fname, s, test):
    want(fname, s, "str")
    return len(s) > 0 and all(test(c) for c in s)


@builtin("is_letter", 1)
def is_letter(s):
    """true when s is not empty and every character is a letter of any script,
    or a combining accent (so "e" followed by U+0301 counts, as it shows "é")."""
    return _every("is_letter", s, lambda c: unicodedata.category(c)[0] in "LM")


@builtin("is_digit", 1)
def is_digit(s):
    """true when s is not empty and every character is a decimal digit of any script."""
    return _every("is_digit", s, lambda c: unicodedata.category(c) == "Nd")
