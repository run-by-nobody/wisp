"""io: files, standard input, standard error, program arguments."""
import os
import sys

from wisp.stdlib import registry
from wisp.stdlib.registry import builtin
from wisp.stdlib._check import want
from wisp.values import Ok, Err, fmt, handle_deep


def _reason(e, path):
    if isinstance(e, FileNotFoundError):
        return "no such file: " + path
    if isinstance(e, IsADirectoryError) or (isinstance(e, PermissionError) and os.path.isdir(path)):
        # Windows answers PermissionError for a directory: same reason on every system
        return "is a directory: " + path
    if isinstance(e, PermissionError):
        return "permission denied: " + path
    if isinstance(e, UnicodeDecodeError):
        return "not utf-8 text: " + path
    return "cannot open: " + path


@builtin("read_file", 1)
def read_file(path):
    want("read_file", path, "str")
    try:
        with open(path, "r", encoding="utf-8", newline="") as f:
            return Ok(f.read().replace("\r\n", "\n"))
    except (OSError, UnicodeDecodeError, ValueError) as e:
        return Err(_reason(e, path))


@builtin("write_file", 2)
def write_file(path, text):
    want("write_file", path, "str")
    want("write_file", text, "str")
    try:
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        return Ok(None)
    except (OSError, ValueError) as e:
        return Err(_reason(e, path))


NOT_UTF8_INPUT = "input is not utf-8 text"


def _piped_bytes():
    """The byte stream under standard input when it is a pipe or a file, else None.

    Piped input is read as bytes and decoded as UTF-8 here, whatever the machine's
    code page: on Windows the text layer decodes with cp1252 and turns "café"
    into "cafÃ©" without a word. A terminal already gives text: left alone."""
    stream = sys.stdin
    buf = getattr(stream, "buffer", None)
    if buf is None:
        return None
    try:
        if stream.isatty():
            return None
    except (AttributeError, ValueError, OSError):
        pass
    return buf


def _decode(raw):
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return None


@builtin("read_line", 0)
def read_line():
    buf = _piped_bytes()
    if buf is None:
        line = sys.stdin.readline()
    else:
        line = _decode(buf.readline())
        if line is None:
            return Err(NOT_UTF8_INPUT)
    if line == "":
        return Err("end of input")
    return Ok(line.rstrip("\n").rstrip("\r"))


def _rest_of_input():
    """All of standard input not read yet, each CR LF made LF; None when it is not UTF-8."""
    buf = _piped_bytes()
    if buf is None:
        text = sys.stdin.read()
    else:
        text = _decode(buf.read())
        if text is None:
            return None
    return text.replace("\r\n", "\n")


@builtin("read_input", 0)
def read_input():
    """The rest of standard input as one text; ok("") once everything was read."""
    text = _rest_of_input()
    if text is None:
        return Err(NOT_UTF8_INPUT)
    return Ok(text)


@builtin("read_lines", 0)
def read_lines():
    """The rest of standard input as a list of lines, cut as lines() cuts."""
    text = _rest_of_input()
    if text is None:
        return Err(NOT_UTF8_INPUT)
    parts = text.split("\n")
    if parts[-1] == "":
        parts.pop()
    return Ok(tuple(parts))


@builtin("write", None)
def write(*args):
    sys.stdout.write(" ".join(fmt(a) for a in args))
    for a in args:
        handle_deep(a)      # like print: what was written has been seen
    return None


@builtin("eprint", None)
def eprint(*args):
    sys.stderr.write(" ".join(fmt(a) for a in args) + "\n")
    for a in args:
        handle_deep(a)      # like print: what was written has been seen
    return None


@builtin("args", 0)
def args():
    return tuple(registry.PROGRAM_ARGS)


@builtin("append_file", 2)
def append_file(path, text):
    """Adds text at the end of the file; makes the file if it does not exist."""
    want("append_file", path, "str")
    want("append_file", text, "str")
    try:
        with open(path, "a", encoding="utf-8", newline="") as f:
            f.write(text)
        return Ok(None)
    except (OSError, ValueError) as e:
        return Err(_reason(e, path))


@builtin("exists", 1)
def exists(path):
    """true when a file or a directory is there."""
    want("exists", path, "str")
    try:
        return os.path.exists(path)
    except ValueError:      # a NUL character in the path: nothing can be there
        return False


@builtin("list_dir", 1)
def list_dir(path):
    """The names in a directory (files and directories), sorted, without "." and ".."."""
    want("list_dir", path, "str")
    try:
        return Ok(tuple(sorted(os.listdir(path))))
    except FileNotFoundError:
        return Err("no such directory: " + path)
    except NotADirectoryError:
        return Err("not a directory: " + path)
    except PermissionError:
        return Err("permission denied: " + path)
    except (OSError, ValueError):
        return Err("cannot open: " + path)
