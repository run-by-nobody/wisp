"""The REPL (SPEC 10, and SPEC 7 item 7: what the prompt shows is handled)."""
import io
import os
import subprocess
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from wisp import parser, repl  # noqa: E402,F401  (parser: compiled before a test captures stderr)


def session(*lines):
    """Run the REPL on these lines; return (stdout, stderr, exit code)."""
    feed = iter(lines)
    out, err = io.StringIO(), io.StringIO()

    def read(prompt):
        return next(feed, None)

    import contextlib
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = repl.run(read, out, err, banner=False)
    return out.getvalue(), err.getvalue(), code


class Values(unittest.TestCase):
    def test_expression_value_is_shown_quoted(self):
        out, err, code = session('1 + 2', '"hi"', '[1, "a", true]', '{"k": 1.5}')
        self.assertEqual(out, '3\n"hi"\n[1, "a", true]\n{"k": 1.5}\n')
        self.assertEqual((err, code), ("", 0))

    def test_nothing_shows_nothing(self):
        out, err, code = session('print("hi")', 'nothing')
        self.assertEqual(out, "hi\n")
        self.assertEqual(code, 0)

    def test_statements_show_nothing(self):
        out, _, _ = session('let x = 4', 'var y = 1', 'y = 2', 'fn f() { 1 }')
        self.assertEqual(out, "")

    def test_functions_show_their_name(self):
        out, _, _ = session('fn twice(n) { n * 2 }', 'twice', 'fn(n) { n }')
        self.assertEqual(out, "<fn twice>\n<fn>\n")


class Bindings(unittest.TestCase):
    def test_names_stay_between_entries(self):
        out, _, _ = session('let xs = [1, 2, 3]', 'fn sq(n) { n * n }', 'xs |> map(sq) |> sum()')
        self.assertEqual(out, "14\n")

    def test_a_name_can_be_declared_again(self):
        out, err, _ = session('let x = 5', 'let f = fn() { x }', 'let x = x + 1', 'x', 'f()')
        self.assertEqual((out, err), ("6\n5\n", ""))   # the closure keeps the x it saw

    def test_var_assigned_from_a_later_entry(self):
        out, _, _ = session('var n = 0', 'for i in range(0, 4) { n = n + i }', 'n')
        self.assertEqual(out, "6\n")

    def test_import_is_relative_to_the_current_directory(self):
        import tempfile
        here = os.getcwd()
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "tools.wisp"), "w", encoding="utf-8") as f:
                f.write("fn twice(n) { n * 2 }\n")
            os.chdir(d)
            try:
                out, err, _ = session('import "tools" as t', 't.twice(21)')
            finally:
                os.chdir(here)
        self.assertEqual((out, err), ("42\n", ""))


class Continuation(unittest.TestCase):
    def test_open_block_reads_more_lines(self):
        out, err, _ = session('fn sq(n) {', '  n * n', '}', 'sq(9)')
        self.assertEqual((out, err), ("81\n", ""))

    def test_open_bracket_and_trailing_operator(self):
        out, _, _ = session('[1,', ' 2]', 'let t = 1 +', '  2', 't')
        self.assertEqual(out, "[1, 2]\n3\n")

    def test_open_match(self):
        out, _, _ = session('match parse_int("7") {', '  ok(n) => n + 1', '  err(e) => 0', '}')
        self.assertEqual(out, "8\n")

    def test_needs_more(self):
        s = repl.Session(io.StringIO(), io.StringIO())
        for text in ('fn f() {', 'print(1', 'let x = 1 +', 'if a {\n} else', 'x |>', '[1, 2'):
            self.assertTrue(s.needs_more(text), text)
        for text in ('1 + 2', 'let = 3', '"abc', ')', 'print(1))'):
            self.assertFalse(s.needs_more(text), text)

    def test_real_syntax_error_is_shown_and_the_session_goes_on(self):
        out, err, code = session('let = 3', '1')
        self.assertTrue(err.startswith("syntax error: <repl>:1:5: "), err)
        self.assertEqual((out, code), ("1\n", 0))


class Failures(unittest.TestCase):
    def test_panic_does_not_end_the_session(self):
        out, err, code = session('let a = 2', '1 / 0', 'a')
        self.assertEqual(out, "2\n")
        self.assertTrue(err.startswith("panic: <repl>:2:3: division by zero\n  2 | 1 / 0\n"), err)
        self.assertEqual(code, 0)

    def test_panic_in_a_function_points_at_its_entry(self):
        _, err, _ = session('fn bad(n) {', '  n / 0', '}', 'let x = 1', 'bad(3)')
        self.assertTrue(err.startswith("panic: <repl>:2:5: division by zero\n  2 |   n / 0\n"), err)

    def test_question_mark_at_the_prompt(self):
        out, err, code = session('parse_int("x")?', '2')
        self.assertEqual(err, "error: not an integer: x\n")
        self.assertEqual((out, code), ("2\n", 0))

    def test_a_result_at_the_prompt_is_shown_not_a_panic(self):
        out, err, code = session('parse_int("x")', '[parse_int("1"), parse_int("y")]')
        self.assertEqual(out, 'err("not an integer: x")\n[ok(1), err("not an integer: y")]\n')
        self.assertEqual((err, code), ("", 0))

    def test_inside_a_function_the_drop_rule_is_unchanged(self):
        _, err, _ = session('fn f() {', '  parse_int("x")', '  1', '}', 'f()')
        self.assertTrue(err.startswith("panic: <repl>:2:3: unhandled result"), err)


class DropRule(unittest.TestCase):
    def test_bound_result_is_fine_until_shown(self):
        out, err, code = session('let r = parse_int("12x")', 'r')
        self.assertEqual(out, 'err("not an integer: 12x")\n')
        self.assertEqual((err, code), ("", 0))

    def test_overwritten_var_loses_its_result_at_once(self):
        out, err, code = session('var v = parse_int("a")', 'v = 3', 'v')
        self.assertTrue(err.startswith(
            "panic: <repl>:1:9: unhandled result: no name can reach it any more\n"), err)
        self.assertIn('the result is err("not an integer: a"), returned by parse_int()', err)
        self.assertEqual((out, code), ("3\n", 0))

    def test_reported_once(self):
        _, err, _ = session('var v = parse_int("a")', 'v = 3', '1', '2')
        self.assertEqual(err.count("unhandled result"), 1)

    def test_session_end_with_a_held_result(self):
        out, err, code = session('let keep = parse_int("q")')
        self.assertTrue(err.startswith(
            "panic: <repl>:1:12: unhandled result: the session ended and keep still holds it"), err)
        self.assertEqual(code, 2)

    def test_session_end_after_handling(self):
        _, err, code = session('let keep = parse_int("q")', 'keep catch e { 0 }')
        self.assertEqual((err, code), ("", 0))


class CommandLine(unittest.TestCase):
    def test_piped_program_without_file_still_runs_as_a_program(self):
        root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
        p = subprocess.run([sys.executable, "-m", "wisp"], input='print(1 + 1)\n',
                           capture_output=True, text=True, cwd=root)
        self.assertEqual((p.stdout, p.returncode), ("2\n", 0))
        self.assertNotIn("wisp>", p.stdout)


if __name__ == "__main__":
    unittest.main()
