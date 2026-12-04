#!/usr/bin/env python3
"""Wisp conformance runner (Python 3, standard library only).

    python conformance/run.py                 run every case, list the failures
    python conformance/run.py operators       only the areas named
    python conformance/run.py --scoreboard    also rewrite conformance/SCOREBOARD.md

Each case is cases/<area>/<name>.wisp with <name>.out (exact expected standard
output, UTF-8, LF) and an optional <name>.exit (expected exit code, default 0).
A case runs as `python -m wisp <case>` from the project root, 10 seconds at
most. An optional <name>.in is fed to the program's standard input, byte for
byte (so read_line/read_lines/read_input can be tested); with no <name>.in the
program sees an empty input, as before. When a case has <name>.err, the first line of standard error is compared
with it too (SPEC 7): it must be equal to the .err text, or start with it when
that text ends with ":" (a panic is compared up to its column, the wording after
is not conformance yet). "{dir}" in a .err stands for the full path of the
case's folder (an imported file is named by its full path); "\\" and "/" count as
the same character there, so a case passes on any system. Without .err,
standard error is not compared. The last line is always
"N of M conformance programs give the expected output" and the exit code is 0:
the number is a score, not a pass or fail.
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CASES = os.path.join(HERE, "cases")
LIMIT = 10
LABEL = "conformance programs give the expected output"


def read(path, default=None):
    if not os.path.exists(path):
        return default
    with open(path, "rb") as f:
        return f.read().decode("utf-8").replace("\r\n", "\n")


def run_case(area, name):
    base = os.path.join(CASES, area, name)
    want_out = read(base + ".out", "")
    want_exit = int((read(base + ".exit", "0") or "0").strip())
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    rel = "conformance/cases/%s/%s.wisp" % (area, name)
    stdin_kw = {"stdin": subprocess.DEVNULL}
    if os.path.exists(base + ".in"):
        with open(base + ".in", "rb") as f:
            stdin_kw = {"input": f.read()}
    try:
        p = subprocess.run([sys.executable, "-m", "wisp", rel], cwd=ROOT, env=env,
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           timeout=LIMIT, **stdin_kw)
    except subprocess.TimeoutExpired:
        return "no answer after %d seconds" % LIMIT
    got_out = p.stdout.decode("utf-8", "replace").replace("\r\n", "\n")
    err = p.stderr.decode("utf-8", "replace").strip().splitlines()
    last_err = err[-1] if err else ""
    all_err = p.stderr.decode("utf-8", "replace")
    if "Traceback (most recent call last)" in all_err or "No module named" in all_err or \
            (p.returncode not in (0, 1, 2)):
        return "the interpreter crashed (exit %d): %s" % (p.returncode, last_err)
    if p.returncode != want_exit:
        return "exit code %d, expected %d%s" % (p.returncode, want_exit,
                                                 (" (stderr: %s)" % last_err) if last_err else "")
    if got_out != want_out:
        return "output %r, expected %r" % (got_out[:200], want_out[:200])
    want_err = read(base + ".err")
    if want_err is not None:
        return compare_err(want_err, err[0] if err else "", os.path.dirname(base))
    return None


def compare_err(want, got, case_dir):
    """None when the first line of stderr is what the .err file asks, else why not."""
    want = want.strip("\n")
    if "{dir}" in want:
        want = want.replace("{dir}", os.path.realpath(case_dir))
        want, got_cmp = want.replace("\\", "/"), got.replace("\\", "/")
    else:
        got_cmp = got
    ok = got_cmp.startswith(want) if want.endswith(":") else got_cmp == want
    if ok:
        return None
    return "stderr %r, expected %s %r" % (got[:200], "a line starting with" if want.endswith(":") else "the line", want)


def main(argv):
    scoreboard = "--scoreboard" in argv
    only = [a for a in argv if not a.startswith("--")]
    areas = sorted(d for d in os.listdir(CASES) if os.path.isdir(os.path.join(CASES, d)))
    if only:
        areas = [a for a in areas if a in only]
    total = passed = 0
    by_area = []
    failures = []
    for area in areas:
        names = sorted(f[:-5] for f in os.listdir(os.path.join(CASES, area)) if f.endswith(".wisp"))
        ok = 0
        for name in names:
            why = run_case(area, name)
            if why is None:
                ok += 1
            else:
                failures.append((area, name, why))
                print("FAIL %s/%s: %s" % (area, name, why))
        by_area.append((area, ok, len(names)))
        total += len(names)
        passed += ok
    print()
    for area, ok, n in by_area:
        print("%-10s %3d of %3d" % (area, ok, n))
    if scoreboard and not only:
        write_scoreboard(by_area, failures, passed, total)
    print("%d of %d %s" % (passed, total, LABEL))
    return 0


def write_scoreboard(by_area, failures, passed, total):
    lines = ["# Wisp conformance scoreboard", "",
             "Written by `python conformance/run.py --scoreboard` from a real run. Never edited by hand.",
             "Expected outputs come from docs/SPEC.md, not from the interpreter.", "",
             "**%d of %d %s.**" % (passed, total, LABEL), "",
             "| area | passing | cases |", "|------|--------:|------:|"]
    for area, ok, n in by_area:
        lines.append("| %s | %d | %d |" % (area, ok, n))
    lines += ["", "## Failing cases", ""]
    if not failures:
        lines.append("None.")
    for area, name, why in failures:
        lines.append("- `%s/%s`: %s" % (area, name, why.replace("|", "\\|")))
    with open(os.path.join(HERE, "SCOREBOARD.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
