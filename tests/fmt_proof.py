#!/usr/bin/env python3
"""The formatter proof, from a real run (task tk_c52048fc61ef).

    python tests/fmt_proof.py [--tmp FOLDER] [--list]

Copies the project twice to a temporary folder, formats every .wisp file of one
copy (conformance/ and examples/; nothing in the project itself is touched), then
runs every conformance case and every example twice with `python -m wisp`: the
original, and the formatted copy. A program counts when standard output and the
exit code are the same both times. Programs the formatter refuses (text that
does not lex) are run unformatted and counted: the tool leaves them alone.

Also printed, not counted: how many programs have a different first line on
standard error (a message that names a line and a column moves with the layout),
and how the formatted copy scores under conformance/run.py.
The last line is "N of M programs print the same after fmt", exit code 0.
"""
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from wisp.fmt import FormatError, format_text  # noqa: E402

LIMIT = 20
LABEL = "programs print the same after fmt"


def wisp_files(root):
    found = []
    for top in ("conformance", "examples"):
        for folder, _, names in sorted(os.walk(os.path.join(root, top))):
            for name in sorted(names):
                if name.endswith(".wisp"):
                    found.append(os.path.relpath(os.path.join(folder, name), root).replace("\\", "/"))
    return found


def run(root, rel):
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    try:
        p = subprocess.run([sys.executable, "-m", "wisp", rel], cwd=root, env=env,
                           stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, timeout=LIMIT)
    except subprocess.TimeoutExpired:
        return ("timeout", b"", "")
    err = p.stderr.decode("utf-8", "replace").strip().splitlines()
    return (p.returncode, p.stdout.replace(b"\r\n", b"\n"), err[0] if err else "")


def main(argv):
    tmp_parent = argv[argv.index("--tmp") + 1] if "--tmp" in argv else None
    tmp = tempfile.mkdtemp(prefix="wispfmt", dir=tmp_parent)
    skip = shutil.ignore_patterns(".git", "__pycache__", ".rbn*")
    plain = os.path.join(tmp, "plain", "project")    # the originals (examples write files: not in the project)
    copy = os.path.join(tmp, "formatted", "project")
    shutil.copytree(ROOT, plain, ignore=skip)
    shutil.copytree(ROOT, copy, ignore=skip)
    files = wisp_files(ROOT)
    changed = refused = 0
    for rel in files:
        path = os.path.join(copy, rel)
        with open(path, "r", encoding="utf-8-sig", newline="") as f:
            src = f.read()
        try:
            out = format_text(src)
        except FormatError:
            refused += 1
            continue
        if out != src:
            changed += 1
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(out)
    # a program is a conformance case or an example that has an expected output
    programs = [r for r in files if os.path.exists(os.path.join(ROOT, r[:-5] + ".out"))]
    with ThreadPoolExecutor(max_workers=6) as pool:
        before = list(pool.map(lambda r: run(plain, r), programs))
        after = list(pool.map(lambda r: run(copy, r), programs))
    same = moved = 0
    for rel, a, b in zip(programs, before, after):
        if a[:2] == b[:2] and a[0] != "timeout":
            same += 1
            if a[2].replace(plain, "").replace("\\", "/") != b[2].replace(copy, "").replace("\\", "/"):
                moved += 1
                if "--list" in argv:
                    print("stderr moved %s: %r -> %r" % (rel, a[2][-70:], b[2][-70:]))
        else:
            print("DIFFERENT %s: exit %s -> %s, output %r -> %r" % (rel, a[0], b[0], a[1][:120], b[1][:120]))
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    score = subprocess.run([sys.executable, os.path.join("conformance", "run.py")], cwd=copy, env=env,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT).stdout.decode("utf-8", "replace")
    shutil.rmtree(tmp, ignore_errors=True)
    print("%d .wisp files: %d rewritten by fmt in the copy, %d already in the layout, %d refused (do not lex)"
          % (len(files), changed, len(files) - changed - refused, refused))
    print("%d programs keep stdout and exit code but name another line or column on stderr" % moved)
    print("formatted copy under conformance/run.py: " + (score.strip().splitlines() or ["no answer"])[-1])
    print("%d of %d %s" % (same, len(programs), LABEL))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
