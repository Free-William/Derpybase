#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Unit and integration tests for W15 bug-class property rows (tools/property-rows)."""
import csv
import io
import json
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import properties as prop


def _copy_rows(dst_dir):
    os.makedirs(dst_dir, exist_ok=True)
    for name in prop.ROW_SCHEMAS:
        shutil.copyfile(os.path.join(prop.DEFAULT_ROWS, name), os.path.join(dst_dir, name))


class TestPropertyRows(unittest.TestCase):
    def test_repo_rows_validate_cleanly(self):
        errs = prop.validate_rows(prop.DEFAULT_ROWS, REPO)
        self.assertEqual(errs, [], errs)

    def test_all_shipped_properties_pass_and_receipt_is_deterministic(self):
        r1 = prop.run_properties(prop.DEFAULT_ROWS, REPO)
        r2 = prop.run_properties(prop.DEFAULT_ROWS, REPO)
        self.assertTrue(r1["ok"], r1)
        self.assertEqual(r1["verdict"], "PASS")
        self.assertGreaterEqual(len(r1["results"]), 13)
        self.assertEqual(len(r1["receipt"]), 16)
        self.assertEqual(r1["receipt"], r2["receipt"])
        md = prop.render_markdown(r1)
        self.assertIn("Bug-Class Property Rows (W15)", md)
        self.assertIn(r1["receipt"], md)

    def test_path_filtering_selects_matching_classes(self):
        tables = prop.load_all_rows(prop.DEFAULT_ROWS)
        derp = prop.select_properties(tables, paths=["modules/derpish/derpish.py"])
        ids = {r["id"] for r in derp}
        self.assertIn("P01", ids)
        self.assertIn("P05", ids)
        self.assertIn("P12", ids)
        self.assertNotIn("P13", ids)

    def test_pr1_catches_bom_crlf_header_and_duplicate_ids(self):
        with tempfile.TemporaryDirectory() as tmp:
            _copy_rows(tmp)
            checks_p = os.path.join(tmp, "checks.csv")
            orig = open(checks_p, "rb").read()

            # BOM
            with open(checks_p, "wb") as fh:
                fh.write(b"\xef\xbb\xbf" + orig)
            errs = prop.validate_rows(tmp, REPO)
            self.assertTrue(any(r == "PR1" and "BOM" in d for r, d in errs), errs)

            # CRLF
            with open(checks_p, "wb") as fh:
                fh.write(orig.replace(b"\n", b"\r\n"))
            errs = prop.validate_rows(tmp, REPO)
            self.assertTrue(any(r == "PR1" and "LF" in d for r, d in errs), errs)

            # Duplicate ID
            with open(checks_p, "wb") as fh:
                fh.write(orig + b"PR1,dup,dup\n")
            errs = prop.validate_rows(tmp, REPO)
            self.assertTrue(any(r == "PR1" and "duplicate id" in d for r, d in errs), errs)

    def test_pr4_catches_active_class_without_property(self):
        with tempfile.TemporaryDirectory() as tmp:
            _copy_rows(tmp)
            with open(os.path.join(tmp, "classes.csv"), "a", encoding="utf-8", newline="") as fh:
                fh.write("BC99,orphan_class,correctness,inv,python_inproc,active,*,PR999,test\n")
            errs = prop.validate_rows(tmp, REPO)
            self.assertTrue(any(r == "PR4" and "BC99" in d for r, d in errs), errs)

    def test_pr3_and_pr5_catch_missing_and_stale_mutants(self):
        with tempfile.TemporaryDirectory() as tmp:
            # Stale mutant check (occurrences == 0)
            mut_dir = os.path.join(tmp, "fake_mod")
            os.makedirs(mut_dir, exist_ok=True)
            with open(os.path.join(mut_dir, "code.py"), "w", encoding="utf-8", newline="") as fh:
                fh.write("x = 1\n")
            with open(os.path.join(mut_dir, "mutants.csv"), "w", encoding="utf-8", newline="") as fh:
                fh.write("file,old,new,why\ncode.py,x = 999,x = 0,stale guard\n")
            ok_stale, msg_stale = prop.verify_mutant_link(tmp, "fake_mod", "stale guard")
            self.assertFalse(ok_stale)
            self.assertIn("stale mutant", msg_stale)

            ok_miss, msg_miss = prop.verify_mutant_link(tmp, "fake_mod", "nonexistent pattern")
            self.assertFalse(ok_miss)
            self.assertIn("no mutant", msg_miss)

            # PR3 closed finding with bad mutant link
            rows_dir = os.path.join(tmp, "rows")
            _copy_rows(rows_dir)
            with open(os.path.join(rows_dir, "findings.csv"), "a", encoding="utf-8", newline="") as fh:
                fh.write("F99,2026-12-24,PR999,codex,antigravity,BC01,P01,tools/property-rows,NO_SUCH_MUTANT,closed,bad\n")
            errs = prop.validate_rows(rows_dir, REPO)
            self.assertTrue(any(r == "PR3" and "F99" in d for r, d in errs), errs)

    def test_pr6_rejects_half_g17_harness(self):
        with tempfile.TemporaryDirectory() as tmp:
            _copy_rows(tmp)
            p_path = os.path.join(tmp, "properties.csv")
            with open(p_path, "r", encoding="utf-8", newline="") as fh:
                rows = list(csv.reader(fh))
            # Corrupt P10 to omit permission_probe
            for r in rows[1:]:
                if r[0] == "P10":
                    r[5] = json.dumps({"lifecycle_probe": "only_half"})
            with open(p_path, "w", encoding="utf-8", newline="") as fh:
                csv.writer(fh, lineterminator="\n").writerows(rows)
            errs = prop.validate_rows(tmp, REPO)
            self.assertTrue(any(r == "PR6" and "P10" in d for r, d in errs), errs)

    def test_runners_catch_failing_implementations(self):
        # 1. permutation_invariant catches order-dependent function
        with tempfile.TemporaryDirectory() as tmp:
            mod_p = os.path.join(tmp, "bad_order.py")
            with open(mod_p, "w", encoding="utf-8", newline="") as fh:
                fh.write("def identity_list(xs):\n    return list(xs)\n")
            ok, msg = prop._run_permutation_invariant(
                tmp, {"target_module": "bad_order.py"},
                {"func": "identity_list", "items": [1, 2, 3], "max_perms": 6},
            )
            self.assertFalse(ok)
            self.assertIn("diverged", msg)

            # 1b. PR 1088 review fold: first-element-fixed, tail-sorted mutant on P01's 6 items with max_perms=24
            mod_fe = os.path.join(tmp, "bad_first_elem.py")
            with open(mod_fe, "w", encoding="utf-8", newline="") as fh:
                fh.write("def keep_first_sort_tail(xs):\n    return [xs[0]] + sorted(xs[1:], key=repr)\n")
            ok_fe, msg_fe = prop._run_permutation_invariant(
                tmp, {"target_module": "bad_first_elem.py"},
                {"func": "keep_first_sort_tail", "items": [None, -2, 1, 1.5, "02", "1"], "max_perms": 24},
            )
            self.assertFalse(ok_fe)
            self.assertIn("diverged", msg_fe)

            # 2. boundary_matrix catches missing Held and bool-vs-int type mismatch
            mod_b = os.path.join(tmp, "bad_bound.py")
            with open(mod_b, "w", encoding="utf-8", newline="") as fh:
                fh.write("def echo(x):\n    return x\n")
            ok_h, msg_h = prop._run_boundary_matrix(
                tmp, {"target_module": "bad_bound.py"},
                {"func": "echo", "cases": [{"args": [1], "expect_held": True}]},
            )
            self.assertFalse(ok_h)
            self.assertIn("expected Held", msg_h)

            ok_t, msg_t = prop._run_boundary_matrix(
                tmp, {"target_module": "bad_bound.py"},
                {"func": "echo", "cases": [{"args": [True], "expect": 1}]},
            )
            self.assertFalse(ok_t)
            self.assertIn("expected 1 (int)", msg_t)

    def test_g17_lifecycle_and_permission_probes_catch_both_halves(self):
        # Verify polling leak detection by monkeypatching _MockClockPoller.teardown
        orig_teardown = prop._MockClockPoller.teardown
        try:
            prop._MockClockPoller.teardown = lambda self: None
            ok, msg = prop._run_lifecycle_permission_pair(
                REPO, {}, {"lifecycle_probe": "a", "permission_probe": "b", "max_residual_ticks": 0},
            )
            self.assertFalse(ok)
            self.assertIn("lifecycle leak", msg)
        finally:
            prop._MockClockPoller.teardown = orig_teardown

        # Verify permission-denial handling detection by monkeypatching guard
        orig_guard = prop._safe_copy_with_permission_guard
        try:
            prop._safe_copy_with_permission_guard = lambda _h, _t: {"ok": True, "state": "copied", "handled": True}
            ok2, msg2 = prop._run_lifecycle_permission_pair(
                REPO, {}, {"lifecycle_probe": "a", "permission_probe": "b", "expect_denied_error_handled": True},
            )
            self.assertFalse(ok2)
            self.assertIn("permission denial", msg2)
        finally:
            prop._safe_copy_with_permission_guard = orig_guard

    def test_pr7_command_check_refuses_skips_as_pass(self):
        ok, msg = prop._run_command_check(
            REPO, {}, {"cmd": ["python", "-c", "print('OK (skipped=1)')"], "timeout": 30},
        )
        self.assertFalse(ok)
        self.assertIn("skip-as-pass is forbidden", msg)

    def test_template_and_cli_exit_codes(self):
        tpl = prop.render_finding_template(prop.DEFAULT_ROWS, "BC01", "PR1099", "codex", "antigravity")
        self.assertIn("PR1099", tpl)
        self.assertIn("BC01", tpl)
        self.assertIn("properties.csv", tpl)
        self.assertIn("mutants.csv", tpl)
        self.assertIn("findings.csv", tpl)
        with self.assertRaises(ValueError):
            prop.render_finding_template(prop.DEFAULT_ROWS, "NOPE", "PR1", "a", "b")

        # CLI check exits 0 on live repo
        buf = io.StringIO()
        old_out = sys.stdout
        try:
            sys.stdout = buf
            rc_chk = prop.main(["check", "--rows", prop.DEFAULT_ROWS, "--root", REPO])
            self.assertEqual(rc_chk, 0, buf.getvalue())
            rc_run = prop.main(["run", "--id", "P01", "--format", "json", "--rows", prop.DEFAULT_ROWS, "--root", REPO])
            self.assertEqual(rc_run, 0)
        finally:
            sys.stdout = old_out

        # CLI exits 1 on failure (non-existent property id -> 0 properties run)
        buf2 = io.StringIO()
        try:
            sys.stdout = buf2
            rc_fail = prop.main(["run", "--id", "P999", "--rows", prop.DEFAULT_ROWS, "--root", REPO])
            self.assertEqual(rc_fail, 1)
        finally:
            sys.stdout = old_out

    def test_verify_mutants_distinguishes_harness_self_test_from_product_property(self):
        """PR 1088 review fold: harness self-tests vs product-property evidence are explicitly distinguished."""
        tables = prop.load_all_rows(prop.DEFAULT_ROWS)
        by_id = {r["id"]: r for r in tables["properties.csv"][1]}
        self.assertEqual(prop._mutant_evidence_kind(by_id["P01"]), "harness-self-test")
        self.assertEqual(prop._mutant_evidence_kind(by_id["P03"]), "product-property")
        self.assertEqual(prop._mutant_evidence_kind(by_id["P09"]), "product-property")

        # Verify verify_mutants passes --suite running the selected property itself for product-property rows
        # and does not pass --suite (uses harness suite) for harness-self-test rows.
        calls = []
        orig_run = prop.subprocess.run

        class _FakeProc:
            returncode = 0
            stdout = "CAUGHT"
            stderr = ""

        def _fake_run(cmd, **kwargs):
            calls.append(cmd)
            return _FakeProc()

        try:
            prop.subprocess.run = _fake_run
            ok1, notes1 = prop.verify_mutants(prop.DEFAULT_ROWS, REPO, prop_id="P01")
            self.assertTrue(ok1, notes1)
            self.assertTrue(notes1[0].startswith("PASS [harness-self-test] P01 "), notes1)
            self.assertNotIn("--suite", calls[-1])

            ok2, notes2 = prop.verify_mutants(prop.DEFAULT_ROWS, REPO, prop_id="P09")
            self.assertTrue(ok2, notes2)
            self.assertTrue(notes2[0].startswith("PASS [product-property] P09 "), notes2)
            self.assertIn("--suite", calls[-1])
            suite_arg = calls[-1][calls[-1].index("--suite") + 1]
            self.assertIn("run --id P09", suite_arg)
            self.assertIn("--format check", suite_arg)
        finally:
            prop.subprocess.run = orig_run

        # Also check --format check outputs PASS / FAIL lines compatible with tools/mutate/run.py
        buf = io.StringIO()
        old_out = sys.stdout
        try:
            sys.stdout = buf
            rc_ok = prop.main(["run", "--id", "P09", "--format", "check", "--rows", prop.DEFAULT_ROWS, "--root", REPO])
            self.assertEqual(rc_ok, 0)
            self.assertIn("PASS P09:", buf.getvalue())
        finally:
            sys.stdout = old_out


if __name__ == "__main__":
    unittest.main()
