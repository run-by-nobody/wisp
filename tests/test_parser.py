import unittest

from wisp.lexer import WispSyntaxError
from wisp.parser import parse


def expr(src):
    """The dump of a single expression statement."""
    stmts = parse(src)
    assert len(stmts) == 1, stmts
    return stmts[0].dump()[1]


def L(v):
    return ["Lit", v]


def N(name):
    return ["Name", name]


class PrecedenceTest(unittest.TestCase):
    def test_arithmetic(self):
        self.assertEqual(expr("1 + 2 * 3"), ["Binary", "+", L(1), ["Binary", "*", L(2), L(3)]])
        self.assertEqual(expr("1 - 2 - 3"), ["Binary", "-", ["Binary", "-", L(1), L(2)], L(3)])

    def test_unary_binds_tighter_than_times(self):
        self.assertEqual(expr("-a * b"), ["Binary", "*", ["Neg", N("a")], N("b")])

    def test_not_and_or(self):
        self.assertEqual(expr("not a == b and c or d"),
                         ["Logic", "or", ["Logic", "and", ["Not", ["Binary", "==", N("a"), N("b")]], N("c")], N("d")])

    def test_comparisons_do_not_chain(self):
        with self.assertRaises(WispSyntaxError):
            parse("a < b < c")

    def test_postfix(self):
        self.assertEqual(expr("a.b[0](1)?"),
                         ["Try", ["Call", ["Index", ["Field", N("a"), "b"], L(0)], [L(1)]]])

    def test_keyword_as_field_and_key(self):
        self.assertEqual(expr("m.ok"), ["Field", N("m"), "ok"])
        self.assertEqual(expr("({match: 1})"), ["Paren", ["MapLit", [[L("match"), L(1)]]]])


class PipeTest(unittest.TestCase):
    def test_pipe_into_call(self):
        self.assertEqual(expr("x |> f(a)"), ["Call", N("f"), [N("x"), N("a")]])

    def test_pipe_into_name(self):
        self.assertEqual(expr("x |> f"), ["Call", N("f"), [N("x")]])

    def test_pipe_chain_is_left_assoc(self):
        self.assertEqual(expr("x |> f |> g(1)"), ["Call", N("g"), [["Call", N("f"), [N("x")]], L(1)]])

    def test_question_applies_to_piped_call(self):
        want = ["Try", ["Call", N("f"), [N("x")]]]
        self.assertEqual(expr("x |> f()?"), want)
        self.assertEqual(expr("x |> f?"), want)

    def test_parenthesised_target_is_called(self):
        self.assertEqual(expr("x |> (f(a))"), ["Call", ["Paren", ["Call", N("f"), [N("a")]]], [N("x")]])

    def test_pipe_lower_than_or(self):
        self.assertEqual(expr("a or b |> f"), ["Call", N("f"), [["Logic", "or", N("a"), N("b")]]])

    def test_pipe_on_next_line(self):
        self.assertEqual(expr("x\n  |> f"), ["Call", N("f"), [N("x")]])

    def test_catch_lower_than_pipe(self):
        self.assertEqual(expr("x |> f catch e { 0 }")[0], "Catch")


class LiteralTest(unittest.TestCase):
    def test_list_and_trailing_comma(self):
        self.assertEqual(expr("[1, 2,]"), ["ListLit", [L(1), L(2)]])

    def test_map_brace_at_statement_start(self):
        self.assertEqual(expr('{a: 1, "b c": 2, [k]: 3,}'),
                         ["MapLit", [[L("a"), L(1)], [["Str", ["b c"]], L(2)], [N("k"), L(3)]]])

    def test_newlines_inside_brackets(self):
        self.assertEqual(expr("[\n1\n,\n2\n]"), ["ListLit", [L(1), L(2)]])
        self.assertEqual(expr("f(\n1\n+ 2\n)"), ["Call", N("f"), [["Binary", "+", L(1), L(2)]]])
        self.assertEqual(expr("{\na: 1\n}"), ["MapLit", [[L("a"), L(1)]]])

    def test_block_inside_parens_keeps_newlines(self):
        tree = expr("f(fn(x) {\n let y = x\n y\n})")
        self.assertEqual(tree[2][0][0], "Lambda")
        self.assertEqual(len(tree[2][0][2]), 2)

    def test_interpolation(self):
        self.assertEqual(expr('"a{x + 1}b"'), ["Str", ["a", ["Binary", "+", N("x"), L(1)], "b"]])

    def test_call_paren_must_be_on_same_line(self):
        self.assertEqual(len(parse("f\n(1)")), 2)


class StatementTest(unittest.TestCase):
    def test_let_var_assign(self):
        self.assertEqual([s.dump() for s in parse("let x = 1\nvar y = 2; y = 3\nlet _ = x")],
                         [["Let", "x", L(1)], ["Var", "y", L(2)], ["Assign", "y", L(3)], ["Let", None, N("x")]])

    def test_fn_decl_and_lambda(self):
        decl, lam = parse("fn add(a, b,) { a + b }\nlet f = fn(_, x) { x }")
        self.assertEqual(decl.dump()[:3], ["FnDecl", "add", ["a", "b"]])
        self.assertEqual(lam.dump()[2][:2], ["Lambda", [None, "x"]])

    def test_if_else_chain_with_newlines(self):
        tree = expr("if a { 1 }\nelse if b { 2 }\nelse { 3 }")
        self.assertEqual(tree[0], "If")
        self.assertEqual(tree[3][0], "If")
        self.assertEqual(tree[3][3], [["ExprStmt", L(3)]])

    def test_if_without_else_then_statement(self):
        self.assertEqual(len(parse("if a { 1 }\nb")), 2)

    def test_catch_after_newline_and_brace(self):
        self.assertEqual(expr("if a { f() } else { g() }\ncatch e { 0 }")[0], "Catch")

    def test_for_forms(self):
        a, b = parse("for x in xs { }\nfor i, _ in xs { continue }")
        self.assertEqual(a.dump()[1:3], ["x", False])
        self.assertEqual(b.dump()[1:3], ["i", None])

    def test_match_arms_and_patterns(self):
        tree = expr('match v {\n ok([a, ..rest]) => a\n err("x") => { 1 }, -1 => 2\n _ => ({a: 1}) }')
        arms = tree[2]
        self.assertEqual(len(arms), 4)
        self.assertEqual(arms[0][0], ["POk", ["PList", [["PBind", "a"]], "rest"]])
        self.assertEqual(arms[1][0], ["PErr", ["PLit", "x"]])
        self.assertTrue(arms[1][2])
        self.assertEqual(arms[2][0], ["PLit", -1])
        self.assertEqual(arms[3][0], ["PWild"])

    def test_string_pattern_braces(self):
        tree = expr('match v { "a\{x\}b" => 1 }')
        self.assertEqual(tree[2][0][0], ["PLit", "a{x}b"])
        with self.assertRaises(WispSyntaxError):
            parse('match v { "a{x}b" => 1 }')

    def test_import_parses(self):
        self.assertEqual(parse('import "lib/a" as a')[0].dump(), ["Import", "lib/a", "a", None])


class SyntaxErrorTest(unittest.TestCase):
    def bad(self, src, line=None):
        with self.assertRaises(WispSyntaxError, msg=src) as cm:
            parse(src)
        if line is not None:
            self.assertEqual(cm.exception.line, line)

    def test_errors_carry_the_line(self):
        self.bad("let x = 1\nlet = 2", 2)
        self.bad("a b", 1)
        self.bad("let x = \n\n )", 3)

    def test_return_break_continue_placement(self):
        self.bad("return 1")
        self.bad("break")
        self.bad("while true { fn f() { break } }")
        parse("fn f() { while true { break }\n return 1 }")
        parse("for x in xs { if x { continue } }")

    def test_misc(self):
        for src in ("_", "let x = _", "fn f(a, a) { }", "{a 1}", "match x { 1 => }", "1 +", "x = ", "f(,)",
                    "if a { 1 } else", "let a.b = 1", "m.1", "print(1"):
            self.bad(src)


if __name__ == "__main__":
    unittest.main()
