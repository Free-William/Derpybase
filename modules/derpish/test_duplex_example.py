"""Replay the proposed print order on synthetic whole-number inputs."""
import csv
from pathlib import Path
import sqlite3
import unittest

import compile as compiler
import derpish

EXAMPLE = Path(__file__).with_name("examples") / "duplex"


def read_rows(name):
    with (EXAMPLE / name).open(encoding="utf-8", newline="") as source:
        return list(csv.DictReader(source))


class Duplex(unittest.TestCase):
    def test_sheets_per_order(self):
        lang = derpish.Language()
        program, = read_rows("programs.csv")
        key = program["program"], program["scope"]
        self.assertNotIn(key, lang.programs)
        self.assertEqual((program["approval"], program["origin"], program["approved_by"]),
                         ("proposed", "inferred", ""))
        lang.programs[key] = program
        steps = lang.steps[key] = read_rows("steps.csv")
        self.assertEqual([int(row["step"]) for row in steps], list(range(1, 80)))
        for row in steps:
            self.assertEqual((row["program"], row["scope"]), key)
        self.assertFalse(derpish.round_trip(lang, *key))
        for label, ok, why in derpish.check(lang):
            self.assertTrue(ok, (label, why))

        loaded = compiler.load_python(lang, *key, data="sandbox")
        namespace = {}
        exec(compiler.to_python(lang, *key, data="sandbox"), namespace)
        cases = [tuple(map(int, row.values())) for row in read_rows("orders.csv")]
        for power in range(15):
            for pages in (2**power - 1, 2**power, 2**power + 1):
                for sides in (1, 2):
                    # Count sheet starts independently of the block algorithm.
                    sheets = len(range(0, pages, sides)) if 1 <= pages <= 16384 else 0
                    cases.append((pages, sides, 7, 7 * sheets))

        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.execute("CREATE TABLE jobs(pages, sides, copies, ordinal)")
        db.executemany("INSERT INTO jobs VALUES(?,?,?,?)",
                       ((*case[:3], i) for i, case in enumerate(cases)))
        sql = compiler.to_sql(lang, *key, "jobs", order_col="ordinal", data="sandbox")
        results = db.execute(sql).fetchall()
        self.assertEqual(len(results), len(cases))
        for (pages, sides, copies, expected), (value, reason) in zip(cases, results):
            job = dict(pages=pages, sides=sides, copies=copies)
            self.assertIsNone(reason, job)
            for answer in (value, loaded(job), namespace["answer"](job),
                           derpish.run(lang, *key, {"thing": job}, data="sandbox")):
                self.assertIs(type(answer), int, job)
                self.assertEqual(answer, expected, job)
