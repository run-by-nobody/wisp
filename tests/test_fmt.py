"""The formatter (wisp/fmt.py): layout rules, and the two promises on every program we have.

The promise "same output" is checked here statically (same tokens, same statement
ends, same comments). The real run, through the interpreter, is tests/fmt_proof.py.
"""
import os
import unittest

from wisp.fmt import FormatError, format_text, meaning_key

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def programs():
    for top in ("conformance", "examples"):
        for folder, _, names in sorted(os.walk(os.path.join(ROOT, top))):
            for name in sorted(names):
                if name.endswith(".wisp"):
                    path = os.path.join(folder, name)
                    with open(path, "r", encoding="utf-8-sig", newline="") as f:
                        yield path, f.read()


class LayoutTest(unittest.TestCase):
    def fmt(self, src, want):
        self.assertEqual(format_text(src), want)
        self.assertEqual(format_text(want), want)

    def test_spacing(self):
        self.fmt('let x=f( 1,2 )[ 0 ]?+m . name\n', 'let x = f(1, 2)[0]? + m.name\n')

    def test_unary_minus(self):
        self.fmt('print(-x - -1, - -x)\n', 'print(-x - -1, - -x)\n')

    def test_semicolon_becomes_a_line(self):
        self.fmt('print(1); print(2)\n', 'print(1)\nprint(2)\n')

    def test_one_line_block_with_one_expression_stays(self):
        self.fmt('let f = fn(x){x+1}\n', 'let f = fn(x) { x + 1 }\n')

    def test_one_line_block_with_one_statement_stays(self):
        # the tour writes them so (tk_d60cb4688c4e)
        self.fmt('if c == "b" {continue}\n', 'if c == "b" { continue }\n')
        self.fmt('for x in ys { total = total + x }\n', 'for x in ys { total = total + x }\n')
        self.fmt('if n < 1 { return err("too small") }\n', 'if n < 1 { return err("too small") }\n')
        self.fmt('let line = read_line() catch _ { break }\n', 'let line = read_line() catch _ { break }\n')
        self.fmt('match r {\n  ok(a) => { total = total + a }\n  err(_) => { reading = false }\n}\n',
                 'match r {\n  ok(a) => { total = total + a }\n  err(_) => { reading = false }\n}\n')

    def test_one_statement_block_too_wide_is_opened(self):
        src = 'if len(parts) != 2 { return err("expected two parts separated by a comma, got more") }\n'
        self.fmt(src, 'if len(parts) != 2 {\n  return err("expected two parts separated by a comma, got more")\n}\n')

    def test_too_wide_opens_the_outermost_block_first(self):
        src = 'for x in xs { for y in ys { total = total + x * y * multiplier_for_all_the_numbers } }\n'
        self.fmt(src, 'for x in xs {\n  for y in ys { total = total + x * y * multiplier_for_all_the_numbers }\n}\n')

    def test_a_trailing_comment_is_not_counted_in_the_width(self):
        src = 'let x = parts[0] |> trim() |> parse_int()?  # an err leaves parse_point here, said at length\n'
        self.fmt(src, src)
        src = 'if n < 1 { return 0 }  # a comment long enough to pass the eighty columns of the line\n'
        self.fmt(src, src)

    def test_each_pipeline_is_measured_alone(self):
        # a trailing comment once made the next statement share the key of the pipeline before it
        src = ('let x = aaaaaaaaaaaaaaaaaaaa |> bbbbbbbbbbbbbbbbbbbbbbbbb() |> ccccccccccccccccccccccccccc()  # c\n'
               'let y = p |> q()\n')
        self.fmt(src, 'let x = aaaaaaaaaaaaaaaaaaaa\n  |> bbbbbbbbbbbbbbbbbbbbbbbbb()\n'
                      '  |> ccccccccccccccccccccccccccc()  # c\nlet y = p |> q()\n')

    def test_one_line_block_with_two_statements_is_opened(self):
        self.fmt('fn() { n = n + 1; n }\n', 'fn() {\n  n = n + 1\n  n\n}\n')

    def test_block_with_two_statements_is_opened(self):
        self.fmt('fn f() { let a = 1; a }\n', 'fn f() {\n  let a = 1\n  a\n}\n')

    def test_opened_block_opens_the_blocks_around_it(self):
        self.fmt('let z = match r { ok(v) => v, err(e) => { print(e); 0 } }\n',
                 'let z = match r {\n  ok(v) => v,\n  err(e) => {\n    print(e)\n    0\n  }\n}\n')

    def test_empty_block(self):
        self.fmt('fn f() { }\n', 'fn f() {}\n')

    def test_else_and_catch_join_the_brace(self):
        self.fmt('let x = if a { 1 }\nelse { 2 }\n', 'let x = if a { 1 } else { 2 }\n')
        self.fmt('let v = f() catch e { 0 }\n', 'let v = f() catch e { 0 }\n')

    def test_short_pipeline_is_joined(self):
        self.fmt('let r = 5\n  |> inc()\n  |> double()\n', 'let r = 5 |> inc() |> double()\n')

    def test_long_pipeline_is_broken_at_every_pipe(self):
        src = 'let total = [1, 2, 3] |> map(fn(x) { x * 2 }) |> filter(fn(x) { x > 2 }) |> fold(0, add) |> str()\n'
        self.fmt(src, 'let total = [1, 2, 3]\n  |> map(fn(x) { x * 2 })\n  |> filter(fn(x) { x > 2 })\n'
                      '  |> fold(0, add)\n  |> str()\n')

    def test_brackets_follow_the_first_line_break(self):
        self.fmt('let m = {\n  a: 1, b: 2,\n}\n', 'let m = {\n  a: 1,\n  b: 2,\n}\n')
        self.fmt('let m = {a: 1,\n  b: 2}\n', 'let m = {a: 1, b: 2}\n')

    def test_comments_and_blank_lines(self):
        self.fmt('# top\n\n\n\nprint(1) # why\n   # alone\nprint(2)\n',
                 '# top\n\nprint(1)  # why\n# alone\nprint(2)\n')

    def test_keyword_as_a_name(self):
        self.fmt('print(m.in(1), {match: 1, if: 2})\n', 'print(m.in(1), {match: 1, if: 2})\n')

    def test_number_and_string_spelling_is_kept(self):
        self.fmt('print(1_000,  "a{b}\\n")\n', 'print(1_000, "a{b}\\n")\n')

    def test_text_that_does_not_lex_is_refused(self):
        for src in ('print("abc)\n', 'print("a } b")\n', 'f(1))\n', 'let x = [1, 2\n'):
            with self.assertRaises(FormatError):
                format_text(src)


class EveryProgramTest(unittest.TestCase):
    def test_meaning_key_and_twice(self):
        seen = 0
        for path, src in programs():
            try:
                out = format_text(src)
            except FormatError:
                continue        # the cases whose point is a string that does not lex
            seen += 1
            self.assertEqual(meaning_key(src), meaning_key(out), path)
            self.assertEqual(format_text(out), out, path)
        self.assertGreater(seen, 400)


if __name__ == "__main__":
    unittest.main()
