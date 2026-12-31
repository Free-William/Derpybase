"""B35 shelf-final (Codex on derpy, PR 93 at 2ac4068b23): SQL text is not SQL that runs.

`scan conflict` passes its runtime collection `it` as the list of `is one of`. SQL rendered it as a
bare column, `x IN src."derpish i0"`, which SQLite reads as a table, so the query failed to prepare
even on an empty table. SQL now declines a runtime collection with NoSQL; written (context) lists
keep compiling. The sweep below gives the compiler count an execution check: every program that
compiles to SQL must also prepare and run on an empty table with its declared fields.
"""
import csv
import sqlite3
import sys
import unittest
from contextlib import closing
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import compile as cp  # noqa: E402
import derpish as dl  # noqa: E402
from testkit import norm_held  # noqa: E402

DISPUTES = ("scan conflict", "business/order disputes")
MIDDLING = ("is middling", "games/tabletop/rules")


def _empty_table(fields):
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE events (%s)" % ", ".join('"%s"' % f.replace('"', '""') for f in fields))
    return con


class RuntimeListDeclined(unittest.TestCase):
    def test_scan_conflict_declines_sql_and_keeps_python(self):
        T = dl.Language(packs=["order-disputes"])
        arg = ["sent", "returned"]
        held = ("Held", "disagree", "conflicting scans: returned and sent")
        self.assertEqual(norm_held(dl.run(T, *DISPUTES, {"it": arg}, data="sandbox")), held)
        self.assertEqual(norm_held(cp.load_python(T, *DISPUTES, data="sandbox")(arg)), held)
        with closing(_empty_table(["it"])) as con:
            with self.assertRaises(cp.NoSQL) as got:
                cp.checked_sql(con, "events", T, *DISPUTES, data="sandbox")
        self.assertIn("written list", str(got.exception))

    def test_context_list_still_compiles_and_runs(self):
        T = dl.Language(packs=["tabletop"])
        a = T.program(*MIDDLING)["takes"]
        with closing(_empty_table([a])) as con:
            q = cp.checked_sql(con, "events", T, *MIDDLING, data="sandbox")
            self.assertIn(" IN (", q)
            self.assertEqual(con.execute(q).fetchall(), [])


class CompiledMeansRuns(unittest.TestCase):
    """Counting a program as SQL-compilable needs it to run, not just to produce text."""

    def test_every_compiled_program_runs_on_an_empty_table(self):
        ran, failed = 0, []
        for file in sorted((HERE / "packs").glob("*/programs.csv")):
            T = dl.Language(packs=[file.parent.name])
            with file.open(encoding="utf-8", newline="") as fh:
                rows = list(csv.DictReader(fh))
            for r in rows:
                key = r["program"], r["scope"]
                try:
                    fields = cp.sql_fields(T, *key, data="sandbox")
                    cp.sql_kind(T, *key, data="sandbox")
                except cp.NoSQL:
                    continue  # not compilable to SQL: counted elsewhere, not credited here
                if not fields:
                    continue
                with closing(_empty_table(list(fields))) as con:
                    try:
                        cp.run_sql_table(con, "events", T, *key, require_raw=False, data="sandbox")
                        ran += 1
                    except sqlite3.Error as e:
                        failed.append("%s/%s: %s" % (file.parent.name, key[0], e))
        self.assertEqual(failed, [])
        self.assertGreater(ran, 100)


if __name__ == "__main__":
    unittest.main()
