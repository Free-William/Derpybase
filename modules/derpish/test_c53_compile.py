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
