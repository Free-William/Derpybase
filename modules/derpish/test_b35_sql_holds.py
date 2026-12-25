# SPDX-License-Identifier: Apache-2.0
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))
from test_b35_derpish_packs_sql import _run_py3, _run_sql_rows, dl, cp


class Holds(unittest.TestCase):
    def test_seq(self):
        t = dl.Language(packs=["ledger"])
        for seq in [1, "", 1.0, None, "2", True]:
            rows = [dict(seq=1, amount=4), dict(seq=seq, amount=3)]
            with self.subTest(seq=seq):
                self.assertIsInstance(_run_py3(t, "ordered total", "business/ledger", "postings", rows), dl.Held)
                self.assertIsNotNone(_run_sql_rows(t, "ordered total", "business/ledger", ["seq", "amount"], rows)[0][1])

    def test_tank(self):
        t = dl.Language(packs=["rain-tank"])
        for name in ("water over full", "water still short", "water left after use"):
            for bad in [dict(opening=6), dict(rain=float("nan")), dict(demand=-1), dict(rain=float("inf"))]:
                row = dict(capacity=5, opening=1, demand=1, rain=3)
                row.update(bad)
                with self.subTest(name=name, bad=bad):
                    self.assertIsInstance(_run_py3(t, name, "business/rain tank", "line", row), dl.Held)
                    self.assertIsNotNone(_run_sql_rows(t, name, "business/rain tank", list(row), [row])[0][1])

    def test_scores(self):
        t = dl.Language(packs=["bi"])
        for value in (float("inf"), float("nan")):
            bad = dict(wins=value, points=9)
            good = dict(wins=1, points=1)
            self.assertIsInstance(_run_py3(t, "wins key", "business/reporting", "line", bad), dl.Held)
            self.assertEqual(_run_py3(t, "score order", "business/reporting", "rows", [bad, good])[0], good)
            self.assertIsNotNone(_run_sql_rows(t, "wins key", "business/reporting", list(bad), [bad])[0][1])

    def test_date(self):
        t = dl.Language(packs=["library-circulation"])
        for col, bad in (("day", "2024-02-30"), ("due", "2024-02-30"),
                         ("day", "2024-02-01\x00extra"), ("due", b"2024-02-23")):
            row = dict(kind="out", day="2024-02-01", due="2024-02-23")
            row[col] = bad
            with self.subTest(col=col, bad=bad):
                self.assertIsInstance(_run_py3(t, "loan status", "business/library circulation", "rows", [row]), dl.Held)
                self.assertIsNotNone(_run_sql_rows(t, "loan status", "business/library circulation", list(row), [row])[0][1])

    def test_keys(self):
        rows = [1, True, 1.0, 1]
        grouped = dl._groups(rows, lambda x: x)
        self.assertEqual([len(grouped[x]) for x in rows], [2, 1, 1, 2])
        self.assertEqual(dl.OPS["count_different"](None, rows), 3)

    def test_single_key_piles_reject_other_types(self):
        single = dl._groups([1], lambda x: x)
        for key in (True, 1.0):
            self.assertIsInstance(dl.OPS["look_up"](None, single, key), dl.Held)
        totals = dl._pile_map([(1, 10), (True, 20), (1.0, 30)])
        ratios = dl.divide_each(totals, dl._pile_map([(1, 2)]))
        self.assertEqual(ratios[1], 5)
        for key in (True, 1.0):
            self.assertIsInstance(ratios[key], dl.Held)

    def test_typed_pile_comparison_and_json(self):
        left = dl._pile_map([(1, 1), (True, 2), (1.0, 3), ("1", 4)])
        right = dl._pile_map([(1, True), (True, 2), (1.0, 3), ("1", 4)])
        self.assertIs(dl.same_value(left, left), True)
        self.assertEqual(dl.same_value(left, right).kind, "cannot judge")
        pairs = json.loads(json.dumps(dl._jsonable(left)))
        self.assertEqual([(type(k), v) for k, v in pairs], [(int, 1), (bool, 2), (float, 3), (str, 4)])

    def test_typed_receipt_report(self):
        t = dl.Language(packs=["receipt-replay"])
        rows = [dict(id=k, rev=1, units=i) for i, k in enumerate([1, True, 1.0])]
        ns = {}
        exec(cp.to_python(t, "receipt report", "tables/replay"), ns)
        for fn in [ns["answer"], lambda rows: dl.run(t, "receipt report", "tables/replay", {"rows": rows}),
                   cp.load_python(t, "receipt report", "tables/replay")]:
            report = fn(rows)
            self.assertEqual([report[r["id"]] for r in rows], [0, 1, 2])
        # SQLite has no boolean storage class. Test the two numeric classes it preserves.
        result = _run_sql_rows(t, "receipt report", "tables/replay", list(rows[0]), rows[::2])
        self.assertEqual([(type(k), v) for k, _, v, _ in result], [(int, 0), (float, 2)])

    def test_three_day(self):
        t = dl.Language(packs=["rain-tank"])
        row = dict(capacity=5, opening=1, rain1=3, demand1=1, rain2=1, demand2=-1, rain3=0, demand3=1)
        for name in ("three day overflow", "water short over three days", "water left after three days"):
            self.assertIsInstance(_run_py3(t, name, "business/rain tank", "line", row), dl.Held)
            self.assertIsNotNone(_run_sql_rows(t, name, "business/rain tank", list(row), [row])[0][1])
