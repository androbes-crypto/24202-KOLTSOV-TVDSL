import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from funnyc import ROOT, compile_ir, ir, check_project
from funnyc.driver import compile_file, run
from funny.project import tokenize, parse_project
from ir.cfg import build_cfg, back_edges

FILES = {f.stem: f for f in HERE.rglob("*.funny")}
CASES = (HERE / "cases.txt").read_text().splitlines()
ERRORS = (HERE / "errors.txt").read_text().splitlines()


class T0(unittest.TestCase):
    def test_imports(self):
        for i, name in enumerate(("funnylex", "funny", "sema", "ir"), 1):
            self.assertTrue(Path(sys.modules[name].__file__).is_relative_to(ROOT / "vendor" / f"hw{i}"))

    def test_tokens(self):
        tokens, errors = tokenize("// текст\nx → y and true")
        self.assertFalse(errors)
        self.assertEqual([(t.kind, t.line, t.col) for t in tokens],
                         [("IDENT", 2, 1), ("IMPLIES", 2, 3), ("IDENT", 2, 5),
                          ("AND", 2, 7), ("KW_TRUE", 2, 11), ("EOF", 2, 15)])

    def test_ast(self):
        def shape(n):
            return [n.op, shape(n.left), shape(n.right)] if n.kind == "Binary" else n.value
        ast, d = parse_project(FILES["good_basic"].read_text())
        self.assertFalse(d)
        self.assertEqual(shape(ast.functions[0].body.stmts[0].value), ["+", 1, ["*", 2, 3]])
        ast, d = parse_project(FILES["good_array_update_sugar"].read_text())
        self.assertFalse(d)
        n = ast.functions[0].body.stmts[1].value
        self.assertEqual((n.kind, n.array.name, n.index.value, n.value.value), ("Update", "b", 0, 42))

    def test_types(self):
        tree, errors, _ = check_project("f(a:int[]) returns r:int { b=a; i=0; r=b[i]; }")
        self.assertFalse(errors)
        self.assertEqual([p.type for p in tree.functions[0].locals], ["int[]", "int"])

    def test_associativity(self):
        ast, d = parse_project("f() returns r:int { if (false -> true -> false) r=9-3-1; }")
        self.assertFalse(d)
        stmt = ast.functions[0].body.stmts[0]
        self.assertEqual(stmt.cond.right.op, "->")
        self.assertEqual(stmt.then.value.left.op, "-")

    def test_syntax(self):
        for code in ("r=01;", "r=2@3;", "r=2147483648;", "r=(1;", "r=;", "r=3", "f();"):
            with self.subTest(code=code):
                self.assertTrue(parse_project("f() returns r:int {" + code + "}")[1])


class T1(unittest.TestCase):
    def test_diagnostics(self):
        for case in ERRORS:
            name, pos, message = case.split(" ", 2)
            with self.subTest(name=name), tempfile.TemporaryDirectory() as out:
                with self.assertRaises(ir.CompileError) as caught:
                    compile_file(FILES[name], out)
                d = caught.exception.diagnostics[0]
                self.assertEqual(f"{d.line}:{d.col}", pos)
                self.assertIn(message, d.message)
                self.assertFalse(list(Path(out).iterdir()))

    def test_rejections(self):
        for code in ("f(a) returns r:int {r=1;}", "f() returns r:int {x=true;}",
                     "f() returns r:int {x,y=1;}", "f() returns r:int,b:int[] {}",
                     "f() returns r:int {x,y=f();}", "f() returns r:int {r=f(1);}",
                     "f(a:int[]) returns r:int {x=1; x=a;}", "f() returns r:int uses x {}",
                     "f(a:int) returns r:int { assert forall(a:int | a>0); }",
                     "f() requires r>0 returns r:int {r=1;}", "f() returns r:int {r=z;}"):
            with self.subTest(code=code), self.assertRaises(ir.CompileError):
                compile_ir(code)

    def test_ir(self):
        funcs = {f.name: (f, g) for f, g, _ in compile_ir(FILES["demo"].read_text())}
        before, after = funcs["folded"]
        self.assertGreater(len(before.body), len(after.body))
        self.assertEqual([str(i) for i in after.body], ["return 16"])
        self.assertIn("1 / x", funcs["deaddiv"][1].text())
        blocks = build_cfg(funcs["countdown"][1].body)
        self.assertTrue(back_edges(blocks))

    def test_prototype(self):
        with tempfile.TemporaryDirectory() as out:
            for name, func, args, expected in (("good_basic", "main", [], "7"),
                                                ("good_if_basic", "abs", ["-3"], "3"),
                                                ("good_while_basic", "sum", ["4"], "6")):
                result = run(compile_file(FILES[name], out), func, args)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.strip(), expected)


class Final(unittest.TestCase):
    def test_inventory(self):
        self.assertEqual(set(FILES), {s.split()[0] for s in ERRORS + CASES})

    def test_abi(self):
        with tempfile.TemporaryDirectory() as out:
            target = compile_file(FILES["demo"], out)
            self.assertEqual(target.read_bytes()[:4].hex(), "cafebabe")
            text = subprocess.check_output(["javap", "-c", "-s", "-cp", out, "demo"], text=True)
            for s in ("public final class demo", "public static int[] divmod(int, int)",
                      "(II)[I", "(LImmutableIntArray;)[I", "ImmutableIntArray.with", "invokestatic"):
                self.assertIn(s, text)

    def test_jvm(self):
        for opt in (True, False):
            with tempfile.TemporaryDirectory() as out:
                compiled = {}
                for line in CASES:
                    call, expected = line.split(" => ")
                    name, func, *args = call.split()
                    with self.subTest(call=call, optimize=opt):
                        if name not in compiled:
                            compiled[name] = compile_file(FILES[name], out, opt)
                        result = run(compiled[name], func, args)
                        self.assertEqual(result.returncode, 0, result.stderr)
                        self.assertEqual(result.stdout.strip(), expected)


if __name__ == "__main__":
    unittest.main()
