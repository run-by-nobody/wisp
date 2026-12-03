"""Unit tests of the standard library 0.2 modules (json, time, files, text tables).

They call the builtins directly, without the interpreter, as team/INTERFACE.md
allows: a Wisp value is a plain Python value.
"""
import os
import tempfile
import unittest

from wisp.stdlib import load
from wisp.values import Ok, Err, Panic, wisp_eq

B = load()


def call(name, *args):
    return B[name](*args)


class JsonTest(unittest.TestCase):
    def ok(self, text, want):
        r = call("parse_json", text)
        self.assertIsInstance(r, Ok, text)
        self.assertTrue(wisp_eq(r.value, want), (text, r.value))
        r.handled = True

    def bad(self, text, reason):
        r = call("parse_json", text)
        self.assertIsInstance(r, Err, text)
        self.assertEqual(r.value, reason)
        r.handled = True

    def test_values(self):
        self.ok("null", None)
        self.ok(" true ", True)
        self.ok("false", False)
        self.ok("0", 0)
        self.ok("-12", -12)
        self.ok("123456789012345678901234567890", 123456789012345678901234567890)
        self.ok("2.5", 2.5)
        self.ok("1e3", 1000.0)
        self.ok("-0.5E-1", -0.05)
        self.ok('"a\\nb\\u00e9\\ud83d\\ude00"', "a\nb\u00e9\U0001F600")
        self.ok("[]", ())
        self.ok("{}", {})
        self.ok('{"b": 1, "a": [1, {"c": null}]}', {"b": 1, "a": (1, {"c": None})})

    def test_int_and_float_stay_apart(self):
        r = call("parse_json", "[1, 1.0]")
        self.assertIs(type(r.value[0]), int)
        self.assertIs(type(r.value[1]), float)
        r.handled = True

    def test_keys_keep_their_order(self):
        r = call("parse_json", '{"z": 1, "a": 2, "m": 3}')
        self.assertEqual(list(r.value), ["z", "a", "m"])
        r.handled = True

    def test_reasons(self):
        self.bad("", "json: line 1, column 1: unexpected end of input")
        self.bad("   ", "json: line 1, column 4: unexpected end of input")
        self.bad("[1, 2,]", "json: line 1, column 7: unexpected character ']'")
        self.bad("[1,\n  x]", "json: line 2, column 3: unexpected character 'x'")
        self.bad("{'a': 1}", "json: line 1, column 2: unexpected character \"'\"")
        self.bad('{"a" 1}', "json: line 1, column 6: unexpected character '1'")
        self.bad('{"a": 1, "a": 2}', 'json: line 1, column 10: duplicate key "a"')
        self.bad("1 2", "json: line 1, column 3: text after the value")
        self.bad("01", "json: line 1, column 2: text after the value")
        self.bad("-", "json: line 1, column 2: unexpected end of input")
        self.bad("1.", "json: line 1, column 3: unexpected end of input")
        self.bad('"abc', "json: line 1, column 5: unexpected end of input")
        self.bad('"a\\qb"', "json: line 1, column 3: bad escape \\q")
        self.bad('"\\u12"', "json: line 1, column 2: bad escape \\u12\"")
        self.bad('"\\ud83d"', "json: line 1, column 2: lone surrogate \\ud83d")
        self.bad('"a\tb"', "json: line 1, column 3: control character U+0009 in a string")
        self.bad("1e999", "json: line 1, column 1: number out of range: 1e999")
        self.bad("nul", "json: line 1, column 1: unexpected character 'n'")
        self.bad("[" * 201 + "]" * 201, "json: line 1, column 201: nested more than 200 deep")
        self.ok("[" * 200 + "]" * 200, eval("(" * 199 + "()" + ",)" * 199))

    def test_to_json(self):
        self.assertEqual(call("to_json", {"a": (1, 2.0, "x\"\n"), "b": None, "c": True}),
                         '{"a":[1,2.0,"x\\"\\n"],"b":null,"c":true}')
        self.assertEqual(call("to_json", ()), "[]")
        self.assertEqual(call("to_json", {"a": (1,), "e": {}}, 2),
                         '{\n  "a": [\n    1\n  ],\n  "e": {}\n}')
        self.assertEqual(call("to_json", "\x01"), '"\\u0001"')

    def test_to_json_refuses_what_json_cannot_hold(self):
        for v, msg in ((float("nan"), "to_json: JSON has no nan"),
                       (float("-inf"), "to_json: JSON has no -inf"),
                       ({1: 2}, "to_json: a JSON key must be a str, not int 1"),
                       ((len,), "to_json: JSON has no fn")):
            with self.assertRaises(Panic) as c:
                call("to_json", v)
            self.assertEqual(str(c.exception), msg)
        r = Ok(1)
        r.handled = True
        with self.assertRaises(Panic):
            call("to_json", r)
        with self.assertRaises(Panic):
            call("to_json", 1, -1)

    def test_round_trip(self):
        v = {"a": (1, 2.5, -0.0, "é\n\"", None, True), "b": {"c": ()}, "big": 10 ** 30}
        for indent in (0, 2):
            r = call("parse_json", call("to_json", v, indent))
            self.assertTrue(wisp_eq(r.value, v))
            r.handled = True


class TimeTest(unittest.TestCase):
    def test_duration(self):
        cases = [(0, "0us"), (0.00084, "840us"), (0.0125, "12.5ms"), (3.2, "3.20s"),
                 (59.99, "59.99s"), (60, "1m 00s"), (125.9, "2m 05s"), (3725, "1h 02m 05s"),
                 (90000, "25h 00m 00s")]
        for s, text in cases:
            self.assertEqual(call("duration", s), text, s)
        for bad in (-1, float("nan"), float("inf"), "1"):
            with self.assertRaises(Panic):
                call("duration", bad)

    def test_date(self):
        self.assertEqual(call("date", 0), "1970-01-01T00:00:00Z")
        self.assertEqual(call("date", 1795598213.9), "2026-11-25T09:16:53Z")
        self.assertEqual(call("date", -1), "1969-12-31T23:59:59Z")
        with self.assertRaises(Panic):
            call("date", 10 ** 12)

    def test_clocks(self):
        self.assertIsInstance(call("now"), float)
        a = call("clock")
        b = call("clock")
        self.assertGreaterEqual(b, a)


class FilesTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.d = self.dir.name

    def p(self, *parts):
        return os.path.join(self.d, *parts)

    def test_append_makes_then_adds(self):
        path = self.p("log.txt")
        self.assertFalse(call("exists", path))
        for line in ("one\n", "two\n"):
            r = call("append_file", path, line)
            self.assertIsInstance(r, Ok)
            r.handled = True
        r = call("read_file", path)
        self.assertEqual(r.value, "one\ntwo\n")
        r.handled = True
        self.assertTrue(call("exists", path))
        self.assertTrue(call("exists", self.d))

    def test_append_reasons(self):
        r = call("append_file", self.p("no", "x.txt"), "a")
        self.assertEqual(r.value, "no such file: " + self.p("no", "x.txt"))
        r.handled = True

    def test_list_dir(self):
        for name in ("b.txt", "a.txt", "Z.txt"):
            open(self.p(name), "w").close()
        os.mkdir(self.p("sub"))
        r = call("list_dir", self.d)
        self.assertEqual(r.value, ("Z.txt", "a.txt", "b.txt", "sub"))
        r.handled = True
        r = call("list_dir", self.p("nope"))
        self.assertEqual(r.value, "no such directory: " + self.p("nope"))
        r.handled = True
        r = call("list_dir", self.p("a.txt"))
        self.assertEqual(r.value, "not a directory: " + self.p("a.txt"))
        r.handled = True

    def test_exists_never_fails(self):
        self.assertFalse(call("exists", "a\x00b"))
        with self.assertRaises(Panic):
            call("exists", 1)


class TextTest(unittest.TestCase):
    def test_thousands(self):
        for n, text in ((0, "0"), (999, "999"), (1000, "1,000"), (-1234567, "-1,234,567")):
            self.assertEqual(call("thousands", n), text)
        with self.assertRaises(Panic):
            call("thousands", 1.5)

    def test_table(self):
        rows = (("item", "qty"), ("pen", 3), ("notebook", 12), ("x", True))
        self.assertEqual(call("table", rows), "item      qty\npen          3\nnotebook    12\nx         true")
        self.assertEqual(call("table", ()), "")
        self.assertEqual(call("table", (("a", (1, "b")),)), 'a  [1, "b"]')

    def test_table_align(self):
        rows = (("item", "total"), ("pen", "2,400.00"), ("desk", "249.99"))
        self.assertEqual(call("table", rows, "lr"), "item     total\npen   2,400.00\ndesk    249.99")
        for bad in ("l", "lrr", "lc"):
            with self.assertRaises(Panic):
                call("table", rows, bad)

    def test_table_refuses_ragged_rows(self):
        with self.assertRaises(Panic) as c:
            call("table", (("a", "b"), ("c",)))
        self.assertEqual(str(c.exception), "table: row 2 has 1 cells, row 1 has 2")
        with self.assertRaises(Panic):
            call("table", ("ab",))


if __name__ == "__main__":
    unittest.main()


class CsvLineTest(unittest.TestCase):
    def cells(self, line, *sep):
        r = call("parse_csv_line", line, *sep)
        r.handled = True
        self.assertIsInstance(r, Ok, line)
        return r.value

    def reason(self, line):
        r = call("parse_csv_line", line)
        r.handled = True
        self.assertIsInstance(r, Err, line)
        return r.value

    def test_cells(self):
        self.assertEqual(self.cells('"Smith, J",12.50'), ("Smith, J", "12.50"))
        self.assertEqual(self.cells('a,,c,'), ("a", "", "c", ""))
        self.assertEqual(self.cells(''), ("",))
        self.assertEqual(self.cells('""'), ("",))
        self.assertEqual(self.cells(',"x"'), ("", "x"))
        self.assertEqual(self.cells('"say ""hi""",x'), ('say "hi"', "x"))
        self.assertEqual(self.cells('5" screen,2'), ('5" screen', "2"))
        self.assertEqual(self.cells(' a , b '), (" a ", " b "))
        self.assertEqual(self.cells('a;"b;c"', ";"), ("a", "b;c"))
        self.assertEqual(self.cells('a\tb', "\t"), ("a", "b"))

    def test_reasons(self):
        self.assertEqual(self.reason('"open,1'), "csv: column 1: unclosed quote")
        self.assertEqual(self.reason('x,"a""'), "csv: column 3: unclosed quote")
        self.assertEqual(self.reason('"a"b,1'), "csv: column 4: text after a closing quote")

    def test_bad_separator_is_a_bug(self):
        for sep in ("", ";;", '"', "\n"):
            with self.assertRaises(Panic):
                call("parse_csv_line", "a", sep)
        with self.assertRaises(Panic):
            call("parse_csv_line", 3)


class LettersTest(unittest.TestCase):
    def test_letters(self):
        for s in ("a", "é", "ß", "ж", "中", "é", "café"):
            self.assertIs(call("is_letter", s), True, s)
        for s in ("", "2", " ", "-", "a b", "ab1"):
            self.assertIs(call("is_letter", s), False, s)

    def test_digits(self):
        for s in ("0", "2026", "٣"):
            self.assertIs(call("is_digit", s), True, s)
        for s in ("", "-1", "1.5", "²", "a"):
            self.assertIs(call("is_digit", s), False, s)

    def test_wrong_type_is_a_bug(self):
        with self.assertRaises(Panic):
            call("is_letter", 1)


class InputTest(unittest.TestCase):
    """Piped input, through the real command line: bytes in, UTF-8 on every machine."""

    def run_wisp(self, code, data):
        import subprocess, sys
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "p.wisp")
            with open(path, "w", encoding="utf-8") as f:
                f.write(code)
            p = subprocess.run([sys.executable, "-m", "wisp", path], input=data,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                               cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        return p.returncode, p.stdout.decode("utf-8")

    def test_read_line_is_utf8(self):
        self.assertEqual(self.run_wisp("print(read_line())", "café\n".encode("utf-8")),
                         (0, 'ok("café")\n'))

    def test_not_utf8(self):
        code = "print(read_line())\nprint(read_input())\nprint(read_lines())"
        self.assertEqual(self.run_wisp(code, b"\xff\n\xff"),
                         (0, 'err("input is not utf-8 text")\nerr("input is not utf-8 text")\nok([])\n'))

    def test_lines_then_rest(self):
        code = "print(read_line())\nprint(read_lines())\nprint(read_input())\nprint(read_line())"
        self.assertEqual(self.run_wisp(code, b"one\r\ntwo\n\nthree"),
                         (0, 'ok("one")\nok(["two", "", "three"])\nok("")\nerr("end of input")\n'))

    def test_read_input_keeps_the_final_line_end(self):
        self.assertEqual(self.run_wisp("print(read_input())", b"a\r\nb\n"), (0, 'ok("a\\nb\\n")\n'))

    def test_for_over_read_lines_at_top_level(self):
        code = "for line in read_lines()? { print(line) }"
        self.assertEqual(self.run_wisp(code, b"x\ny\n"), (0, "x\ny\n"))
        self.assertEqual(self.run_wisp(code, b"\xfe"), (1, ""))
