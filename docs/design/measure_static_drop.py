"""Run the static check and the real interpreter on every conformance case and example; compare.
Run from the project root: python docs/design/measure_static_drop.py [-v]"""
import glob
import os
import subprocess
import sys
import time

sys.path.insert(0, os.getcwd())
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import static_drop as S  # noqa: E402
from wisp.lexer import WispSyntaxError  # noqa: E402

prelude = S.prelude_result_names(os.path.join("docs", "STDLIB.md"))
files = sorted(glob.glob("conformance/cases/*/*.wisp")) + sorted(glob.glob("examples/*.wisp"))

rows = []
t_static = 0.0
for path in files:
    t0 = time.perf_counter()
    try:
        found = S.check_file(path, prelude)
    except WispSyntaxError:
        found = None
    t_static += time.perf_counter() - t0
    p = subprocess.run([sys.executable, "-m", "wisp", path], capture_output=True, text=True,
                       timeout=20, cwd=os.getcwd(), stdin=subprocess.DEVNULL)
    first = (p.stderr.splitlines() or [""])[0]
    rows.append((path, found, p.returncode, first))

syntax = [r for r in rows if r[1] is None]
rt_drop = [r for r in rows if r[1] is not None and "unhandled result" in r[3]]
flag = [r for r in rows if r[1]]
caught = [r for r in rt_drop if r[1]]
missed = [r for r in rt_drop if not r[1]]
extra = [r for r in flag if "unhandled result" not in r[3]]

print("programs:", len(rows), "(syntax errors, not checked:", len(syntax), ")")
print("runtime 'unhandled result' panics:", len(rt_drop))
print("  also found before running:", len(caught))
print("  missed by the static check:", len(missed))
print("flagged by the static check but no drop panic at run time:", len(extra))
print("static check time, all programs: %.3f s" % t_static)
print()
print("== flagged without a run-time drop panic")
for path, found, code, first in extra:
    print(path, "exit", code, "|", first[:90])
    for f in found:
        print("    ", f)
print("== missed")
for path, found, code, first in missed:
    print(path, "|", first[:100])
if "-v" in sys.argv:
    print("== caught")
    for path, found, code, first in caught:
        print(path, found[0], "|", first[:80])

import re as _re
same = 0
for path, found, code, first in caught:
    m = _re.search(r":(\d+):(\d+): unhandled", first)
    if m and (int(m.group(1)), int(m.group(2))) == found[0][:2]:
        same += 1
print("caught with the same line:column as the run-time panic:", same, "of", len(caught))
ok_runs = [r for r in rows if r[1] is not None and r[2] == 0]
print("programs that run to exit 0:", len(ok_runs), "flagged among them:", sum(1 for r in ok_runs if r[1]))
