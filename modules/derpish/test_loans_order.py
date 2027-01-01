"""Loans already issued. A blank return means still out at closing time."""
from datetime import date
from itertools import product
import sqlite3
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

import compile as compiler
import derpish as d


def parse(text):
    try:
        return date.fromisoformat((text or "").strip())
    except ValueError:
        return None


class Loans(unittest.TestCase):
    def test_orders(self):
        values = [None, "", "  ", "2023-02-29", "2024-02-28", "2024-02-29", "2024-03-01"]
        cutoff = date(2024, 2, 29)
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.execute("create table loans(due text, returned text, cutoff text)")
        for returns_first in (True, False):
            lang = d.Language(packs=["library-circulation"])
            key = "overdue at close", "business/library circulation"
            if not returns_first:
                lang.steps[key][-1]["args"] = "late|out then|0"
            fn = compiler.load_python(lang, *key, data="sandbox")
            sql = compiler.to_sql(lang, *key, "loans", data="sandbox")
            extra = 0
            for due, returned in product(values, repeat=2):
                row = dict(due=due, returned=returned, cutoff=cutoff.isoformat())
                back, day = parse(returned), parse(due)
                out = True if not (returned or "").strip() else back and back > cutoff
                late = day and day < cutoff
                first, second = (out, late) if returns_first else (late, out)
                expected = second if first else first
                extra += first is None and second is False
                db.execute("delete from loans")
                db.execute("insert into loans values(:due,:returned,:cutoff)", row)
                answer, reason = db.execute(sql).fetchone()
                self.assertEqual(None if reason else answer, expected, row)
                for result in (fn(row), d.run(lang, *key, dict(it=row), data="sandbox")):
                    self.assertEqual(None if isinstance(result, d.Held) else result, expected, row)
            self.assertEqual(extra, 2 if returns_first else 8)
