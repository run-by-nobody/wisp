#!/usr/bin/env python3
"""Run every example program and compare it with its expected output.

    python examples/run.py            from the project root (or anywhere)

For each examples/<name>.wisp, and each <name>.wisp in a folder under examples/
(examples/cookbook/ holds the recipes of docs/COOKBOOK.md):
  <name>.out    exact expected standard output (UTF-8, LF), required
  <name>.in     optional: given as standard input (otherwise stdin is empty)
  <name>.args   optional: one command-line argument per line
  <name>.exit   optional: expected exit code, default 0

Each example runs as `python -m wisp <abs path> [args]` with the working
directory set to a fresh empty temporary folder, so an example that writes
files cannot leave anything behind or depend on an earlier run. 10 seconds at
most. The last line is "N of M examples give the expected output"; the exit
code is 1 when one of them does not, so a push that breaks an example is red.
"""
import glob
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def read(path, default=None):
    if not os.path.exists(path):
        return default
    with open(path, "r", encoding="utf-8", newline="") as f:
        return f.read()


def run_one(wisp):
    base = wisp[:-len(".wisp")]
    want_out = read(base + ".out")
    if want_out is None:
        return "no .out file"
    want_exit = int((read(base + ".exit", "0")).strip() or "0")
    args = [a for a in read(base + ".args", "").split("\n") if a]
    stdin = read(base + ".in", "")
    env = dict(os.environ, PYTHONPATH=ROOT + os.pathsep + os.environ.get("PYTHONPATH", ""),
               PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    with tempfile.TemporaryDirectory() as work:
        try:
            p = subprocess.run([sys.executable, "-m", "wisp", wisp] + args, cwd=work, env=env,
                               input=stdin.encode("utf-8"), stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE, timeout=10)
        except subprocess.TimeoutExpired:
            return "timed out after 10 s"
    out = p.stdout.decode("utf-8", "replace").replace("\r\n", "\n")
    if p.returncode != want_exit:
        err = p.stderr.decode("utf-8", "replace").strip().splitlines()
        return "exit code %d, expected %d%s" % (p.returncode, want_exit, (": " + err[0]) if err else "")
    if out != want_out:
        a, b = out.split("\n"), want_out.split("\n")
        for i, (x, y) in enumerate(zip(a, b), 1):
            if x != y:
                return "line %d: got %r, expected %r" % (i, x, y)
        return "got %d lines, expected %d" % (len(a), len(b))
    return None


def main():
    progs = sorted(glob.glob(os.path.join(HERE, "*.wisp")))
    progs += sorted(glob.glob(os.path.join(HERE, "*", "*.wisp")))
    good = 0
    for wisp in progs:
        why = run_one(wisp)
        if why is None:
            good += 1
        else:
            print("FAIL %s: %s" % (os.path.relpath(wisp, HERE).replace(os.sep, "/"), why))
    print("%d of %d examples give the expected output" % (good, len(progs)))
    return 0 if good == len(progs) else 1


if __name__ == "__main__":
    sys.exit(main())
