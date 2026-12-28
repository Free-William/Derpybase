# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Witness tests for static_checks.py exit-status gating (B11)."""
import csv
import os
import runpy
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import static_checks as sc  # noqa: E402


class StaticChecksExitStatus(unittest.TestCase):
    def test_invocation(self):
        default = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
        with open(os.path.join(HERE, "invocation.csv"), newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                args = row["arguments"].split()
                if row["mode"] == "import":
                    with patch.object(sys, "argv", ["caller", *args]):
                        loaded = runpy.run_path(sc.__file__)
                    actual = loaded["REPO"], loaded["WRITE_REPORT"]
                else:
                    self.assertEqual(row["mode"], "cli")
                    actual = sc.invocation(args)
                root = default if row["root"] == "default" else row["root"]
                self.assertEqual(actual, (root, row["write_report"] == "yes"), row)

    def _run_main_with(self, digests_ok=True, bullet_statuses=("PASS",), control_ok=True):
        orig_verify = sc.verify_digests
        orig_data = sc.Data
        orig_checks = sc.CHECKS
        orig_run_controls = sc.run_controls
        orig_out = sc.out
        orig_controls = list(sc.CONTROLS)
        try:
            sc.out = lambda s="": None
            sc.verify_digests = lambda: digests_ok

            class FakeData:
                decisions = "revision 1.0"
                decisions_path = os.path.join(sc.REPO, "scenario", "freeze-decisions-stage-a.md")

            sc.Data = FakeData
            fns = []
            for i, st in enumerate(bullet_statuses):
                def make_fn(idx, status):
                    def fn(_d):
                        if status == "PASS":
                            return sc.Result(f"t{idx}", "ok")
                        if status == "FAIL":
                            return sc.Result(f"t{idx}", "bad", exceptions=[("f.csv", "k1", "unexpected")])
                        return sc.Result(f"t{idx}", "obs", label=status)
                    return fn
                fns.append(make_fn(i, st))
            sc.CHECKS = [("Test section", fns)]

            def fake_controls():
                sc.CONTROLS.clear()
                sc.CONTROLS.append(("c1", "lbl", "mut", control_ok, ["k"], "FAIL" if control_ok else "PASS"))

            sc.run_controls = fake_controls
            return sc.main()
        finally:
            sc.verify_digests = orig_verify
            sc.Data = orig_data
            sc.CHECKS = orig_checks
            sc.run_controls = orig_run_controls
            sc.out = orig_out
            sc.CONTROLS[:] = orig_controls

    def test_clean_run_with_observations_and_partial_exits_zero(self):
        rc = self._run_main_with(
            digests_ok=True,
            bullet_statuses=("PASS", "OBSERVATIONS, not scored", "PARTIAL: file-level digests consistent"),
            control_ok=True,
        )
        self.assertEqual(rc, 0)

    def test_digest_failure_returns_nonzero(self):
        self.assertEqual(self._run_main_with(digests_ok=False), 1)

    def test_bullet_failure_returns_nonzero(self):
        self.assertEqual(self._run_main_with(bullet_statuses=("PASS", "FAIL")), 1)

    def test_unrejected_control_returns_nonzero(self):
        self.assertEqual(self._run_main_with(control_ok=False), 1)

    def test_verify_digests_detects_modified_and_unlisted_csv(self):
        with tempfile.TemporaryDirectory() as tmp:
            stage_copy = os.path.join(tmp, "stage-a")
            shutil.copytree(sc.STAGE, stage_copy)
            orig_stage, orig_inputs, orig_out = sc.STAGE, sc.INPUTS, sc.out
            try:
                sc.STAGE = stage_copy
                sc.INPUTS = os.path.join(stage_copy, "inputs")
                sc.out = lambda s="": None
                self.assertTrue(sc.verify_digests())
                # Unlisted extra CSV must make verify_digests() return False
                extra = os.path.join(sc.INPUTS, "unlisted_extra.csv")
                with open(extra, "w", encoding="utf-8") as f:
                    f.write("a,b\n1,2\n")
                self.assertFalse(sc.verify_digests())
                os.remove(extra)
                # Modified rules.csv must make verify_digests() return False
                with open(os.path.join(sc.INPUTS, "rules.csv"), "a", encoding="utf-8") as f:
                    f.write("\n")
                self.assertFalse(sc.verify_digests())
            finally:
                sc.STAGE, sc.INPUTS, sc.out = orig_stage, orig_inputs, orig_out


if __name__ == "__main__":
    unittest.main()
