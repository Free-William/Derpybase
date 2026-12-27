"""Keep loan identifiers exact across plain CSV and JSONL intake."""
import csv
import json
import sqlite3
from pathlib import Path
import sys
import tempfile
import unittest
from decimal import Decimal

import compile as compiler
import derpish

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "data-io"))
import readers


class Loans(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        lang = derpish.Language(packs=["library-circulation"])
        key = "circulation report", "business/library circulation"
        ns = {}
        exec(compiler.to_python(lang, *key), ns)
        cls.engines = (lambda rows: derpish.run(lang, *key, {"rows": rows}),
                       compiler.load_python(lang, *key), ns["answer"])

    def test_find_queue_without_knowing_program_name(self):
        lang = derpish.Language()
        for ask in ("library queue cancellation and rejoining",
                    "keep readers in order of arrival without repeats",
                    "deduplicate reader IDs in arrival order"):
            found = derpish.find_packs(lang, derpish.words_in(ask))
            self.assertIn(["library-circulation"], found.values(), ask)

    def test_first_seen_keeps_arrival_order(self):
        lang = derpish.Language(packs=["library-circulation"])
        key = "first seen", "business/library circulation"
        self.assertFalse(derpish.round_trip(lang, *key))
        self.assertEqual(lang.programs[key]["approval"], "proposed")
        self.assertIsInstance(derpish.run(lang, *key, {"rows": ["B"]}), derpish.Held)
        ns = {}
        exec(compiler.to_python(lang, *key), ns)
        paths = (lambda rows: derpish.run(lang, *key, {"rows": rows}, data="sandbox"),
                 compiler.load_python(lang, *key), ns["answer"])
        for run in paths:
            for names, expected in [
                ([], []), (["B", "A", "B"], ["B", "A"]),
                (["10", "2", "01", "1", "2"], ["10", "2", "01", "1"]),
                (["R%d" % (i % 12) for i in range(25)], ["R%d" % i for i in range(12)]),
            ]:
                self.assertEqual(run(names), expected)
        self.assertEqual(derpish.OPS["once"](None, ["B", "A", "B"]), ["A", "B"])

    def test_scan_loan_sql_preserves_spelling(self):
        lang = derpish.Language(packs=["library-circulation"])
        sql = compiler.to_sql(lang, "scan loan", "business/library circulation", "scans")
        keys = [("01",), ("1",), ("1.0",), ("A ",)]
        db = sqlite3.connect(":memory:")
        try:
            db.execute("CREATE TABLE scans (loan TEXT)")
            db.executemany("INSERT INTO scans VALUES (?)", keys)
            self.assertCountEqual(db.execute(sql).fetchall(), keys)
        finally:
            db.close()

    def test_bad_keys_hold_before_grouping(self):
        for value in (Decimal("1.0"), 1, True, None, " ", ""):
            for run in self.engines:
                result = run([{"loan": "A"}, {"loan": value}])
                self.assertTrue(result.note)
        for run in self.engines:
            self.assertEqual(run([]), {})
            self.assertTrue(run([{}]).note)

    def test_twenty_deliveries(self):
        from circulation import open_scans
        pairs = [("A","a"), ("1","01"), ("1","+1"), ("1","1.0"), ("1.0","1.00"),
                 ("0","-0"), ("true","TRUE"), ("A\rB","A\nB"), ("1","1 "), ("1","1")]
        with tempfile.TemporaryDirectory() as tmp:
            for a, b in pairs:
                scans = [(a, "out"), (a, "back")] + ([(b, "out")] if a != b else [])
                rows = [dict(loan=x, copy="X", kind=k, day="2024-02-23",
                             due="2024-02-27" if k == "out" else "") for x, k in scans]
                expected = {a: "closed"} if a == b else {a: "closed", b: "late"}
                for fmt in ("csv", "jsonl"):
                    path = Path(tmp) / ("scans." + fmt)
                    with path.open("w", newline="", encoding="utf-8") as f:
                        if fmt == "csv":
                            writer = csv.DictWriter(f, fieldnames=rows[0])
                            writer.writeheader()
                            writer.writerows(rows)
                        else:
                            for row in rows:
                                print(json.dumps(row), file=f)
                    _, streams, holds = open_scans(str(path))
                    self.assertFalse(holds)
                    self.assertEqual(streams[0].rows, rows)
                    for run in self.engines:
                        self.assertEqual(run(streams[0].rows), expected)
                    if (a, b) == ("1", "1.0"):
                        _, inferred, _ = readers.open_typed(str(path), types={"day":"string", "due":"string"},
                                                           keep_empty_text=True)
                        for run in self.engines:
                            self.assertIn("not text", run(inferred[0].rows).note)
