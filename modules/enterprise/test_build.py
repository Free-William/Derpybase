# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build as b  # noqa: E402


class Ledger(unittest.TestCase):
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


class Succession(unittest.TestCase):
    def _with(self, rows):
        real = b.read
        return mock.patch.object(b, "read", lambda n, root=b.HERE: rows if n == "succession.csv" else real(n, root))

    def test_planted_counts_come_from_the_flagship_rows(self):
        self.assertEqual(b.planted_counts(), (64, 42, 36))
        self.assertIn(b.planted_phrase(), open(b.PAGE, encoding="utf-8").read())

    def test_an_aim_without_what_is_still_open_is_refused(self):
        rows = [dict(r, still_open="") for r in b.read("succession.csv")][:1]
        with self._with(rows):
            self.assertTrue(any("has no still_open" in p for p in b.problems()))

    def test_a_cited_claim_must_exist(self):
        rows = [dict(r, claims="E99") for r in b.read("succession.csv")][:1]
        with self._with(rows):
            self.assertTrue(any("cites E99" in p for p in b.problems()))

    def test_a_missing_evidence_file_is_refused(self):
        rows = [dict(r, evidence="data/nowhere.csv") for r in b.read("succession.csv")][:1]
        with self._with(rows):
            self.assertTrue(any("evidence path not found" in p for p in b.problems()))

    def test_an_overclaimed_flagship_line_is_refused(self):
        real = open
        def fake(path, *a, **k):
            f = real(path, *a, **k)
            if str(path).endswith("things.csv"):
                import io
                return io.StringIO(f.read().replace(b.planted_phrase(), "over a hundred planted cases"))
            return f
        with mock.patch("builtins.open", fake):
            self.assertTrue(any("the flagship row must say" in p for p in b.problems()))


if __name__ == "__main__":
    unittest.main()
