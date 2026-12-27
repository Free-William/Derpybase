# SPDX-License-Identifier: Apache-2.0
"""SQLite for rounded up/down to nearest (handoff 2026-12-26, codex B35 print shop): whole numbers answer exactly
as the interpreter does; booleans, bad steps, reals and 64-bit overflow hold with a reason."""
import os
import random
import sqlite3
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))
import compile as cp
import derpish as dl
from test_counted_totals import paths

WORDS = ("rounded up to nearest", "rounded down to nearest")
MAX = 2**63 - 1


def program(lang, word, steps=None):
    key = "round probe", "tables"
    lang.programs[key] = dict(program=key[0], scope=key[1], takes="row", gives="answer",
                              says="probe {1}", about="test", source="B35")
    body = [("x", "field", 'row|"x"'), ("n", "field", 'row|"n"')] + (steps or [("answer", word, "x|n")])
    lang.steps[key] = [dict(program=key[0], scope=key[1], step=str(i), name=nm, word=w, args=a)
                       for i, (nm, w, a) in enumerate(body, 1)]
    return key


def sql_rows(lang, key, cases):
    db = sqlite3.connect(":memory:")
    try:
        db.execute("CREATE TABLE cases(ord, x, n)")
        db.executemany("INSERT INTO cases VALUES (?, ?, ?)", [(i, x, n) for i, (x, n) in enumerate(cases)])
        return db.execute(cp.to_sql(lang, *key, "cases", order_col="ord")).fetchall()
    finally:
        db.close()


def split(row):
    return row[0], (row[1] if len(row) > 1 else None)


class RoundSQL(unittest.TestCase):
    def check_parity(self, word, cases, *, sql_holds=()):
        """Every Python path agrees; SQL gives the same answer, or holds with Python's own note when Python holds."""
        lang = dl.Language()
        key = program(lang, word)
        got = sql_rows(lang, key, cases)
        self.assertEqual(len(got), len(cases))
        eval_paths = list(paths(lang, key))
        for (x, n), row in zip(cases, got):
            want = [call(row=dict(x=x, n=n)) if mode == "run" else call(dict(x=x, n=n))
                    for mode, call, _ in eval_paths]
            val, reason = split(row)
            with self.subTest(word=word, x=x, n=n, python=want, sql=row):
                py = want[0]
                if isinstance(py, dl.Held) or (x, n) in sql_holds:
                    self.assertIsNone(val)
                    self.assertTrue(reason)
                    if isinstance(py, dl.Held) and (x, n) not in sql_holds:
                        self.assertEqual(reason, py.note)
                else:
                    self.assertEqual([w for w in want[1:]], [py, py])
                    self.assertEqual(val, py)
                    self.assertIs(type(val), int)
                    self.assertIsNone(reason)
        return got

    def test_integer_table(self):
        cases = [(x, n) for x in range(-25, 26) for n in range(1, 8)]
        cases += [(30, 12), (36, 12), (-30, 12), (0, 5), (MAX - 1, 2), (-(MAX - 1), 2)]
        for word in WORDS:
            got = self.check_parity(word, cases)
            pick = dict(zip(cases, got))
            if word == WORDS[0]:
                self.assertEqual([pick[c][0] for c in [(30, 12), (36, 12), (-30, 12)]], [36, 36, -24])
            else:
                self.assertEqual([pick[c][0] for c in [(30, 12), (36, 12), (-30, 12)]], [24, 36, -36])

    def test_holds_match_python_notes(self):
        cases = [(5, 0), (5, -3), (None, 3), (5, None), (5, "abc"), (5, -0.5)]
        for word in WORDS:
            self.check_parity(word, cases)

    def test_overflow_holds_with_range_reason(self):
        for word, edge in ((WORDS[0], (MAX, 2)), (WORDS[1], (-MAX, 2))):
            lang = dl.Language()
            key = program(lang, word)
            (bad, good) = sql_rows(lang, key, [edge, (MAX - 1 if edge[0] > 0 else -(MAX - 1), 2)])
            self.assertEqual(split(bad), (None, "%s outside 64-bit integer range" % word))
            self.assertEqual(split(good), (edge[0] - 1 if edge[0] > 0 else edge[0] + 1, None))

    def test_reals_hold_never_float_arithmetic(self):
        for word in WORDS:
            lang = dl.Language()
            key = program(lang, word)
            self.assertEqual(dl.run(lang, *key, dict(row=dict(x=0.3, n=0.1))), 0.3)
            for x, n in ((0.3, 0.1), (30, 12.0), (2.5, 1)):
                (row,) = sql_rows(lang, key, [(x, n)])
                with self.subTest(word=word, x=x, n=n):
                    self.assertEqual(split(row), (None, "%s in SQL takes whole numbers only" % word))

    def test_boolean_sides_hold(self):
        for word in WORDS:
            for steps, x, n, note in [
                    ([("big", "more than", "x|3"), ("answer", word, "big|n")], 5, 2,
                     "rounding outside numeric range"),
                    ([("big", "more than", "x|3"), ("answer", word, "big|n")], 1, 2,
                     "rounding outside numeric range"),
                    ([("big", "more than", "x|3"), ("answer", word, "big|n")], 5, 0, "no step of 0 to round to"),
                    ([("big", "more than", "n|3"), ("answer", word, "x|big")], 7, 5,
                     "rounding outside numeric range"),
                    ([("big", "more than", "n|3"), ("answer", word, "x|big")], 7, 1, "no step of False to round to")]:
                lang = dl.Language()
                key = program(lang, word, steps)
                with self.subTest(word=word, steps=steps, x=x, n=n):
                    for mode, call, held in paths(lang, key):
                        got = call(row=dict(x=x, n=n)) if mode == "run" else call(dict(x=x, n=n))
                        self.assertIsInstance(got, held, mode)
                        self.assertEqual(got.note, note, mode)
                    (row,) = sql_rows(lang, key, [(x, n)])
                    self.assertEqual(split(row), (None, note))

    def test_held_input_passes_through(self):
        for word in WORDS:
            lang = dl.Language()
            key = program(lang, word, [("bad", "rounded up to nearest", "x|n"), ("answer", word, "bad|n")])
            for x, n in ((5, 0), (7, 3)):
                py = dl.run(lang, *key, dict(row=dict(x=x, n=n)))
                (row,) = sql_rows(lang, key, [(x, n)])
                with self.subTest(word=word, x=x, n=n):
                    if isinstance(py, dl.Held):
                        self.assertEqual(split(row), (None, py.note))
                    else:
                        self.assertEqual(split(row), (py, None))

    def test_range_edges_and_seeded_fuzz(self):
        rng = random.Random(1270)
        cases = [(x, n) for x in (MAX, -MAX, MAX - 1, -MAX - 1, 1, -1, 0)
                 for n in (1, 2, 3, MAX)]
        cases += [(rng.randint(-MAX - 1, MAX), rng.randint(1, MAX)) for _ in range(10000)]
        for word in WORDS:
            lang = dl.Language()
            key = program(lang, word)
            rows = cp.run_sql_rows(lang, *key, [dict(x=x, n=n) for x, n in cases])
            self.assertEqual(len(rows), len(cases))
            for (x, n), actual in zip(cases, rows):
                want = (-(-x // n) if word == WORDS[0] else x // n) * n
                if abs(want) > MAX:
                    self.assertEqual(actual, (None, word + " outside 64-bit integer range"))
                else:
                    self.assertIs(type(actual[0]), int)
                    self.assertEqual(actual, (want, None))

    def test_conditional_types_and_holds(self):
        rows = [dict(x=5, n=2), dict(x=1, n=2)]
        for word in WORDS:
            for op, args, reason in [("either", "flag|flag|n", "rounding outside numeric range"),
                                     ("held when", 'flag|n|"prior hold"', "prior hold")]:
                lang = dl.Language()
                key = program(lang, word, [("flag", "more than", "x|3"), ("size", op, args),
                                           ("answer", word, "x|size")])
                self.assertEqual(cp.run_sql_rows(lang, *key, rows),
                                 [(None, reason), (2 if word == WORDS[0] else 0, None)])


if __name__ == "__main__":
    unittest.main()
