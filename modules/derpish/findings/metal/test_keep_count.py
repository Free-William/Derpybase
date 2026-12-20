# SPDX-License-Identifier: Apache-2.0
"""A lane can hold a predicate that the interpreter answers."""
import shutil
import unittest
from functools import partial
from unittest.mock import patch

import piles


def tally(word, operand):
    language = piles.dl.Language()
    scope = "metal/fuzz"
    for program, takes, steps in [
        ("passes", "row", [("x", "field", 'row|"x"'), ("v", word, "x|" + operand),
                           ("ok", "at least", "v|0")]),
        ("tally", "rows", [("kept", "keep", "rows|passes"), ("n", "count", "kept")]),
    ]:
        key = program, scope
        language.programs[key] = dict(program=program, scope=scope, takes=takes,
                                      gives=steps[-1][0], says=program, about="count", source="C53")
        language.steps[key] = [
            dict(program=program, scope=scope, step=str(i), name=name, word=op, args=args)
            for i, (name, op, args) in enumerate(steps, 1)
        ]
    return piles.Pile(language, "tally", scope)


class KeepCount(unittest.TestCase):
    def check_counts(self, target):
        edge = 2**31 - 1
        batches = [[{"x": x} for x in xs] for xs in
                   ([edge], [edge-1], [1], [2], [-2], [None], [], [2, edge, None, -2], [2]*64+[edge])]
        for op, arg in [("plus", "1"), ("divided by", "2"), ("plus", "0")]:
            with self.subTest(target=target, op=op, arg=arg):
                prog = tally(op, arg)
                want = [piles.interpreter(prog.inner.T, prog.program, prog.scope, b) for b in batches]
                with patch.object(piles, "interpreter", wraps=piles.interpreter) as fallback:
                    actual = piles.duck(prog, batches) if target == "duckdb" else piles.native(prog, batches, target)
                self.assertEqual(actual, want)
                for call in fallback.call_args_list:
                    self.assertTrue(call.args[-1])
                    self.assertFalse(any(row["x"] in (2, -2) for row in call.args[-1]))

    @unittest.skipUnless(shutil.which("clang") or shutil.which("gcc"), "needs C compiler")
    def test_c(self):
        compiler = shutil.which("clang") or shutil.which("gcc")
        with patch.object(piles.metal, "build", partial(piles.metal.build, cc=compiler)):
            self.check_counts("c")

    @unittest.skipUnless(shutil.which("rustc"), "needs rustc")
    def test_rust(self):
        self.check_counts("rust")

    def test_duckdb(self):
        try:
            import duckdb  # noqa: F401
        except ImportError:
            self.skipTest("needs duckdb")
        self.check_counts("duckdb")


if __name__ == "__main__":
    unittest.main()
