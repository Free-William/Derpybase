# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Tests for W08: contrast and guard checks as deterministic tests (T20, T21, G12).

Written before implementation so every check and planted failure is witnessed.
  python -m unittest modules/determinism/test_contrast_guards.py
"""
import csv
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import contrast_guards as CG  # noqa: E402


class ContrastAndGuards(unittest.TestCase):
    def test_shipped_rows_and_guards_pass(self):
        report = CG.run_all(repo=REPO)
        self.assertTrue(report["ok"], report["failures"])
        self.assertEqual(report["failures"], [])
        self.assertGreaterEqual(report["checks_run"], 500)
        # T21: model guard audits are dropped whenever guard tests run.
        self.assertFalse(report["policy"]["model_guard_audit"])
        # T20 / G12: optional legibility note is allowed only after numbers pass.
        self.assertEqual(report["policy"]["model_legibility_note"], "optional")

    def test_suite_look_contrast_rejects_low_ratio(self):
        with tempfile.TemporaryDirectory() as tmp:
            looks = os.path.join(tmp, "looks.csv")
            with open(looks, "w", newline="", encoding="utf-8") as f:
                w = csv.writer(f, lineterminator="\n")
                w.writerow(["id", "title", "about", "menu", "ease", "ms", "vars"])
                # #bbbbbb on #ffffff is 1.92:1 (< 4.5:1)
                w.writerow([
                    "washed", "Washed", "low contrast", "list", "linear", "180",
                    "--bg:#ffffff;--ink:#bbbbbb;--sub:#555555;--card:#ffffff;--acc:#2a5bd7;--acc2:#c2410c",
                ])
            rule = {
                "id": "CG01", "kind": "contrast", "source": looks,
                "format": "css_vars", "look_col": "id",
                "fg": "--ink|--sub|--acc|--acc2", "bg": "--bg|--card",
                "min_ratio": "4.5", "scope": "suite_looks",
            }
            checks, fails = CG.check_rule(rule, repo=tmp)
            self.assertEqual(checks, 8)
            self.assertEqual(len(fails), 2)
            self.assertTrue(all(x["rule_id"] == "CG01" and x["look"] == "washed" for x in fails))
            self.assertTrue(all(x["ratio"] < 4.5 for x in fails))

    def test_suite_palette_contrast_rejects_low_mark_ratio(self):
        with tempfile.TemporaryDirectory() as tmp:
            looks = os.path.join(tmp, "looks.csv")
            palettes = os.path.join(tmp, "palettes.csv")
            with open(looks, "w", newline="", encoding="utf-8") as f:
                w = csv.writer(f, lineterminator="\n")
                w.writerow(["id", "vars"])
                w.writerow(["desk", "--bg:#f6f5f1;--card:#ffffff"])
            with open(palettes, "w", newline="", encoding="utf-8") as f:
                w = csv.writer(f, lineterminator="\n")
                w.writerow(["look", "role", "colors"])
                # #e5e5e5 on #ffffff is 1.26:1 (< 3.0:1)
                w.writerow(["desk", "cat", "#2a5bd7|#e5e5e5"])
            rule = {
                "id": "CG02", "kind": "contrast", "source": f"{palettes}|{looks}",
                "format": "palette_on_look", "look_col": "look",
                "fg": "cat", "bg": "--card|--bg",
                "min_ratio": "3.0", "scope": "suite_palettes",
            }
            checks, fails = CG.check_rule(rule, repo=tmp)
            self.assertEqual(checks, 4)
            self.assertEqual(len(fails), 2)
            self.assertTrue(all("#e5e5e5" in x["pair"] for x in fails))

    def test_kv_theme_table_rejects_bad_pair_and_invalid_hex(self):
        with tempfile.TemporaryDirectory() as tmp:
            looks = os.path.join(tmp, "looks.csv")
            with open(looks, "w", newline="", encoding="utf-8") as f:
                w = csv.writer(f, lineterminator="\n")
                w.writerow(["look", "var", "value"])
                w.writerow(["badtheme", "f-ink", "#cccccc"])
                w.writerow(["badtheme", "f-panel", "#ffffff"])
                w.writerow(["badtheme", "f-accent", "not-a-hex"])
            rule = {
                "id": "CG03", "kind": "contrast", "source": looks,
                "format": "kv_table", "look_col": "look",
                "fg": "f-ink:f-panel|f-accent:f-panel", "bg": "",
                "min_ratio": "4.5", "scope": "feel_looks",
            }
            checks, fails = CG.check_rule(rule, repo=tmp)
            self.assertEqual(checks, 2)
            self.assertEqual(len(fails), 2)
            self.assertTrue(any("not-a-hex" in x["detail"] for x in fails))

    def test_engine_guards_catch_flash_rate_and_calm_mode_breach(self):
        with tempfile.TemporaryDirectory() as tmp:
            rows_dir = os.path.join(tmp, "rows")
            shutil.copytree(os.path.join(REPO, "semantic-layer", "ux", "engines", "rows"), rows_dir)
            eff_path = os.path.join(rows_dir, "effects.csv")
            with open(eff_path, newline="", encoding="utf-8") as f:
                rows = list(csv.DictReader(f))
                head = list(rows[0].keys())
            # Plant two breaches: G01 pulse_hz > 3 and looping pulse_hz with calm_mode=static
            rows[0]["pulse_hz"] = "4.0"
            rows[0]["calm_mode"] = "static"
            with open(eff_path, "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=head, lineterminator="\n")
                w.writeheader()
                w.writerows(rows)
            rule = {
                "id": "GG01", "kind": "engine_guards",
                "source": f"{os.path.join(rows_dir, 'guards.csv')}|{eff_path}",
                "format": "engines_guards", "look_col": "look",
                "fg": "", "bg": "", "min_ratio": "0", "scope": "engines_effects",
            }
            checks, fails = CG.check_rule(rule, repo=tmp)
            self.assertGreater(checks, 0)
            details = " ".join(x["detail"] for x in fails)
            self.assertIn("G01", details)
            self.assertIn("G03-calm", details)

    def test_engine_guards_reject_missing_g01_and_empty_tables(self):
        with tempfile.TemporaryDirectory() as tmp:
            rows_dir = os.path.join(tmp, "rows")
            shutil.copytree(os.path.join(REPO, "semantic-layer", "ux", "engines", "rows"), rows_dir)
            guards_path = os.path.join(rows_dir, "guards.csv")
            eff_path = os.path.join(rows_dir, "effects.csv")
            # Remove G01 and plant a 5 Hz pulse: GG01 must still fail on missing G01 guard coverage.
            with open(guards_path, newline="", encoding="utf-8") as f:
                g_rows = list(csv.DictReader(f))
                g_head = list(g_rows[0].keys())
            with open(guards_path, "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=g_head, lineterminator="\n")
                w.writeheader()
                w.writerows([r for r in g_rows if r["id"] != "G01"])
            with open(eff_path, newline="", encoding="utf-8") as f:
                e_rows = list(csv.DictReader(f))
                e_head = list(e_rows[0].keys())
            e_rows[0]["pulse_hz"] = "5.0"
            e_rows[0]["calm_mode"] = "off"
            with open(eff_path, "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=e_head, lineterminator="\n")
                w.writeheader()
                w.writerows(e_rows)
            gg01 = next(r for r in CG.load_rules() if r["id"] == "GG01")
            rule = dict(gg01, source=f"{guards_path}|{eff_path}")
            checks, fails = CG.check_rule(rule, repo=tmp)
            self.assertGreater(checks, 0)
            details = " ".join(x["detail"] for x in fails)
            self.assertIn("G01", details)

            # Empty guards table must be rejected outright.
            with open(guards_path, "w", newline="", encoding="utf-8") as f:
                csv.DictWriter(f, fieldnames=g_head, lineterminator="\n").writeheader()
            _, empty_g_fails = CG.check_rule(rule, repo=tmp)
            self.assertTrue(any("guards table is empty" in x["detail"] for x in empty_g_fails))

            # Empty effects table must also be rejected.
            with open(guards_path, "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=g_head, lineterminator="\n")
                w.writeheader()
                w.writerows(g_rows)
            with open(eff_path, "w", newline="", encoding="utf-8") as f:
                csv.DictWriter(f, fieldnames=e_head, lineterminator="\n").writeheader()
            _, empty_e_fails = CG.check_rule(rule, repo=tmp)
            self.assertTrue(any("effects table is empty" in x["detail"] for x in empty_e_fails))

    def test_engine_guards_reject_column_substitution_reordering_and_kind_drift(self):
        with tempfile.TemporaryDirectory() as tmp:
            rows_dir = os.path.join(tmp, "rows")
            shutil.copytree(os.path.join(REPO, "semantic-layer", "ux", "engines", "rows"), rows_dir)
            guards_path = os.path.join(rows_dir, "guards.csv")
            eff_path = os.path.join(rows_dir, "effects.csv")
            with open(guards_path, newline="", encoding="utf-8") as f:
                g_rows = list(csv.DictReader(f))
                g_head = list(g_rows[0].keys())
            with open(eff_path, newline="", encoding="utf-8") as f:
                e_rows = list(csv.DictReader(f))
                e_head = list(e_rows[0].keys())

            # 5 Hz pulse with calm_mode=off on desk/bar: fails with shipped guards (G01 over 3).
            e_rows[0]["pulse_hz"] = "5.0"
            e_rows[0]["calm_mode"] = "off"
            with open(eff_path, "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=e_head, lineterminator="\n")
                w.writeheader()
                w.writerows(e_rows)
            gg01 = next(r for r in CG.load_rules() if r["id"] == "GG01")
            rule = dict(gg01, source=f"{guards_path}|{eff_path}")
            _, shipped_fails = CG.check_rule(rule, repo=tmp)
            self.assertTrue(any("G01" in x["detail"] and "over 3" in x["detail"] for x in shipped_fails), shipped_fails)

            # Exact review repro: redirect G01.columns from pulse_hz to trail_speed while keeping 5 Hz pulse.
            # G02 still mentions pulse_hz, so set-union coverage alone missed this; binding check must catch it.
            redirected = [dict(r, columns="trail_speed") if r["id"] == "G01" else dict(r) for r in g_rows]
            with open(guards_path, "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=g_head, lineterminator="\n")
                w.writeheader()
                w.writerows(redirected)
            _, sub_fails = CG.check_rule(rule, repo=tmp)
            self.assertTrue(
                any(x["look"] == "G01" and "pulse_hz" in x["detail"] and "trail_speed" in x["detail"] for x in sub_fails),
                sub_fails,
            )

            # Ordered column swap on G06 (rebound_damp|rebound_stiff|rebound_kick) must fail binding check.
            reordered = [
                dict(r, columns="rebound_damp|rebound_stiff|rebound_kick") if r["id"] == "G06" else dict(r)
                for r in g_rows
            ]
            with open(guards_path, "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=g_head, lineterminator="\n")
                w.writeheader()
                w.writerows(reordered)
            _, order_fails = CG.check_rule(rule, repo=tmp)
            self.assertTrue(any(x["look"] == "G06" and "guard_binding" == x["pair"] for x in order_fails), order_fails)

            # Changing G01.kind from max to not_between must also fail binding check.
            wrong_kind = [dict(r, kind="not_between", limit="0.15-0.3") if r["id"] == "G01" else dict(r) for r in g_rows]
            with open(guards_path, "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=g_head, lineterminator="\n")
                w.writeheader()
                w.writerows(wrong_kind)
            _, kind_fails = CG.check_rule(rule, repo=tmp)
            self.assertTrue(
                any(x["look"] == "G01" and "kind max" in x["detail"] and "not_between" in x["detail"] for x in kind_fails),
                kind_fails,
            )

    def test_engine_guards_reject_nonfinite_and_weakened_limits_while_allowing_tighter_bounds(self):
        with tempfile.TemporaryDirectory() as tmp:
            rows_dir = os.path.join(tmp, "rows")
            shutil.copytree(os.path.join(REPO, "semantic-layer", "ux", "engines", "rows"), rows_dir)
            guards_path = os.path.join(rows_dir, "guards.csv")
            eff_path = os.path.join(rows_dir, "effects.csv")
            with open(guards_path, newline="", encoding="utf-8") as f:
                g_rows = list(csv.DictReader(f))
                g_head = list(g_rows[0].keys())
            with open(eff_path, newline="", encoding="utf-8") as f:
                e_rows = list(csv.DictReader(f))
                e_head = list(e_rows[0].keys())

            gg01 = next(r for r in CG.load_rules() if r["id"] == "GG01")
            rule = dict(gg01, source=f"{guards_path}|{eff_path}")

            def write_csv(path, head, rows):
                with open(path, "w", newline="", encoding="utf-8") as f:
                    w = csv.DictWriter(f, fieldnames=head, lineterminator="\n")
                    w.writeheader()
                    w.writerows(rows)

            # Tighter valid bounds remain accepted on shipped effects.csv.
            tighter = []
            for r in g_rows:
                rr = dict(r)
                if rr["id"] == "G01":
                    rr["limit"] = "2.5"
                elif rr["id"] == "G02":
                    rr["limit"] = "0.1-0.32"
                elif rr["id"] == "G09b":
                    rr["limit"] = "1-1.24"
                elif rr["id"] == "G09c":
                    rr["limit"] = "0.9-1"
                tighter.append(rr)
            write_csv(guards_path, g_head, tighter)
            _, tight_fails = CG.check_rule(rule, repo=tmp)
            self.assertEqual(tight_fails, [], tight_fails)

            # 5 Hz pulse with calm_mode=off: every mutation (3, NaN, inf, -inf, 30, 3.1, bad text) must fail.
            bad_eff = [dict(r) for r in e_rows]
            bad_eff[0]["pulse_hz"] = "5"
            bad_eff[0]["calm_mode"] = "off"
            write_csv(eff_path, e_head, bad_eff)
            for limit, expect_substr in (
                ("3", "over 3"),
                ("2.5", "over 2.5"),
                ("NaN", "not a finite number"),
                ("inf", "not a finite number"),
                ("-inf", "not a finite number"),
                ("30", "exceeds maximum permitted ceiling 3"),
                ("3.1", "exceeds maximum permitted ceiling 3"),
                ("bad", "not a finite number"),
            ):
                with self.subTest(g01_limit=limit):
                    mutated = [dict(r, limit=limit) if r["id"] == "G01" else dict(r) for r in g_rows]
                    write_csv(guards_path, g_head, mutated)
                    _, fails = CG.check_rule(rule, repo=tmp)
                    self.assertTrue(
                        any("G01" in (x["look"] + " " + x["detail"]) and expect_substr in x["detail"] for x in fails),
                        (limit, fails),
                    )

            # Restore shipped effects and verify weakened/nonfinite bounds on range/other guards also fail.
            write_csv(eff_path, e_head, e_rows)
            for gid, bad_limit, expect_substr in (
                ("G02", "0.2-0.25", "does not cover required 0.15-0.3"),
                ("G02", "0.3-0.15", "inverted bounds"),
                ("G02", "0.15-NaN", "nonfinite bound"),
                ("G06", "500", "exceeds maximum permitted ceiling 250"),
                ("G06", "inf", "not a finite number"),
                ("G09a", "0.9", "exceeds maximum permitted ceiling 0.6"),
                ("G09b", "1-1.5", "widens permitted 1-1.25"),
                ("G09c", "0.5-1", "widens permitted 0.85-1"),
            ):
                with self.subTest(gid=gid, bad_limit=bad_limit):
                    mutated = [dict(r, limit=bad_limit) if r["id"] == gid else dict(r) for r in g_rows]
                    write_csv(guards_path, g_head, mutated)
                    _, fails = CG.check_rule(rule, repo=tmp)
                    self.assertTrue(
                        any(x["look"] == gid and x["pair"] == "guard_limit" and expect_substr in x["detail"] for x in fails),
                        (gid, bad_limit, fails),
                    )

            # Nonfinite effect values (NaN / inf) must also fail rather than silently bypassing float comparisons.
            write_csv(guards_path, g_head, g_rows)
            for bad_val in ("NaN", "inf"):
                with self.subTest(effect_pulse_hz=bad_val):
                    nan_eff = [dict(r) for r in e_rows]
                    nan_eff[0]["pulse_hz"] = bad_val
                    write_csv(eff_path, e_head, nan_eff)
                    _, fails = CG.check_rule(rule, repo=tmp)
                    self.assertTrue(any(x["pair"] == "effect_value" and "pulse_hz" in x["detail"] for x in fails), fails)

    def test_feel_library_guards_catch_label_glow_and_moving_reduced_form(self):
        with tempfile.TemporaryDirectory() as tmp:
            lib_rows = os.path.join(tmp, "rows")
            shutil.copytree(os.path.join(REPO, "semantic-layer", "ux", "feel", "library", "rows"), lib_rows)
            # Breach G08: remove glow from label's never list
            el_path = os.path.join(lib_rows, "elements.csv")
            with open(el_path, newline="", encoding="utf-8") as f:
                el_rows = list(csv.DictReader(f))
                el_head = list(el_rows[0].keys())
            for r in el_rows:
                if r["element"] == "label":
                    r["never"] = " ".join(tok for tok in r["never"].split() if tok != "glow")
            with open(el_path, "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=el_head, lineterminator="\n")
                w.writeheader()
                w.writerows(el_rows)
            # Breach G04: put a moving channel (lift) into a pattern's reduced form
            pat_path = os.path.join(lib_rows, "patterns.csv")
            with open(pat_path, newline="", encoding="utf-8") as f:
                pat_rows = list(csv.DictReader(f))
                pat_head = list(pat_rows[0].keys())
            pat_rows[0]["reduced"] = "lift=4"
            with open(pat_path, "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=pat_head, lineterminator="\n")
                w.writeheader()
                w.writerows(pat_rows)
            rule = {
                "id": "GG02", "kind": "feel_guards",
                "source": f"{os.path.join(lib_rows, 'guards.csv')}|{pat_path}",
                "format": "feel_library_guards", "look_col": "pattern",
                "fg": "G01..G16", "bg": "", "min_ratio": "0", "scope": "feel_library",
            }
            checks, fails = CG.check_rule(rule, repo=tmp, run_node=False)
            self.assertGreater(checks, 0)
            details = " ".join(x["detail"] for x in fails)
            self.assertIn("G08", details)
            self.assertIn("G04", details)

    def test_policy_blocks_model_legibility_note_when_any_check_fails(self):
        policy_bad = CG.audit_policy(ok=False, failure_count=2)
        self.assertFalse(policy_bad["model_guard_audit"])
        self.assertEqual(policy_bad["model_legibility_note"], "blocked_until_pass")
        policy_ok = CG.audit_policy(ok=True, failure_count=0)
        self.assertFalse(policy_ok["model_guard_audit"])
        self.assertEqual(policy_ok["model_legibility_note"], "optional")

    def test_rules_row_table_has_required_columns_and_unique_ids(self):
        rules = CG.load_rules()
        self.assertGreaterEqual(len(rules), 7)
        ids = [r["id"] for r in rules]
        self.assertEqual(len(ids), len(set(ids)))
        for r in rules:
            self.assertTrue(r["replaces_audit"].strip(), r["id"])
            self.assertTrue(r["why"].strip(), r["id"])

    def test_empty_theme_table_and_wide_table_and_loop_hz_breaches(self):
        with tempfile.TemporaryDirectory() as tmp:
            empty_csv = os.path.join(tmp, "empty.csv")
            with open(empty_csv, "w", newline="", encoding="utf-8") as f:
                csv.writer(f, lineterminator="\n").writerow(["id", "vars"])
            _, fails = CG.check_rule({
                "id": "CG99", "kind": "contrast", "source": empty_csv,
                "format": "css_vars", "look_col": "id",
                "fg": "--ink", "bg": "--bg", "min_ratio": "4.5", "scope": "empty",
            }, repo=tmp)
            self.assertEqual(len(fails), 1)

            wide_csv = os.path.join(tmp, "wide.csv")
            with open(wide_csv, "w", newline="", encoding="utf-8") as f:
                w = csv.writer(f, lineterminator="\n")
                w.writerow(["look_id", "bg_canvas", "ink_muted"])
                # 4.23:1 fails AA body 4.5:1
                w.writerow(["warm", "#f6f1e7", "#64748b"])
            checks, wfails = CG.check_rule({
                "id": "CG98", "kind": "contrast", "source": wide_csv,
                "format": "wide_table", "look_col": "look_id",
                "fg": "ink_muted", "bg": "bg_canvas", "min_ratio": "4.5", "scope": "wide",
            }, repo=tmp)
            self.assertEqual(checks, 1)
            self.assertEqual(len(wfails), 1)
            self.assertLess(wfails[0]["ratio"], 4.5)

            lib_rows = os.path.join(tmp, "rows")
            shutil.copytree(os.path.join(REPO, "semantic-layer", "ux", "feel", "library", "rows"), lib_rows)
            pat_path = os.path.join(lib_rows, "patterns.csv")
            with open(pat_path, newline="", encoding="utf-8") as f:
                pat_rows = list(csv.DictReader(f))
                pat_head = list(pat_rows[0].keys())
            pat_rows[0]["repeat"] = "loop 4Hz"
            pat_rows[0]["calm"] = "same"
            pat_rows[1]["repeat"] = "loop 0.2Hz"
            pat_rows[1]["calm"] = "off"
            with open(pat_path, "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=pat_head, lineterminator="\n")
                w.writeheader()
                w.writerows(pat_rows)
            _, pfails = CG.check_rule({
                "id": "GG02", "kind": "feel_guards",
                "source": f"{os.path.join(lib_rows, 'guards.csv')}|{pat_path}",
                "format": "feel_library_guards", "look_col": "pattern",
                "fg": "G01..G16", "bg": "", "min_ratio": "0", "scope": "feel_library",
            }, repo=tmp, run_node=False)
            joined = " ".join(x["detail"] for x in pfails)
            self.assertIn("G01", joined)
            self.assertIn("G02", joined)
            self.assertIn("G03", joined)

    def test_cli_exit_codes(self):
        self.assertEqual(CG.main(["--no-node"]), 0)
        with tempfile.TemporaryDirectory() as tmp:
            bad_rules = os.path.join(tmp, "rules.csv")
            empty_csv = os.path.join(tmp, "empty.csv")
            with open(empty_csv, "w", newline="", encoding="utf-8") as f:
                csv.writer(f, lineterminator="\n").writerow(["id", "vars"])
            with open(bad_rules, "w", newline="", encoding="utf-8") as f:
                w = csv.writer(f, lineterminator="\n")
                w.writerow(["id", "kind", "source", "format", "look_col", "fg", "bg", "min_ratio", "scope", "replaces_audit", "why"])
                w.writerow(["CG99", "contrast", empty_csv, "css_vars", "id", "--ink", "--bg", "4.5", "empty", "audit", "why"])
            self.assertEqual(CG.main(["--rules", bad_rules, "--repo", tmp, "--no-node"]), 1)


if __name__ == "__main__":
    unittest.main()
