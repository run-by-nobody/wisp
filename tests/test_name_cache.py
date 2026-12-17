"""Reading a name: the evaluator keeps, on the Name node, how many scopes up the name
was found (wisp/interp.py, e_name). These programs are the ones where that number could
go stale: a name declared after the place that reads it has already run."""
import unittest

from wisp.interp import Interpreter
from wisp.values import fmt, handle_deep


def run(src):
    out = []

    def w_print(*args):
        out.append(" ".join(fmt(a) for a in args))
        for a in args:
            handle_deep(a)

    w_print.name = "print"
    from wisp import stdlib
    builtins = dict(stdlib.load())
    builtins["print"] = w_print
    Interpreter(builtins).run(src)
    return out


class NameCache(unittest.TestCase):
    def out(self, src, *lines):
        self.assertEqual(run(src), list(lines))

    def test_let_after_the_closure_ran(self):
        self.out("""
let x = 1
fn f() {
  fn get() { x }
  let a = get()
  let b = get()
  let x = 2
  [a, b, get(), get()]
}
print(f(), f())
""", "[1, 1, 2, 2] [1, 1, 2, 2]")

    def test_declaration_in_a_scope_nothing_was_opened_under(self):
        # the closure of the first call reads the top-level x and warms the cache; the second
        # call declares its own x in a scope that no block was opened under. That must still
        # invalidate the cache (tests/bounty_xiao-me.wisp: prints 1, 1, 1 before the fix).
        self.out("""
let x = 1
fn make(early) {
  let f = fn() { x }
  if early { return f }
  let x = 99
  f
}
let a = make(true)
print(a())
print(a())
let b = make(false)
print(b())
""", "1", "1", "99")

    def test_let_in_a_loop_body(self):
        self.out("""
let x = 1
var out = []
for i in [0, 1, 2] {
  fn g() { x }
  out = push(out, g())
  out = push(out, g())
  let x = 5 + i
  out = push(out, g())
}
print(out)
""", "[1, 1, 5, 1, 1, 6, 1, 1, 7]")

    def test_a_let_hides_a_library_function(self):
        self.out("""
fn size(v) { len(v) }
fn f() {
  fn inner() { len([1, 2, 3]) }
  let a = inner() + inner()
  let len = fn(v) { 100 }
  [a, inner(), size([1])]
}
print(f(), f())
""", "[6, 100, 1] [6, 100, 1]")

    def test_var_declared_late_and_assigned(self):
        self.out("""
var n = 10
fn f() {
  fn read() { n }
  let before = read() + read()
  var n = 0
  n = n + 1
  [before, read()]
}
print(f(), f(), n)
""", "[20, 1] [20, 1] 10")

    def test_match_name_hides_an_outer_one(self):
        self.out("""
let v = 7
fn f(q) {
  let k = fn() { v }
  [k(), k(), match q { v => v + k() }]
}
print(f(1), f(2))
""", "[7, 7, 8] [7, 7, 9]")

    def test_recursion_reads_each_call_own_names(self):
        self.out("""
let d = 0
fn down(n) {
  fn here() { d }
  let seen = here()
  let d = n
  if n == 0 { [seen, here()] } else { push(down(n - 1), here()) }
}
print(down(3))
""", "[0, 0, 1, 2, 3]")


if __name__ == "__main__":
    unittest.main()
