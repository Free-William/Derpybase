# SPDX-License-Identifier: Apache-2.0
"""C55-N2 through N6 and C53-N1/N2 against synthetic rows."""
import unittest

import compile as cp
import derpish as dl
from test_b35_lower_trunc import bits, lower, eval_lowered_metal


class Parity(unittest.TestCase):
    def setUp(self):
        self.t = dl.Language()
        for col in ("a", "b"):
            self.add("read " + col, [self.field(col)])
        for col, mode in (("ticket", "as written"), ("code", "trim")):
            self.t.context["", col + " id"] = dict(kind="text", value=mode, scope="", key=col + " id")

    def field(self, col):
        return col, "field", 'row|"' + col + '"'

    def add(self, name, steps, takes="row"):
        self.t.programs[name, ""] = dict(program=name, scope="", takes=takes, gives=steps[-1][0],
                                         about=name, says=name, approval="approved")
        self.t.steps[name, ""] = [dict(program=name, scope="", name=n, word=w, args=a, step=str(i))
                                  for i, (n, w, a) in enumerate(steps, 1)]

    def sql(self, steps, rows, takes="row"):
        self.add("probe", steps, takes)
        return cp.run_sql_rows(self.t, "probe", "", rows)

    def test_calendar(self):
        rows = [dict(a="2026-05", b=i) for i in (1, 0)]
        got = self.sql([self.field("a"), self.field("b"), ("flag", "at least", "b|1"),
                        ("d", "day of month", "a|flag")], rows)
        self.assertEqual(got, [(None, dl.day_of_month(r["a"], bool(r["b"])).note) for r in rows])

    def test_ending(self):
        steps = [self.field("a"), ("ext", "ending of", "a"), ("ok", "is", 'ext|"txt"')]
        self.add("text file", steps)
        rows = [dict(a=s) for s in ("a.txt", "b\x01.txt", "c.txt")]
        self.add("extension", steps[:2])
        self.assertEqual(self.sql([("items", "each", "rows|extension"), ("v", "first of", "items")],
                                  rows, "rows"), [("txt", None)])
        self.assertEqual(self.sql(steps + [("no", "is", "1|0"), ("v", "both", "no|ok")],
                                  rows[1:2]), [(0, None)])
        self.assertEqual(self.sql([("n", "count where", "rows|text file")], rows, "rows"),
                         [(None, "control character in file name")])  # a held row test holds the answer (gap Q10, 12-31; was: counts as no, PR 493)
        self.assertEqual(self.sql([("n", "count where", "rows|text file")], [dict(a="a.É")], "rows"),
                         [(None, "needs Unicode case folding")])

    def test_difference(self):
        self.add("flag", [self.field("a"), ("yes", "at least", "a|1")])
        for reader in ("read a", "flag"):
            got = self.sql([("xs", "each", "rows|" + reader), ("ys", "each", "rows|read b"),
                            ("z", "not in", "xs|ys")], [dict(a=1, b=1.0), dict(a=0, b=3.0)], "rows")
            self.assertEqual(got, [(0, None)])

    def test_dynamic(self):
        self.add("dynamic", [("v", "field", "row|col")], "row|col")
        fn = cp.load_python(self.t, "dynamic", "")
        self.assertIsInstance(fn(dict(ticket=" A "), "ticket"), dl.Held)
        self.assertEqual(fn(dict(code=" A "), "code"), "A")
        self.assertEqual(fn(dict(raw=" A "), "raw"), " A ")

    def test_mixed(self):
        for word in ("divided by", "is before", "earlier of", "later of"):
            with self.subTest(word=word):
                for result in self.sql([self.field("a"), self.field("b"), ("z", word, "a|b")],
                                          [dict(a=10, b="abc"), dict(a="10", b=2)]):
                    self.assertIsNone(result[0])
                    if word == "divided by":
                        self.assertTrue(result[1])
        for word in ("smallest of", "largest of", "in order of"):
            with self.subTest(word=word):
                steps = ([("xs", "in order of", "rows|read a"), ("z", "each", "xs|read a")]
                         if word == "in order of" else [("xs", "each", "rows|read a"), ("z", word, "xs")])
                got = self.sql(steps, [dict(a=1), dict(a="a")], "rows")
                self.assertEqual(got, [(None, "incomparable list values")])
                self.assertEqual(self.sql(steps, [dict(a=2), dict(a=1.5)], "rows")[0][0],
                                 2 if word == "largest of" else 1.5)

    def test_missing_division(self):
        steps = [self.field("a"), self.field("b"), ("z", "divided by", "a|b")]
        for bad in ("abc", b"x"):
            self.assertEqual(self.sql(steps, [dict(a=None, b=bad), dict(a=bad, b=None)]),
                             [(None, None), (None, None)])

    def test_key_order(self):
        steps = [("xs", "each", "rows|read a"), ("z", "without repeats", "xs")]
        rows = [dict(a=v) for v in [b"x", "a", 1, None, 1]]
        expected = [None, 1, "a", b"x"]
        self.assertEqual(self.sql(steps, rows, "rows"), [(v, None) for v in expected])
        self.assertEqual(dl.run(self.t, "probe", "", dict(rows=rows)), expected)
        self.assertEqual(cp.load_python(self.t, "probe", "")(rows), expected)

    def test_missing_order_keys(self):
        steps = [("xs", "in order of", "rows|read a"), ("z", "each", "xs|read a")]
        for values in ([1, None, 0], [None, None]):
            with self.subTest(values=values):
                rows = [dict(a=v) for v in values]
                self.assertEqual(self.sql(steps, rows, "rows"), [(None, "incomparable list values")])
                with self.assertRaises(TypeError):
                    dl.run(self.t, "probe", "", dict(rows=rows))
                with self.assertRaises(TypeError):
                    cp.load_python(self.t, "probe", "")(rows)
        self.assertEqual(self.sql(steps, [dict(a=None)], "rows"), [(None, None)])

    def lanes(self, steps, rows, expected):
        self.add("probe", steps)
        prog = lower.Program(self.t, "probe", "", "row")
        self.assertEqual(eval_lowered_metal(prog, rows), expected)
        kind, yes, known = bits.Planes(self.t, "", bits.Block(rows), "row").run("probe")
        self.assertEqual(kind, "bits")
        self.assertEqual([bool(yes >> i & 1) if known >> i & 1 else "held" for i in range(len(rows))], expected)

    def test_identity(self):
        for col, padded in (("ticket", "held"), ("code", True)):
            self.lanes([self.field(col), ("ok", "is", col + '|"A"')],
                       [{col: s} for s in ("A", " A ", "A\u200b")], [True, padded, "held"])

    def test_is_empty(self):
        # C53 (antigravity-derpy 12-31): Planes raised NameError (no blank kernel) and WGSL refused is empty.
        texts = ["", " ", "\t", "\n", "x", None, " ", "​", " a "]
        want = [dl.is_empty(s) for s in texts]
        self.assertEqual(want, [True, True, True, True, False, True, True, False, False])
        self.lanes([self.field("a"), ("s", "is empty", "a")], [dict(a=s) for s in texts], want)
        for v in (0, 1, True, 2.5):
            with self.subTest(v=v):
                kind, yes, known = bits.Planes(self.t, "", bits.Block([dict(a=v), dict(a="")]), "row").run("probe")
                self.assertIsInstance(dl.is_empty(v), dl.Held)
                self.assertEqual((known & 1, known >> 1 & 1, yes >> 1 & 1), (0, 1, 1))
        import to_wgsl
        prog = lower.Program(self.t, "probe", "", "row")
        for variant in to_wgsl.VARIANTS:
            with self.subTest(variant=variant):
                self.assertIn("<= (1i)", to_wgsl.WGSLWriter(prog, variant).source())

    def test_condition(self):
        for word, args in (("held when", 'a|b|"bad"'), ("either", "a|b|b")):
            self.add("probe", [self.field("a"), self.field("b"), ("v", word, args)])
            with self.assertRaises(NotImplementedError):
                lower.Program(self.t, "probe", "", "row")
            with self.assertRaises(NotImplementedError):
                bits.Planes(self.t, "", bits.Block([dict(a=5, b=2)]), "row").run("probe")

    def test_missing(self):
        self.lanes([self.field("a"), self.field("b"), ("flag", "at least", "a|1"),
                    ("v", "held when", 'flag|b|"bad"'), ("ok", "is", "v|b")],
                   [dict(a=i, b=None) for i in (0, 1)], [True, "held"])
