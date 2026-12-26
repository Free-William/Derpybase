"""B35 pharmacy regressions. Exercise exports as well as live entry points."""
import datetime
import sqlite3
import unittest

import compile as compiler
import derpish as dl

DUE = datetime.date(2026, 3, 31)
LATE = DUE + datetime.timedelta(days=1)
SCOPE = "rx/child"
ROW = {"formulary": 30}


class ReviewGate(unittest.TestCase):
    def setUp(self):
        self.t = dl.Language()
        self.add("supply", "fill", "whole number field", 'fill|"formulary"')
        self.add("batch", "fills", "each", "fills|supply")
        self.add("direct", "record", "supply", "record")
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.execute("create table rx(formulary)")
        self.db.execute("insert into rx values (30)")

    def add(self, name, takes, word, args):
        key = (name, "rx")
        self.t.programs[key] = dict(program=name, scope="rx", takes=takes, gives="answer",
                                    says="number", about=name, approval="approved")
        self.t.steps[key] = [dict(program=name, scope="rx", step="1", name="answer", word=word, args=args)]

    def deadline(self, name, date=str(DUE), scope="rx"):
        self.t.terms[scope, name] = dict(term=name, scope=scope, means=name, review_by=date)

    def refused(self, note, name="supply", **options):
        args = self.t, name, SCOPE
        for fn, params, error in (
            (compiler.load_python, args, ValueError), (compiler.to_python, args, ValueError),
            (compiler.to_sql, (*args, "rx"), compiler.NoSQL),
            (compiler.load_sql, (self.db, *args, "rx"), compiler.NoSQL),
            (compiler.run_sql_table, (self.db, "rx", *args), compiler.NoSQL),
            (compiler.run_sql_rows, (*args, [ROW]), compiler.NoSQL),
        ):
            with self.subTest(engine=fn.__name__, name=name), self.assertRaisesRegex(error, note):
                fn(*params, **options)

    def test_approvals(self):
        for state in ("proposed", "rejected"):
            self.t.programs["supply", "rx"]["approval"] = state
            for name in ("supply", "direct", "batch"):
                self.refused(state, name)
        self.t.programs["supply", "rx"]["approval"] = "unstated"
        self.refused("unstated", data="approved")

    def test_sql_lowerers(self):
        self.t.programs["supply", "rx"]["approval"] = "rejected"
        for lower, name in ((compiler._to_row_sql, "supply"), (compiler._to_table_sql, "batch")):
            with self.subTest(name=name), self.assertRaisesRegex(compiler.NoSQL, "rejected"):
                lower(self.t, name, SCOPE, "rx")

    def test_gate_rows_control_exports(self):
        args = self.t, "supply", SCOPE
        self.t.programs["supply", "rx"]["approval"] = "proposed"
        self.assertEqual(compiler.load_python(*args, data="sandbox")(ROW), 30)
        self.assertEqual(compiler.run_sql_rows(*args, [ROW], data="sandbox")[0][0], 30)
        self.t.program_gate.pop(("proposed", "sandbox"))
        self.refused("no row in program-gate", data="sandbox")

    def test_input_deadline(self):
        self.deadline("fill")
        self.deadline("fill", "", SCOPE)
        self.refused("fill: review date required")
        self.refused("fill: review overdue", review_on=LATE)
        self.refused("fill: review date required", review_on=datetime.datetime(2026, 3, 1))
        self.deadline("fill", "2026-02-29", SCOPE)
        self.refused("invalid review_by", review_on=DUE)

    def test_helper(self):
        self.deadline("fill")
        self.deadline("fill", "", SCOPE)
        for day in (None, LATE):
            for name, inputs in (("direct", {"record": ROW}), ("batch", {"fills": [ROW]})):
                result = dl.run(self.t, name, SCOPE, inputs, review_on=day)
                self.assertIsInstance(result, dl.Waits)
                self.assertIn("fill:", result.note)
        self.refused("fill:", "batch", review_on=LATE)
        self.deadline("fill", str(LATE), SCOPE)
        self.assertEqual(dl.run(self.t, "batch", SCOPE, {"fills": [ROW]}, review_on=LATE), [30])

    def test_field(self):
        self.deadline("formulary")
        for word in ("field", "whole number field"):
            self.add("supply", "fill", word, 'fill|"formulary"')
            result = dl.run(self.t, "batch", SCOPE, {"fills": [ROW]}, review_on=LATE)
            self.assertIsInstance(result, dl.Waits)
            self.assertIn("formulary: review overdue", result.note)
            self.refused("formulary: review date required")
            self.refused("formulary: review overdue", review_on=LATE)

    def test_runtime_choice(self):
        self.add("choose", "ways|row", "try each", "ways|row|judge")
        self.add("judge", "number", "plus", "number|1")
        self.deadline("formulary")
        fn = compiler.load_python(self.t, "choose", SCOPE, review_on=LATE)
        self.assertEqual(fn(["judge"], 1)["judge"]["result"], 2)
        with self.assertRaisesRegex(ValueError, "formulary: review overdue"):
            fn(["supply"], ROW)
        self.t.programs["supply", "rx"]["approval"] = "rejected"
        fn = compiler.load_python(self.t, "choose", SCOPE, review_on=DUE)
        with self.assertRaisesRegex(ValueError, "rejected"):
            fn(["supply"], ROW)

    def test_runtime_field(self):
        self.add("read", "row|key", "field", "row|key")
        self.deadline("formulary")
        args = self.t, "read", SCOPE
        self.assertIsInstance(dl.run(*args, {"row": ROW, "key": "formulary"}, review_on=LATE), dl.Waits)
        with self.assertRaisesRegex(ValueError, "formulary: review overdue"):
            compiler.to_python(*args, review_on=LATE)
        self.assertEqual(compiler.load_python(*args, review_on=DUE)(ROW, "formulary"), 30)

    def test_inclusive(self):
        self.deadline("fill")
        self.deadline("formulary")
        args = self.t, "supply", SCOPE
        options = dict(data="approved", review_on=DUE)
        ns = {}
        exec(compiler.to_python(*args, **options), ns)
        self.assertEqual(ns["answer"](ROW), 30)
        self.assertEqual(compiler.load_python(*args, **options)(ROW), 30)
        self.assertEqual(compiler.run_sql_table(self.db, "rx", *args, **options)[0][0], 30)
        self.assertEqual(compiler.run_sql_rows(*args, [ROW], **options)[0][0], 30)


if __name__ == "__main__":
    unittest.main()
