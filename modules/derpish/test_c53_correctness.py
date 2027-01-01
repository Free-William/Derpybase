# SPDX-License-Identifier: Apache-2.0
import csv
import datetime as dt
from pathlib import Path
import shutil
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE / "findings"), str(HERE / "findings/metal")]
import bits
import compile as cp
import derpish as dl
import lower
import piles
import to_sql


class Correctness(unittest.TestCase):
    def setUp(self):
        self.t = dl.Language()

    def install(self, steps, name="calc", takes="r"):
        key = name, ""
        self.t.programs[key] = dict(program=name, scope="", takes=takes, gives=steps[-1][0], approval="approved")
        self.t.steps[key] = [dict(name=n, word=w, args=a, step=str(i)) for i, (n, w, a) in enumerate(steps, 1)]

    def pile(self, kind, rows, expected):
        self.install([("items", kind, "rs|calc"), ("answer", "add up" if kind == "each" else "count each", "items")],
                     "total", "rs")
        for backend in ("duckdb", "c", "rust"):
            with self.subTest(backend=backend):
                if backend != "duckdb" and not shutil.which("clang" if backend == "c" else "rustc"):
                    self.skipTest("no compiler for " + backend)
                p = piles.Pile(self.t, "total", "")
                try:
                    out = piles.duck(p, [rows]) if backend == "duckdb" else piles.native(p, [rows], backend)
                except NotImplementedError as exc:
                    if expected != "held" or "sums" not in str(exc):
                        raise
                else:
                    self.assertEqual(out, [expected])
                    if kind == "group":
                        self.assertEqual(list(out[0]), list(expected))

    def scenario(self, rule):
        day = dt.date(2024, 1, 1)
        field = ("a", "field", 'r|"a"')
        other = ("b", "field", 'r|"b"')
        if rule.startswith("sum"):
            self.install([field, other, ("p", "at least", "0|1"), ("v", "either", "p|a|b")])
            vals = {"sum_text": ["x", "y"], "sum_day": [day, day], "sum_lazy": [5, 7]}[rule]
            a = dl.Held("unused", "missing") if rule == "sum_lazy" else None
            self.pile("each", [dict(a=a, b=x) for x in vals], 12 if rule == "sum_lazy" else "held")
        elif rule.startswith("group"):
            self.install([field])
            x = {"group_text": "a", "group_int": 1, "group_day": day}[rule]
            self.pile("group", [dict(a=x), dict(a=None), dict(a=x)], {None: 1, x: 2})
        elif rule.startswith("ending"):
            self.install([field, ("v", "ending of", "a")])
            v = {"ending_float": 12.34, "ending_blob": b"a.csv", "ending_int": 12345, "ending_null": None}[rule]
            self.assertIsInstance(dl.ending_of(v), dl.Held)
            self.assertEqual(dl.ending_of("a.CSV"), "csv")
            result = cp.run_sql_rows(self.t, "calc", "", [{"a": v}])
            self.assertIsNone(result[0][0])
            self.assertIn("file name must be text", result[0][1])
        elif rule in ("plus", "times", "smaller of", "larger of"):
            self.install([field, other, ("v", rule, "a|b")])
            rows = [dict(a="ab", b="cd" if rule == "plus" else 3), dict(a=2, b=3)]
            _, values, known = bits.Planes(self.t, "", bits.Block(rows), "r").run("calc")
            self.assertEqual((known, values[1]), (2, {"plus": 5, "times": 6, "smaller of": 2, "larger of": 3}[rule]))
        else:
            import duckdb
            if rule == "constant":
                self.install([("v", "plus", "2|3")])
                rows, want = [{}, {}], [(True, False, 5)] * 2
            else:
                self.install([field, other, ("wk", "week of", "a"), ("v", "is", "wk|b")])
                rows, want = [dict(a=day, b=day)], [(True, True, None)]
            p = lower.Program(self.t, "calc", "", "r")
            with duckdb.connect() as con:
                con.register("t", p.frame(rows))
                self.assertEqual(con.execute(to_sql.duckdb_sql(p)).fetchall(), want)


with (HERE / "rows/c53-correctness.csv").open() as f:
    for case, finding, rule in list(csv.reader(f))[1:]:
        setattr(Correctness, "test_" + case, lambda self, r=rule: self.scenario(r))


if __name__ == "__main__":
    unittest.main()
