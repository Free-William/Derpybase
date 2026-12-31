# SPDX-License-Identifier: Apache-2.0
import csv
import datetime as dt
from pathlib import Path
import sqlite3
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE / "findings"), str(HERE / "findings/metal")]
import bits
import compile as cp
import derpish as dl
import lower
import piles


class CompileGate(unittest.TestCase):
    def setUp(self):
        self.t = t = dl.Language()
        t.programs["calc", ""] = dict(about="calc", says="test", program="calc", scope="", takes="r", gives="answer", approval="approved")
        t.steps["calc", ""] = [dict(name="answer", word="plus", args="6|1", step="1")]
        t.programs["total", ""] = dict(program="total", scope="", takes="rs", gives="sum", approval="approved")
        t.steps["total", ""] = [dict(name="items", word="each", args="rs|calc", step="1"),
                                dict(name="sum", word="add up", args="items", step="2")]

    def emit(self, target, **kw):
        t = self.t
        if target == "planes":
            return bits.Planes(t, "", bits.Block([{}]), "r").run("calc", **kw)
        if target == "pile":
            return piles.Pile(t, "total", "", **kw)
        if target == "python":
            return cp.load_python(t, "calc", "", **kw)({})
        if target == "sqlite":
            con = sqlite3.connect(":memory:")
            try:
                con.execute("CREATE TABLE raw(x)")
                con.execute("INSERT INTO raw VALUES(1)")
                return cp.run_sql_table(con, "raw", t, "calc", "", **kw)
            finally:
                con.close()
        return lower.Program(t, "calc", "", "r", **kw)

    def test_deadline_inclusive(self):
        self.t.terms["", "r"] = {"review_by": "2026-01-01"}
        for target in ("python", "sqlite", "metal", "pile", "planes"):
            with self.subTest(target=target):
                self.emit(target, review_on=dt.date(2026, 1, 1))
                with self.assertRaisesRegex((cp.ProgramGateError, NotImplementedError), "overdue"):
                    self.emit(target, review_on=dt.date(2026, 1, 2))

    def test_sandbox(self):
        self.t.programs["calc", ""]["approval"] = "proposed"
        self.emit("pile", data="sandbox")


    def test_outer_gate(self):
        self.t.programs["total", ""]["approval"] = "rejected"
        with self.assertRaisesRegex(NotImplementedError, "gate"):
            self.emit("pile")

    def test_shadow(self):
        self.t.programs["plus", ""] = dict(program="plus", scope="", takes="a|b", gives="x", approval="rejected")
        with self.assertRaisesRegex(NotImplementedError, "plus"):
            self.emit("planes")

    def test_labels(self):
        for name in ("per-member", "año", "naïve sum", "won't", "2nd total"):
            self.t.steps["calc", ""][0]["name"] = self.t.programs["calc", ""]["gives"] = name
            self.assertEqual(self.emit("python"), 7)
            self.emit("metal")

    def test_comments(self):
        import to_lang, to_sql, to_6502, to_wgsl
        self.t.steps["calc", ""][0].update(word="at least", args="r|1")
        p = self.emit("metal")
        p.steps[0]["word"] = "first/*middle*/last\nmore"
        expected = "first/ *middle* /last more"
        self.assertIn(expected, to_lang.safe_comment(p.steps[0]))
        for source in (to_sql.duckdb_sql(p), to_lang.Writer(p, "calc").source(),
                       to_lang.Writer(p, "calc", "rust").source(),
                       to_wgsl.WGSLWriter(p, "wgsl-coop32").source(), to_6502.Asm6502(p).source(1)):
            self.assertIn(expected, source)

    def test_replay(self):
        import shutil
        t = self.t
        for maker, reducer, values, want in (("group", "count each", [1, None, 1], {None: 1, 1: 2}),
                                             ("keep", "count", [1, -1, 10**12], 2)):
            t.steps["total", ""][0]["word"] = maker
            t.steps["total", ""][1]["word"] = reducer
            steps = [dict(name="x", word="field", args='r|"x"', step="1")]
            if maker == "keep":
                steps.append(dict(name="yes", word="at least", args="x|1", step="2"))
            t.steps["calc", ""] = steps
            t.programs["calc", ""]["gives"] = steps[-1]["name"]
            rows = [dict(x=x) for x in values]
            for approval in ("proposed", "approved"):
                t.programs["total", ""]["approval"] = approval
                t.terms["", "rs"] = {} if approval == "proposed" else dict(review_by="2026-01-01")
                kw = dict(data="sandbox") if approval == "proposed" else dict(review_on=dt.date(2026, 1, 1))
                p = self.emit("pile", **kw)
                with self.subTest(maker=maker, approval=approval):
                    self.assertEqual(dl.run(t, "total", "", {"rs": rows}, **kw), want)
                    self.assertEqual(piles.duck(p, [rows]), [want])
                    for lang, compiler in (("c", "clang"), ("rust", "rustc")):
                        if shutil.which(compiler):
                            self.assertEqual(piles.native(p, [rows], lang), [want])


def regression(target, rule):
    def test(self):
        t = self.t
        if rule == "review":
            t.terms["", "r"] = {"review_by": "2026-01-01"}
            reason = "review date required"
        elif rule in ("line", "delimiter"):
            name = "two\nlines" if rule == "line" else "two*/parts"
            t.steps["calc", ""][0]["name"] = t.programs["calc", ""]["gives"] = name
            reason = "step name"
        else:
            t.programs["calc", ""]["approval"] = rule
            reason = "gate"
        with self.assertRaisesRegex((cp.ProgramGateError, NotImplementedError), reason):
            self.emit(target)
    return test


with (HERE / "rows/c53-compile.csv").open() as f:
    for case, finding, target, rule in list(csv.reader(f))[1:]:
        setattr(CompileGate, "test_" + case, regression(target, rule))


if __name__ == "__main__":
    unittest.main()
