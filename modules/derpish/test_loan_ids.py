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

LIB_SCOPE = "business/library circulation"
ID_REASON = "invisible or padded characters in id"


def _make_engines(lang):
    key = "circulation report", LIB_SCOPE
    ns = {}
    exec(compiler.to_python(lang, *key, data="sandbox"), ns)
    return (
        lambda rows: derpish.run(lang, *key, {"rows": rows}),
        compiler.load_python(lang, *key, data="sandbox"),
        ns["answer"],
    )


class Loans(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lang = derpish.Language(packs=["library-circulation"])
        cls.engines = _make_engines(cls.lang)
        cls.trim_lang = derpish.Language(packs=["library-circulation"])
        cls.trim_lang.context[(LIB_SCOPE, "loan id")] = dict(
            cls.trim_lang.context[(LIB_SCOPE, "loan id")], value="trim"
        )
        cls.trim_engines = _make_engines(cls.trim_lang)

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
        exec(compiler.to_python(lang, *key, data="sandbox"), ns)
        paths = (lambda rows: derpish.run(lang, *key, {"rows": rows}, data="sandbox"),
                 compiler.load_python(lang, *key, data="sandbox"), ns["answer"])
        for run in paths:
            for names, expected in [
                ([], []), (["B", "A", "B"], ["B", "A"]),
                (["10", "2", "01", "1", "2"], ["10", "2", "01", "1"]),
                (["R%d" % (i % 12) for i in range(25)], ["R%d" % i for i in range(12)]),
            ]:
                self.assertEqual(run(names), expected)
        self.assertEqual(derpish.OPS["once"](None, ["B", "A", "B"]), ["A", "B"])

    def test_scan_loan_sql_preserves_spelling(self):
        sql = compiler.to_sql(self.lang, "scan loan", LIB_SCOPE, "scans")
        trim_sql = compiler.to_sql(self.trim_lang, "scan loan", LIB_SCOPE, "scans")
        keys = [("01",), ("1",), ("1.0",), ("A ",)]
        db = sqlite3.connect(":memory:")
        try:
            db.execute("CREATE TABLE scans (loan TEXT)")
            db.executemany("INSERT INTO scans VALUES (?)", keys)
            # Shipped 'as written': clean spellings stay exact; padded 'A ' holds.
            self.assertEqual(
                db.execute(sql).fetchall(),
                [("01", None), ("1", None), ("1.0", None), (None, ID_REASON)],
            )
            # Declared 'trim': clean spellings stay exact; padded 'A ' trims to 'A'.
            self.assertEqual(
                db.execute(trim_sql).fetchall(),
                [("01", None), ("1", None), ("1.0", None), ("A", None)],
            )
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
        pairs = [("A", "a"), ("1", "01"), ("1", "+1"), ("1", "1.0"), ("1.0", "1.00"),
                 ("0", "-0"), ("true", "TRUE"), ("A\rB", "A\nB"), ("1", "1 "), ("1", "1")]
        with tempfile.TemporaryDirectory() as tmp:
            for a, b in pairs:
                scans = [(a, "out"), (a, "back")] + ([(b, "out")] if a != b else [])
                rows = [dict(loan=x, copy="X", kind=k, day="2024-02-23",
                             due="2024-02-27" if k == "out" else "") for x, k in scans]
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
                    # Raw intake preserves the exact delivered spelling.
                    self.assertEqual(streams[0].rows, rows)
                    if (a, b) == ("1", "1 "):
                        # Shipped 'as written' holds padded '1 '; declared 'trim' canonicalises it to '1'.
                        for run in self.engines:
                            got = run(streams[0].rows)
                            self.assertIsInstance(got, derpish.Held)
                            self.assertIn(ID_REASON, got.note)
                        for run in self.trim_engines:
                            self.assertEqual(run(streams[0].rows), {"1": "closed"})
                    elif (a, b) == ("A\rB", "A\nB"):
                        # Inner CR/LF are Unicode Cc: held under both 'as written' and 'trim'.
                        for run in self.engines + self.trim_engines:
                            got = run(streams[0].rows)
                            self.assertIsInstance(got, derpish.Held)
                            self.assertIn(ID_REASON, got.note)
                    else:
                        expected = {a: "closed"} if a == b else {a: "closed", b: "late"}
                        for run in self.engines + self.trim_engines:
                            self.assertEqual(run(streams[0].rows), expected)
                    if (a, b) == ("1", "1.0"):
                        _, inferred, _ = readers.open_typed(
                            str(path), types={"day": "string", "due": "string"}, keep_empty_text=True
                        )
                        for run in self.engines:
                            self.assertIn("not text", run(inferred[0].rows).note)


if __name__ == "__main__":
    unittest.main()
