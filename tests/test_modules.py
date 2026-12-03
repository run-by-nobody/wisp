"""import "path" as name (SPEC section 9), on real files in a temporary folder."""
import os
import tempfile
import unittest

from wisp.interp import Interpreter
from wisp.values import Err, Panic, fmt


class ModulesTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)

    def write(self, name, text):
        path = os.path.join(self.dir.name, *name.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        return path

    def run_main(self, text):
        out = []

        def w_print(*args):
            out.append(" ".join(fmt(a) for a in args))

        def w_fail(reason):
            return Err(reason)

        w_print.name, w_fail.name = "print", "fail"
        main = self.write("main.wisp", text)
        Interpreter({"print": w_print, "fail": w_fail}).run(text, main)
        return out

    def test_module_is_a_map_of_let_and_fn(self):
        self.write("lib/shapes.wisp",
                   'let unit = 2\nvar counter = 0\nlet _secret = 1\nfn _helper(x) { x * unit }\n'
                   'fn area(w, h) { _helper(w) * h }\nprint("loading shapes")\n')
        out = self.run_main('import "lib/shapes" as shapes\nprint(shapes.area(2, 3), shapes.unit)\n'
                            'for k in shapes { print(k) }\n')
        self.assertEqual(out, ["loading shapes", "12 2", "area", "unit"])

    def test_runs_once_and_is_shared(self):
        self.write("a.wisp", 'print("a runs")\nlet v = 1\n')
        self.write("b.wisp", 'import "a" as a\nlet w = a.v + 1\n')
        out = self.run_main('import "a" as a\nimport "b" as b\nprint(a.v, b.w)\n')
        self.assertEqual(out, ["a runs", "1 2"])

    def test_path_is_relative_to_the_importing_file(self):
        self.write("pkg/inner.wisp", "let x = 7\n")
        self.write("pkg/outer.wisp", 'import "inner" as inner\nlet y = inner.x\n')
        self.assertEqual(self.run_main('import "pkg/outer" as o\nprint(o.y)\n'), ["7"])

    def test_cycle_panics(self):
        self.write("a.wisp", 'import "b" as b\n')
        self.write("b.wisp", 'import "a" as a\n')
        with self.assertRaises(Panic) as cm:
            self.run_main('import "a" as a\n')
        self.assertIn("cycle", str(cm.exception))

    def test_missing_module_panics(self):
        with self.assertRaises(Panic):
            self.run_main('import "nope" as nope\n')

    def test_panic_inside_a_module_names_it(self):
        self.write("bad.wisp", "let a = 1\nlet b = a / 0\n")
        with self.assertRaises(Panic) as cm:
            self.run_main('print(1)\nimport "bad" as bad\n')
        self.assertIn("in module bad: division by zero", str(cm.exception))
        self.assertEqual(cm.exception.line, 2)
        self.assertEqual(cm.exception.line.col, 11)
        self.assertEqual(os.path.basename(cm.exception.line.file), "bad.wisp")

    def test_syntax_error_and_top_level_err_in_a_module_are_panics(self):
        self.write("syn.wisp", "let = 1\n")
        self.write("failing.wisp", 'let x = fail("no config")?\n')
        for name in ("syn", "failing"):
            with self.assertRaises(Panic, msg=name):
                self.run_main('import "%s" as m\n' % name)

    def test_import_name_cannot_be_declared_twice(self):
        self.write("a.wisp", "let v = 1\n")
        with self.assertRaises(Panic):
            self.run_main('let a = 1\nimport "a" as a\n')


if __name__ == "__main__":
    unittest.main()
