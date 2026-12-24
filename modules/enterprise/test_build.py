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

    def test_unvalidated_evidence_url_and_job_ref_refused(self):
        # LEDGER-01: arbitrary https:// URLs and malformed job refs must not pass problems().
        real = b.read
        bad_url = [dict(real("claims.csv")[0], evidence="https://example.invalid/bogus-pr")] + real("claims.csv")[1:]
        with mock.patch.object(b, "read", lambda n, root=b.HERE: bad_url if n == "claims.csv" else real(n, root)):
            self.assertTrue(any("evidence" in p for p in b.problems()))
        bad_job = [dict(real("claims.csv")[0], evidence="job ")] + real("claims.csv")[1:]
        with mock.patch.object(b, "read", lambda n, root=b.HERE: bad_job if n == "claims.csv" else real(n, root)):
            self.assertTrue(any("evidence" in p for p in b.problems()))
        good_job = [dict(real("claims.csv")[0], evidence="job cloud-2026-12-24/01")] + real("claims.csv")[1:]
        with mock.patch.object(b, "read", lambda n, root=b.HERE: good_job if n == "claims.csv" else real(n, root)):
            self.assertEqual(b.problems(), [])

    def test_stage_claim_refs_check_full_token_not_two_digit_prefix(self):
        # LEDGER-01: E105 (whose E10 prefix exists) and 1-digit E9 must both be flagged.
        real = b.read
        bad_stages = [dict(real("stages.csv")[0], reality_check="Yes: E105 and E9 fake citations")] + real("stages.csv")[1:]
        with mock.patch.object(b, "read", lambda n, root=b.HERE: bad_stages if n == "stages.csv" else real(n, root)):
            probs = b.problems()
            self.assertTrue(any("E105" in p for p in probs), probs)
            self.assertTrue(any("E9" in p for p in probs), probs)

    def test_non_stands_claim_requires_why_and_markdown_escapes_pipes(self):
        # LEDGER-01: non-stands claims must give a non-empty why, and table cells must escape '|', CR and LF.
        real = b.read
        empty_why = [dict(r, why="") if r["ruling"] == "on hold" else r for r in real("claims.csv")]
        with mock.patch.object(b, "read", lambda n, root=b.HERE: empty_why if n == "claims.csv" else real(n, root)):
            self.assertTrue(any("why" in p for p in b.problems()))
        pipe_claims = [dict(real("claims.csv")[0], claim="A | B\none\rtwo")] + real("claims.csv")[1:]
        with mock.patch.object(b, "read", lambda n, root=b.HERE: pipe_claims if n == "claims.csv" else real(n, root)):
            row = b.ledger_table().splitlines()[2]
            self.assertIn(r"A \| B one two", row)
            self.assertEqual(row.replace(r"\|", "").count("|"), 7)
        self.assertEqual(b._cell("one\rtwo").splitlines(), ["one two"])

    def test_evidence_links_and_local_directories(self):
        # LEDGER-01: PR, commit, blob URLs keep absolute destinations; local files use ../; directories are refused.
        real = b.read
        commit_url = "https://github.com/Free-William/Derpybase/commit/1234567"
        blob_url = "https://github.com/Free-William/Derpybase/blob/master/README.md"
        pr_url = "https://github.com/Free-William/Derpybase/pull/927"
        local_ev = "modules/accounts/test_accounts.py"
        for ev, want in (
            (pr_url, "(https://github.com/Free-William/Derpybase/pull/927)"),
            (commit_url, "(https://github.com/Free-William/Derpybase/commit/1234567)"),
            (blob_url, "(https://github.com/Free-William/Derpybase/blob/master/README.md)"),
            (local_ev, "(../modules/accounts/test_accounts.py)"),
        ):
            rows = [dict(real("claims.csv")[0], evidence=ev)] + real("claims.csv")[1:]
            with mock.patch.object(b, "read", lambda n, root=b.HERE: rows if n == "claims.csv" else real(n, root)):
                self.assertEqual(b.problems(), [], ev)
                row = b.ledger_table().splitlines()[2]
                self.assertIn(want, row)
                self.assertNotIn("../https://", row)
        for bad_dir in (".", "modules"):
            rows = [dict(real("claims.csv")[0], evidence=bad_dir)] + real("claims.csv")[1:]
            with mock.patch.object(b, "read", lambda n, root=b.HERE: rows if n == "claims.csv" else real(n, root)):
                self.assertTrue(any("evidence" in p for p in b.problems()), bad_dir)


if __name__ == "__main__":
    unittest.main()
