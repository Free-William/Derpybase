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
            with open(checks_p, "rb") as fh:
                orig = fh.read()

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

    def test_constant_empty_sort_is_not_invariant_success(self):
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "empty.py"), "w") as f:
                f.write("def group_keys(xs): return []\ndef held_last(xs): return []\n")
            for row in prop.load_all_rows()["properties.csv"][1]:
                if row["id"] in ("P01", "P02"):
                    with self.subTest(pid=row["id"]):
                        ok, _ = prop._run_permutation_invariant(
                            tmp, {"target_module": "empty.py"}, json.loads(row["spec_json"]))
                        self.assertFalse(ok)

    def test_g17_uses_declared_target_and_catches_both_halves(self):
        row = next(r for r in prop.load_all_rows()["properties.csv"][1] if r["id"] == "P10")
        spec = json.loads(row["spec_json"])
        with open(os.path.join(REPO, "modules/tasks/tasks.js"), encoding="utf-8") as f:
            src = f.read()
        with tempfile.TemporaryDirectory() as tmp:
            target = {"target_module": "changed.js"}
            for old, new, why in [
                ("clearInterval(S.playing)", "void 0", "lifecycle leak"),
                ("Copy was refused here", "Copied", "permission denial"),
            ]:
                with self.subTest(why=why):
                    self.assertIn(old, src)
                    with open(os.path.join(tmp, "changed.js"), "w", encoding="utf-8") as f:
                        f.write(src.replace(old, new))
                    ok, msg = prop._run_lifecycle_permission_pair(tmp, target, spec)
                    self.assertFalse(ok, msg)
                    self.assertIn(why, msg)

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

        suite_cmd = prop._build_product_suite_cmd(REPO, prop.DEFAULT_ROWS, os.path.join(REPO, "modules", "door"), "P09")
        self.assertIn("run --id P09", suite_cmd)
        self.assertIn("--format check", suite_cmd)
        self.assertIn("--skip-link-checks", suite_cmd)

        # --format check outputs PASS/FAIL for executed properties and INVALID (never FAIL) for validation errors
        buf = io.StringIO()
        old_out = sys.stdout
        try:
            sys.stdout = buf
            rc_ok = prop.main(["run", "--id", "P09", "--format", "check", "--rows", prop.DEFAULT_ROWS, "--root", REPO])
            self.assertEqual(rc_ok, 0)
            self.assertIn("PASS P09:", buf.getvalue())
        finally:
            sys.stdout = old_out

        # Validation error in --format check must emit INVALID (not FAIL) so tools/mutate classifies it as crash, not caught
        mutate_mod = prop._load_python_module(REPO, os.path.join("tools", "mutate", "run.py"))
        with tempfile.TemporaryDirectory() as tmp:
            _copy_rows(tmp)
            with open(os.path.join(tmp, "classes.csv"), "a", encoding="utf-8", newline="") as fh:
                fh.write("BC99,orphan,correctness,inv,python_inproc,active,*,PR999,test\n")
            buf_inv = io.StringIO()
            try:
                sys.stdout = buf_inv
                rc_inv = prop.main(["run", "--id", "P09", "--format", "check", "--rows", tmp, "--root", REPO])
                self.assertEqual(rc_inv, 1)
            finally:
                sys.stdout = old_out
            out_inv = buf_inv.getvalue()
            self.assertIn("INVALID PR4:", out_inv)
            self.assertNotIn("FAIL ", out_inv)
            self.assertEqual(mutate_mod.verdict(rc_inv, out_inv), "crash")

    def test_verify_mutants_executes_property_survives_noop_and_adapts_legacy_mutants_csv(self):
        """PR 1088 review fold: product-property executes without PR3/PR5 false catch, no-op survives, legacy CSV works."""
        with tempfile.TemporaryDirectory() as tmp:
            # Mirror tools/mutate/run.py and tools/property-rows/properties.py inside temp repo
            os.makedirs(os.path.join(tmp, "tools", "mutate"), exist_ok=True)
            os.makedirs(os.path.join(tmp, "tools", "property-rows", "rows"), exist_ok=True)
            shutil.copyfile(os.path.join(REPO, "tools", "mutate", "run.py"),
                            os.path.join(tmp, "tools", "mutate", "run.py"))
            shutil.copyfile(os.path.join(REPO, "tools", "property-rows", "properties.py"),
                            os.path.join(tmp, "tools", "property-rows", "properties.py"))
            shutil.copyfile(os.path.join(prop.DEFAULT_ROWS, "checks.csv"),
                            os.path.join(tmp, "tools", "property-rows", "rows", "checks.csv"))

            # Product module using legacy (id,file,find,replace,what_breaks) schema like modules/door/mutants.csv
            os.makedirs(os.path.join(tmp, "fake_mod"), exist_ok=True)
            with open(os.path.join(tmp, "fake_mod", "guard.py"), "w", encoding="utf-8", newline="\n") as fh:
                fh.write("def allow(ok):\n    return 'yes' if ok else 'no'\n")
            with open(os.path.join(tmp, "fake_mod", "mutants.csv"), "w", encoding="utf-8", newline="\n") as fh:
                fh.write(
                    "id,file,find,replace,what_breaks\n"
                    "M1,guard.py,\"    return 'yes' if ok else 'no'\",\"    return 'yes'\",real regression broken guard\n"
                    "M2,guard.py,\"    return 'yes' if ok else 'no'\",\"    return 'yes' if bool(ok) else 'no'\",noop behavior preserving edit\n"
                )

            rows_dir = os.path.join(tmp, "tools", "property-rows", "rows")
            with open(os.path.join(rows_dir, "classes.csv"), "w", encoding="utf-8", newline="\n") as fh:
                fh.write(
                    "id,class,category,invariant,harness_kind,status,when_paths,origin_pr,why\n"
                    "BC01,guard_class,security,guard denies false,python_inproc,active,fake_mod/*,PR1,test\n"
                )
            spec = json.dumps({"func": "allow", "cases": [{"args": [True], "expect": "yes"}, {"args": [False], "expect": "no"}]})
            with open(os.path.join(rows_dir, "properties.csv"), "w", encoding="utf-8", newline="\n") as fh:
                w = csv.writer(fh, lineterminator="\n")
                w.writerow(prop.ROW_SCHEMAS["properties.csv"])
                w.writerow(["P01", "BC01", "Real regression", "fake_mod/guard.py", "boundary_matrix", spec,
                            "fake_mod", "real regression broken guard", "PR1", "catches broken guard"])
                w.writerow(["P02", "BC01", "Noop edit", "fake_mod/guard.py", "boundary_matrix", spec,
                            "fake_mod", "noop behavior preserving edit", "PR1", "must survive behavior preserving edit"])
            with open(os.path.join(rows_dir, "findings.csv"), "w", encoding="utf-8", newline="\n") as fh:
                w = csv.writer(fh, lineterminator="\n")
                w.writerow(prop.ROW_SCHEMAS["findings.csv"])
                w.writerow(["F01", "2026-12-24", "PR1", "codex", "antigravity", "BC01", "P01",
                            "fake_mod", "real regression broken guard", "closed", "guard bug"])

            # 1. Real regression mutant on legacy CSV is genuinely caught by P01 executing
            ok_real, notes_real = prop.verify_mutants(rows_dir=rows_dir, repo_root=tmp, prop_id="P01")
            self.assertTrue(ok_real, notes_real)
            self.assertTrue(notes_real[0].startswith("PASS [product-property] P01 "), notes_real)

            # 2. Behavior-preserving edit of the EXACT SAME linked line MUST SURVIVE (never false-caught by PR3/PR5!)
            ok_noop, notes_noop = prop.verify_mutants(rows_dir=rows_dir, repo_root=tmp, prop_id="P02")
            self.assertFalse(ok_noop, notes_noop)
            self.assertIn("SURVIVED", notes_noop[0], notes_noop)

    def test_p03_three_way_syntax_spacing_and_real_regression(self):
        """PR 1088 recheck fold: malformed syntax crashes (INVALID), harmless spacing survives, only real regression catches."""
        mutate_mod = prop._load_python_module(REPO, os.path.join("tools", "mutate", "run.py"))
        with tempfile.TemporaryDirectory() as tmp:
            # Stage the real P03 product module (modules/data-io/readers.py) and its minimal dependency closure.
            copy_files = [
                ("tools", "mutate", "run.py"),
                ("tools", "property-rows", "properties.py"),
                ("tools", "property-rows", "rows", "checks.csv"),
                ("modules", "data-io", "readers.py"),
                ("modules", "data-io", "io_core.py"),
                ("modules", "data-io", "mutants.csv"),
                ("modules", "data-io", "mutate.csv"),
                ("semantic-layer", "rowkit", "rowkit.py"),
                ("semantic-layer", "rowkit", "types.csv"),
                ("semantic-layer", "rowkit", "typemaps.csv"),
                ("semantic-layer", "rowkit", "typemap_index.csv"),
                ("semantic-layer", "rowkit", "typemap_losses.csv"),
                ("kernel", "derpybase_mini.py"),
            ]
            # the kernel's rule rows are read when io_core imports (kernel v0.3.7, PR 1168): stage them all
            copy_files += [("kernel", "rows", n) for n in sorted(os.listdir(os.path.join(REPO, "kernel", "rows")))]
            for parts in copy_files:
                src = os.path.join(REPO, *parts)
                dst = os.path.join(tmp, *parts)
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copyfile(src, dst)

            # Copy the real P03 / BC02 rows into the staged rows directory.
            tables = prop.load_all_rows(prop.DEFAULT_ROWS)
            p03 = [r for r in tables["properties.csv"][1] if r["id"] == "P03"][0]
            bc02 = [r for r in tables["classes.csv"][1] if r["id"] == p03["class_id"]][0]
            f_p03 = [r for r in tables["findings.csv"][1] if r["property_id"] == "P03"]
            rows_dir = os.path.join(tmp, "tools", "property-rows", "rows")
            for name, recs in (("classes.csv", [bc02]), ("properties.csv", [p03]), ("findings.csv", f_p03)):
                cols = prop.ROW_SCHEMAS[name]
                with open(os.path.join(rows_dir, name), "w", encoding="utf-8", newline="\n") as fh:
                    w = csv.DictWriter(fh, fieldnames=cols, lineterminator="\n")
                    w.writeheader()
                    w.writerows(recs)

            mutants, err = prop.load_mutants_table(tmp, "modules/data-io")
            self.assertIsNone(err, err)
            p03_mut = [m for m in mutants if p03["mutant_pattern"] in m["why"]][0]
            self.assertIn("if len", p03_mut["old"])

            mut_folder = os.path.join(tmp, "modules", "data-io")
            suite_cmd = prop._build_product_suite_cmd(tmp, rows_dir, mut_folder, "P03")

            # 1. Malformed syntax edit -> INVALID (crash, NOT caught)
            syntax_mut = dict(p03_mut, new=p03_mut["old"].replace("if len", "if @len", 1), why="malformed syntax")
            v_syn, out_syn = prop._run_mutant_in_mirror(mutate_mod, tmp, "modules/data-io", syntax_mut, suite_cmd, 60.0)
            self.assertEqual(v_syn, "crash", out_syn)
            self.assertIn("INVALID P03:", out_syn)
            self.assertIn("ModuleLoadError", out_syn)
            self.assertIn("SyntaxError", out_syn)
            self.assertFalse(prop._suite_has_property_status(out_syn, "P03", "FAIL"), out_syn)

            # 2. Harmless spacing edit -> PASS (survived, NOT caught)
            space_mut = dict(p03_mut, new=p03_mut["old"].replace("if len", "if  len", 1), why="harmless spacing")
            v_spc, out_spc = prop._run_mutant_in_mirror(mutate_mod, tmp, "modules/data-io", space_mut, suite_cmd, 60.0)
            self.assertEqual(v_spc, "survived", out_spc)
            self.assertTrue(prop._suite_has_property_status(out_spc, "P03", "PASS"), out_spc)

            # 3. Actual duplicate-header regression -> FAIL (caught)
            v_real, out_real = prop._run_mutant_in_mirror(mutate_mod, tmp, "modules/data-io", p03_mut, suite_cmd, 60.0)
            self.assertEqual(v_real, "caught", out_real)
            self.assertTrue(prop._suite_has_property_status(out_real, "P03", "FAIL"), out_real)

    def test_module_load_import_error_emits_invalid_and_nonzero_exit(self):
        """Module import failures emit INVALID (never FAIL) and exit nonzero so tools/mutate classifies as crash."""
        mutate_mod = prop._load_python_module(REPO, os.path.join("tools", "mutate", "run.py"))
        with tempfile.TemporaryDirectory() as tmp:
            os.makedirs(os.path.join(tmp, "broken_mod"), exist_ok=True)
            with open(os.path.join(tmp, "broken_mod", "bad.py"), "w", encoding="utf-8", newline="\n") as fh:
                fh.write("import nonexistent_module_w15_probe_xyz\ndef f(x):\n    return x\n")
            rows_dir = os.path.join(tmp, "rows")
            os.makedirs(rows_dir, exist_ok=True)
            shutil.copyfile(os.path.join(prop.DEFAULT_ROWS, "checks.csv"), os.path.join(rows_dir, "checks.csv"))
            with open(os.path.join(rows_dir, "classes.csv"), "w", encoding="utf-8", newline="\n") as fh:
                fh.write(
                    "id,class,category,invariant,harness_kind,status,when_paths,origin_pr,why\n"
                    "BC01,load_class,correctness,inv,python_inproc,active,broken_mod/*,PR1,test\n"
                )
            with open(os.path.join(rows_dir, "properties.csv"), "w", encoding="utf-8", newline="\n") as fh:
                w = csv.writer(fh, lineterminator="\n")
                w.writerow(prop.ROW_SCHEMAS["properties.csv"])
                w.writerow(["P01", "BC01", "Import fail", "broken_mod/bad.py", "boundary_matrix",
                            json.dumps({"func": "f", "cases": [{"args": [1], "expect": 1}]}),
                            "broken_mod", "pat", "PR1", "test"])
            with open(os.path.join(rows_dir, "findings.csv"), "w", encoding="utf-8", newline="\n") as fh:
                w = csv.writer(fh, lineterminator="\n")
                w.writerow(prop.ROW_SCHEMAS["findings.csv"])

            report = prop.run_properties(rows_dir=rows_dir, repo_root=tmp, prop_id="P01", check_mutant_links=False)
            self.assertFalse(report["ok"])
            self.assertEqual(report["verdict"], "INVALID")
            self.assertEqual(report["results"][0]["status"], "INVALID")
            self.assertIn("ModuleLoadError", report["results"][0]["detail"])

            buf = io.StringIO()
            old_out = sys.stdout
            try:
                sys.stdout = buf
                rc = prop.main(["run", "--id", "P01", "--format", "check", "--skip-link-checks",
                                "--rows", rows_dir, "--root", tmp])
            finally:
                sys.stdout = old_out
            out = buf.getvalue()
            self.assertEqual(rc, 1)
            self.assertIn("INVALID P01: ModuleLoadError:", out)
            self.assertNotIn("FAIL P01:", out)
            self.assertEqual(mutate_mod.verdict(rc, out), "crash")


if __name__ == "__main__":
    unittest.main()
