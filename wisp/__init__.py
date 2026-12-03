"""Wisp: the reference interpreter. `python -m wisp file.wisp [args...]`."""

__version__ = "0.1"


def run(source, args=()):
    """Run a Wisp program given as text. Output goes to sys.stdout / sys.stderr.

    Returns the exit code of SPEC section 7: 0 normal end, 1 unhandled err at
    the top level, 2 panic or syntax error.
    """
    from wisp.cli import run_source
    return run_source(source, list(args))
