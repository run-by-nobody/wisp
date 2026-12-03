"""docs/TOUR.md says every program it shows is run: this test runs them.

Each numbered section holds one program followed by "prints" and its output.
The program is saved as tour.wisp in an empty temporary folder, next to the
files the section tells the reader to save ("Save this as `name`:"), and run
with the real command line, python -m wisp tour.wisp. Standard output must be
exactly the block shown; where the section says the program stops, the exit
code and standard error must be the ones shown too. Otherwise the exit code
must be 0 and standard error empty. When the section says to run it as
`python -m wisp tour.wisp < name`, that saved file is the standard input (otherwise
it is empty). The formatter example is run the same way.

Run alone, the last line is the count: "N of M tour programs print what the tour says".
"""
import os
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOC = os.path.join(ROOT, "docs", "TOUR.md")

SECTION = re.compile(r"^## (\d+)\. .*?(?=^## )", re.M | re.S)
FED = re.compile(r"`python -m wisp tour\.wisp < ([\w.]+)`")
SAVED = re.compile(r"Save this as `([\w.]+)`:\n\n```\n(.*?)\n```", re.S)
PROGRAM = re.compile(
    r"```\n((?:(?!```).)*?)\n```\n\nprints\n\n```\n(.*?)\n?```"
    r"(?:\n\nand then stops with exit code (\d) and this on standard error:\n\n```\n(.*?)\n```)?",
    re.S)
FORMATTED = re.compile(r"```\n((?:(?!```).)*?)\n```\n\n`python -m wisp fmt` gives back\n\n```\n(.*?)\n```", re.S)


def read_doc():
    with open(DOC, "r", encoding="utf-8", newline="") as f:
        return f.read()


def wisp(args, folder, fed=""):
    env = dict(os.environ, PYTHONPATH=ROOT, PYTHONIOENCODING="utf-8")
    p = subprocess.run([sys.executable, "-m", "wisp"] + args, cwd=folder, env=env,
                       input=fed.encode("utf-8"), capture_output=True, timeout=60)
    text = lambda b: b.decode("utf-8").replace("\r\n", "\n")
    return p.returncode, text(p.stdout), text(p.stderr)


def save(folder, name, text):
    with open(os.path.join(folder, name), "w", encoding="utf-8", newline="") as f:
        f.write(text + "\n")


def programs():
    """[(number, {file: text}, file fed as input or None, program, stdout, exit code, stderr)] in the order of the page."""
    found = []
    for m in SECTION.finditer(read_doc()):
        section = m.group(0)
        p = PROGRAM.search(section)
        if p is None:
            found.append((int(m.group(1)), {}, None, None, None, None, None))
            continue
        code, out, exit_code, err = p.groups()
        fed = FED.search(section)
        found.append((int(m.group(1)), dict(SAVED.findall(section)), fed.group(1) if fed else None, code,
                      out + "\n" if out else "", int(exit_code or 0), err + "\n" if err else ""))
    return found


def check(program):
    """None when the program does what the page says, else a sentence saying what differs."""
    number, files, fed, code, out, exit_code, err = program
    if code is None:
        return "section %d has no program followed by 'prints'" % number
    with tempfile.TemporaryDirectory() as folder:
        for name, text in files.items():
            save(folder, name, text)
        save(folder, "tour.wisp", code)
        got = wisp(["tour.wisp"], folder, (files[fed] + chr(10)) if fed else "")
    for what, g, w in zip(("exit code", "standard output", "standard error"), got, (exit_code, out, err)):
        if g != w:
            return "program %d, %s: the page says %r, the run gives %r" % (number, what, w, g)
    return None


class TourDocTest(unittest.TestCase):
    def test_the_title_counts_the_programs(self):
        numbers = [p[0] for p in programs()]
        self.assertEqual(numbers, list(range(1, len(numbers) + 1)))
        words = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten",
                 "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen",
                 "eighteen", "nineteen", "twenty"]
        self.assertIn("in %s programs" % words[len(numbers)], read_doc().split("\n", 1)[0])

    def test_every_program_does_what_the_page_says(self):
        for program in programs():
            with self.subTest(program=program[0]):
                self.assertIsNone(check(program))

    def test_every_program_is_in_the_formatters_layout(self):
        # Decision dc_048c19770e10: the tour follows fmt, so a reader who runs
        # python -m wisp fmt on a program of the page sees no change.
        sys.path.insert(0, ROOT)
        from wisp.fmt import format_text
        for number, files, _, code, _, _, _ in programs():
            texts = [("tour.wisp", code)] + [(n, t) for n, t in files.items() if n.endswith(".wisp")]
            for name, text in texts:
                with self.subTest(program=number, file=name):
                    self.assertEqual(format_text(text + "\n"), text + "\n")

    def test_the_formatter_example(self):
        examples = FORMATTED.findall(read_doc())
        self.assertEqual(len(examples), 1)
        before, after = examples[0]
        with tempfile.TemporaryDirectory() as folder:
            save(folder, "tour.wisp", before)
            self.assertEqual(wisp(["fmt", "tour.wisp"], folder), (0, after + "\n", ""))
            self.assertEqual(wisp(["fmt", "--check", "tour.wisp"], folder)[0], 1)
            save(folder, "tour.wisp", after)
            self.assertEqual(wisp(["fmt", "--check", "tour.wisp"], folder)[0], 0)


if __name__ == "__main__":
    all_of_them = programs()
    wrong = [w for w in map(check, all_of_them) if w]
    for w in wrong:
        print(w)
    print("%d of %d tour programs print what the tour says" % (len(all_of_them) - len(wrong), len(all_of_them)))
