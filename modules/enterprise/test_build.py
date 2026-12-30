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


class GivenRoot(unittest.TestCase):
    """C86 ENT-04: problems(root) read the claims from this folder whatever root it was given."""

    def setUp(self):
        import shutil
        import tempfile
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root)
        for rel in ("modules/enterprise/rows/claims.csv", "modules/enterprise/rows/stages.csv",
                    "pages/rows/things.csv"):
            os.makedirs(os.path.dirname(os.path.join(self.root, rel)), exist_ok=True)
            shutil.copy(os.path.join(b.ROOT, rel), os.path.join(self.root, rel))
        os.makedirs(os.path.join(self.root, "modules/accounts/test_accounts.py"))   # a folder, not a file

    def claims(self, **change):
        path = os.path.join(self.root, "modules/enterprise/rows/claims.csv")
        import csv
        with open(path, newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        rows[0] = dict(rows[0], **change)
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)

    def test_only_numbered_pr_references_are_exempt_from_file_checks(self):
        self.claims(evidence="PR 927")
        self.assertFalse(any("E01:" in p for p in b.problems(self.root)))
        self.claims(evidence="PR 927/missing")
        self.assertTrue(any("E01: evidence file not found" in p for p in b.problems(self.root)))

    def test_a_bad_row_under_the_given_root_is_found(self):
        self.claims(ruling="proven")
        self.assertTrue(any("isn't one of" in p for p in b.problems(self.root)))
        self.assertEqual(b.problems(), [])   # the repo's own rows are untouched

    def test_evidence_must_be_a_file_inside_the_repo(self):
        self.claims(evidence="modules/accounts/test_accounts.py")
        found = b.problems(self.root)
        self.assertTrue(any("evidence file not found: modules/accounts/test_accounts.py" in p for p in found), found)
        for ev in ("../outside.txt", "modules/../../outside.txt", "/etc/passwd", "C:/Windows/win.ini",
                   "/Windows/win.ini", "\\Windows\\win.ini", "\\\\server\\share\\x", "//server/share/x"):
            self.claims(evidence=ev)
            self.assertTrue(any("leaves the repo" in p for p in b.problems(self.root)), ev)

    def test_a_symlink_out_of_the_repo_leaves_it(self):
        import tempfile
        outside = tempfile.mkdtemp()
        self.addCleanup(__import__("shutil").rmtree, outside)
        with open(os.path.join(outside, "x.txt"), "w") as f:
            f.write("x")
        try:
            os.symlink(outside, os.path.join(self.root, "modules", "out"), target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("this box can't make symlinks")
        self.claims(evidence="modules/out/x.txt")
        self.assertTrue(any("leaves the repo" in p for p in b.problems(self.root)))

    def test_no_evidence_draws_no_broken_link(self):
        self.assertEqual(b._link(""), "none yet")


if __name__ == "__main__":
    unittest.main()
