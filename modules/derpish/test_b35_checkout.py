# SPDX-License-Identifier: Apache-2.0
"""B35 checkout snapshot at leap day. The invalid-date adapter is test-only."""
import csv
import datetime
import itertools
import sqlite3
import unittest
from collections import Counter
from pathlib import Path

import compile as cp
import derpish as dl

CUTOFF = "2024-02-29"
VALUES = (None, "", "  ", "2024-02-28", CUTOFF, "2024-03-01")
INVALID = "2023-02-29"
FIELDS = ("issued", "due", "returned")


def expected(issued, due, returned):
    # Independent truth table for the bounded dates, including inconsistent loans.
    tests = []
    for value, yes in zip((issued, due, returned),
                          ({"2024-02-28", CUTOFF}, {"2024-02-28"}, {"2024-03-01"})):
        tests.append(value in yes if value in VALUES[3:] else None)
    if returned in VALUES[:3]:
        tests[2] = True
    return "no" if False in tests else "hold" if None in tests else "yes"


class Checkout(unittest.TestCase):
    def grid(self, validate):
        lang = dl.Language()
        name = "checked snapshot" if validate else "loan snapshot"
        key = name, "calendar"
        lang.programs[key] = dict(program=name, scope="calendar", takes="it", gives="answer",
                                  says=name + " {1}", about="Checkout snapshot", source="B35")
        with Path(__file__).with_name("checkout_steps.csv").open(newline="") as f:
            lang.steps[key] = [dict(row, program=name, scope="calendar") for row in csv.DictReader(f)
                               if row["mode"] in ("both", name)]
        py = cp.load_python(lang, *key)
        sql = cp.to_sql(lang, *key, "samples")
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.execute("create table samples(issued text,due text,returned text,cutoff text,bad integer)")
        counts = Counter()
        warnings = Counter()
        for values in itertools.product(VALUES + ((INVALID,) if validate else ()), repeat=3):
            row = dict(zip(FIELDS, values), cutoff=CUTOFF, bad=0)
            if validate:
                for field in FIELDS:
                    if (row[field] or "").strip():
                        try:
                            datetime.date.fromisoformat(row[field])
                        except ValueError:
                            warnings[field] += 1
                            row[field] = None
                            if field == "returned":
                                row["bad"] = 1
            want = expected(*values)
            counts[want] += 1
            db.execute("delete from samples")
            db.execute("insert into samples values(:issued,:due,:returned,:cutoff,:bad)", row)
            (result, reason), = db.execute(sql)
            for engine, value in (("interpreter", dl.run(lang, *key, {"it": row})),
                                  ("python", py(row)), ("sqlite", result)):
                held = bool(reason) if engine == "sqlite" else isinstance(value, dl.Held)
                got = "hold" if held else {0: "no", 1: "yes"}[value]
                self.assertEqual(got, want, (engine, values))
        self.assertEqual(warnings, dict.fromkeys(FIELDS, 49) if validate else {})
        return counts

    def test_216_valid_or_blank(self):
        self.assertEqual(self.grid(False), {"no": 136, "yes": 8, "hold": 72})

    def test_343_with_validation(self):
        self.assertEqual(self.grid(True), {"no": 193, "yes": 8, "hold": 142})


if __name__ == "__main__":
    unittest.main()
