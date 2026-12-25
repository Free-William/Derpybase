# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build as b  # noqa: E402


class Ledger(unittest.TestCase):
    def test_accounts_claims_count_the_mutant_rows(self):
        import csv
        path = os.path.join(os.path.dirname(__file__), "..", "accounts", "mutants.csv")
        with open(path, encoding="utf-8", newline="") as fh:
            count = len(list(csv.DictReader(fh)))
        refs = {r["id"]: r["reference"] for r in b.read("claims.csv")}
        for key in ("E14", "E15"):
            self.assertIn("%d deliberate breaks" % count, refs[key])

    def test_rows_are_clean_and_page_is_current(self):
        self.assertEqual(b.problems(), [])
        self.assertEqual(b.main(["--check"]), 0)

    def test_a_claim_that_stands_without_evidence_is_refused(self):
        rows = b.read("claims.csv")
        rows[0] = dict(rows[0], evidence="", reference="")
        real = b.read
        with mock.patch.object(b, "read", lambda n, root=b.HERE: rows if n == "claims.csv" else real(n, root)):
            self.assertTrue(any("without a reference" in p for p in b.problems()))

    def test_a_held_claim_without_a_next_step_is_refused(self):
        rows = [dict(r, next="") if r["ruling"] == "on hold" else r for r in b.read("claims.csv")]
        real = b.read
        with mock.patch.object(b, "read", lambda n, root=b.HERE: rows if n == "claims.csv" else real(n, root)):
            self.assertTrue(any("names no next step" in p for p in b.problems()))

    def test_unknown_ruling_is_refused(self):
        rows = [dict(r, ruling="proven") for r in b.read("claims.csv")][:1]
        real = b.read
        with mock.patch.object(b, "read", lambda n, root=b.HERE: rows if n == "claims.csv" else real(n, root)):
            self.assertTrue(any("isn't one of" in p for p in b.problems()))


if __name__ == "__main__":
    unittest.main()
