# SPDX-License-Identifier: Apache-2.0
"""B35 pharmacy regressions across interpreted, loaded and standalone programs."""
import datetime
import fractions
import sqlite3
import unittest

import compile as cp
import derpish as dl


class CoreHolds(unittest.TestCase):
    def setUp(self):
        self.lang = dl.Language()

    def program(self, name, takes, *steps):
        key = name, "calendar"
        self.lang.programs[key] = dict(program=name, scope=key[1], takes=takes,
                                       gives="answer", says=name, about=name, source="B35")
        self.lang.steps[key] = [dict(program=name, scope=key[1], step=str(i),
                                     name=result, word=word, args=args)
                                for i, (result, word, args) in enumerate(steps, 1)]
        return key

    def test_words(self):
        h = dl.Held("bad stay date", "missing")
        other = dl.Held("bad fill", "missing")
        joined = dl.Held("bad fill; bad stay date", "missing")
        d = datetime.date(2024, 3, 1)
        cases = {
            "put together": [((h,), h), (([[1], h],), h), (([[2, 1], [2]],), [1, 2]),
                             (([[1, h], [h]],), [1, h])],
            "count": [((h,), h), (([1, h],), h), (([h, other, h],), joined), (([],), 0), (([0, False],), 2)],
            "not in": [((h, []), h), (([], h), h), (([1], [h]), h), (([h], [h]), h),
                       (([h], []), h), (([h], [other]), joined), (([2, 1, 2], [1]), [2, 2])],
            "days after": [((d, n), None) for n in (2.5, 2.0, True, False)] +
                          [((d, -1), datetime.date(2024, 2, 29)), ((d, h), h)],
            "out of": [((True, 10), None), ((1, False), None), ((False, 1), None),
                       ((1, True), None), ((1, h), h), ((2, 3), fractions.Fraction(2, 3))],
        }
        for word, examples in cases.items():
            takes = "left" if len(examples[0][0]) == 1 else "left|right"
            key = self.program("try word", takes, ("answer", word, takes))
            ns = {}
            exec(cp.to_python(self.lang, *key), ns)
            for fn in (lambda *args: dl.run(self.lang, *key, dict(zip(takes.split("|"), args))),
                       cp.load_python(self.lang, *key), ns["answer"]):
                for args, expected in examples:
                    with self.subTest(word=word, engine=fn, args=args):
                        got = fn(*args)
                        if expected is None:
                            self.assertIsInstance(got, dl.Held)
                            self.assertEqual(got.kind, "cannot judge")
                            self.assertIn(word, got.note)
                        else:
                            self.assertEqual(got, expected)

    def test_sql_list_holds(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.execute("create table fills(x any, y any) strict")
        db.execute("insert into fills values(1, 2)")
        for field in ("x", "y"):
            self.program("read " + field, "it", ("raw", "field", 'it|"' + field + '"'),
                         ("bad", "is", "raw|0"),
                         ("answer", "held when", 'bad|raw|"bad ' + field + '"'))
        for args, bad in (("covered", "x"), ("remaining", "x"), ("remaining", "y")):
            steps = [("covered", "each", "rows|read x")]
            if args == "remaining":
                steps += [("excluded", "each", "rows|read y"),
                          ("remaining", "not in", "covered|excluded")]
            key = self.program("try list", "rows", *steps, ("answer", "count", args))
            self.assertEqual(cp.run_sql_table(db, "fills", self.lang, *key)[0][0], 1)
            db.execute("update fills set " + bad + " = 0")
            value = dl.run(self.lang, *key, {"rows": [dict(x=1, y=2) | {bad: 0}]})
            self.assertIsInstance(value, dl.Held)
            self.assertEqual(cp.run_sql_table(db, "fills", self.lang, *key), [(None, value.note)])
            if args == "remaining":
                db.execute("update fills set x=0, y=0")
                self.assertEqual(cp.run_sql_table(db, "fills", self.lang, *key),
                                 [(None, "bad x; bad y")])
            db.execute("update fills set x=1, y=2")


if __name__ == "__main__":
    unittest.main()
