# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Unit tests for modules/definition-asks (B20: The definition asks)."""
import copy
import json
import os
import sys
import shutil
import subprocess
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import asks  # noqa: E402


class TestDefinitionAsks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.store = asks.load_store()

    def test_neutral_initial_analysis_no_preferred_answer(self):
        an = asks.analyze_revision(self.store, "came-twice-may", 1)
        self.assertIsNone(an["preferred_rule"])
        self.assertEqual([r["rule_id"] for r in an["rules"]], sorted(r["rule_id"] for r in an["rules"]))
        self.assertEqual(an["partition"]["always_in"], ["Ada"])
        self.assertEqual(an["partition"]["never_in"], ["Eli"])
        self.assertEqual(an["partition"]["depends"], ["Bo", "Cy", "Dee"])
        self.assertEqual(an["minimal_panels"], [["Bo", "Cy"]])
        self.assertEqual(an["holdout_cases"], ["Dee"])

    def test_exact_ex132_memberships_and_june_boundary(self):
        an = asks.analyze_revision(self.store, "came-twice-may", 1)
        self.assertEqual(an["members"]["exact_visits"], ["Ada", "Bo"])
        self.assertEqual(an["members"]["at_least_visits"], ["Ada", "Bo", "Cy", "Dee"])
        self.assertEqual(an["members"]["exact_days"], ["Ada", "Dee"])
        self.assertEqual(an["members"]["at_least_days"], ["Ada", "Cy", "Dee"])
        # Ada has a June 1 event which must be excluded by stop_exclusive=2026-06-01.
        self.assertIn("Ada", an["members"]["exact_visits"])
        self.assertIn("Ada", an["members"]["exact_days"])

    def test_equal_total_swap_detected_both_domains(self):
        an1 = asks.analyze_revision(self.store, "came-twice-may", 1)
        self.assertEqual(len(an1["equal_total_swaps"]), 1)
        sw1 = an1["equal_total_swaps"][0]
        self.assertEqual((sw1["rule_a"], sw1["rule_b"], sw1["count"]), ("exact_days", "exact_visits", 2))
        self.assertEqual(sw1["only_a"], ["Dee"])
        self.assertEqual(sw1["only_b"], ["Bo"])

        an2 = asks.analyze_revision(self.store, "plan-gold-renewals", 1)
        self.assertEqual(len(an2["equal_total_swaps"]), 1)
        sw2 = an2["equal_total_swaps"][0]
        self.assertEqual(sw2["count"], 3)
        self.assertEqual(sw2["only_a"], ["p18"])
        self.assertEqual(sw2["only_b"], ["p40"])

    def test_python_and_sqlite_agree_on_126_histories_and_rev2_consecutive(self):
        cc = asks.check_126_histories(self.store)
        self.assertEqual(cc["histories"], 126)
        self.assertEqual(cc["rule_pairs_separated"], 6)

        an2 = asks.analyze_revision(self.store, "came-twice-may", 2)
        self.assertEqual(an2["members"]["exact_consecutive_days"], ["Ada", "Dee"])
        self.assertEqual(an2["members"]["exact_days"], ["Ada", "Dee", "Fay"])
        # Cross-check consecutive-days explicitly on SQLite vs Python.
        rule = next(r for r in an2["rules"] if r["rule_id"] == "exact_consecutive_days")
        self.assertEqual(
            asks.evaluate_python(an2["ask"], an2["entities"], an2["events"], rule),
            asks.evaluate_sqlite(an2["ask"], an2["entities"], an2["events"], rule),
        )
        # Also test at_least consecutive days and exclude_weekends across both evaluators.
        extra_rule = asks.validate_rule({
            "ask_id": "came-twice-may",
            "rule_id": "at_least_consec_wknd",
            "label": "At least 2 consecutive days",
            "grain": "days",
            "comparison": "at_least",
            "threshold": "2",
            "consecutive_only": "1",
            "layer_filter": "register",
            "exclude_weekends": "0",
            "arrived_rev": "2",
        })
        py_c = asks.evaluate_python(an2["ask"], an2["entities"], an2["events"], extra_rule)
        sq_c = asks.evaluate_sqlite(an2["ask"], an2["entities"], an2["events"], extra_rule)
        self.assertEqual(py_c, sq_c)
        self.assertEqual(py_c, ["Ada", "Cy", "Dee"])

    def test_resolve_answers_and_unsure_keeps_open(self):
        an = asks.analyze_revision(self.store, "came-twice-may", 1)
        # No answers: all 4 open
        r0 = asks.resolve_answers(an, {})
        self.assertEqual(r0["status"], "open")
        self.assertEqual(len(r0["compatible_rules"]), 4)

        # Unsure eliminates nothing
        ru = asks.resolve_answers(an, {"Bo": "unsure", "Cy": "unsure"})
        self.assertEqual(ru["status"], "open")
        self.assertEqual(len(ru["compatible_rules"]), 4)

        # All four canonical answer pairs map uniquely to the four rules
        expected = {
            ("include", "exclude"): ("exact_visits", ["Ada", "Bo"], "exclude"),
            ("include", "include"): ("at_least_visits", ["Ada", "Bo", "Cy", "Dee"], "include"),
            ("exclude", "exclude"): ("exact_days", ["Ada", "Dee"], "include"),
            ("exclude", "include"): ("at_least_days", ["Ada", "Cy", "Dee"], "include"),
        }
        for (bo, cy), (rid, contacts, dee_pred) in expected.items():
            res = asks.resolve_answers(an, {"Bo": bo, "Cy": cy})
            self.assertEqual(res["status"], "settled")
            self.assertEqual(res["chosen_rule_id"], rid)
            self.assertEqual(res["contact_list"], contacts)
            self.assertEqual(res["holdout_predictions"]["Dee"], dee_pred)

        # None-fit escape hatch
        nf = asks.resolve_answers(an, {"Bo": "exclude", "Cy": "exclude"}, none_fit=True)
        self.assertEqual(nf["status"], "none_fit")
        self.assertEqual(nf["compatible_rules"], [])

    def test_adaptive_pivot_on_unsure(self):
        an = asks.analyze_revision(self.store, "came-twice-may", 1)
        # F02: Bo=unsure, Cy=exclude -> pivots to Dee, which settles both branches
        f02 = asks.resolve_answers(an, {"Bo": "unsure", "Cy": "exclude"})
        self.assertEqual(f02["status"], "open")
        self.assertEqual(f02["pivot_cases"], ["Dee"])
        self.assertFalse(f02["blocked_on_unsure"])
        self.assertEqual(
            asks.resolve_answers(an, {"Bo": "unsure", "Cy": "exclude", "Dee": "include"})["chosen_rule_id"],
            "exact_days",
        )
        self.assertEqual(
            asks.resolve_answers(an, {"Bo": "unsure", "Cy": "exclude", "Dee": "exclude"})["chosen_rule_id"],
            "exact_visits",
        )

        # F03: Bo=include, Cy=unsure -> pivots to Dee
        f03 = asks.resolve_answers(an, {"Bo": "include", "Cy": "unsure"})
        self.assertEqual(f03["pivot_cases"], ["Dee"])

        # F01: Bo=unsure, Cy=include -> no other row separates at_least_visits vs at_least_days
        f01 = asks.resolve_answers(an, {"Bo": "unsure", "Cy": "include"})
        self.assertEqual(f01["pivot_cases"], [])
        self.assertTrue(f01["blocked_on_unsure"])

    def test_rerun_reopens_on_collision_and_preserves_non_colliding_pick(self):
        # Saved dec-001 (exact_days) collides with exact_consecutive_days at Rev 2 -> reopens with witness Fay
        dec1 = next(d for d in self.store["decisions"] if d["decision_id"] == "dec-001")
        rr = asks.rerun_decision(self.store, dec1, 2)
        self.assertEqual(rr["rerun_state"], "reopened_by_new_interpretation")
        self.assertEqual(rr["reopen_witness"], "Fay")
        self.assertEqual(rr["replay_before_new_answer"]["compatible_rules"], ["exact_consecutive_days", "exact_days"])

        # Answering Fay=exclude switches to exact_consecutive_days
        rr_ex = asks.rerun_decision(self.store, dec1, 2, new_answers={"Fay": "exclude"})
        self.assertEqual(rr_ex["replay_after_new_answer"]["chosen_rule_id"], "exact_consecutive_days")
        self.assertEqual(rr_ex["replay_after_new_answer"]["contact_list"], ["Ada", "Dee"])

        # Answering Fay=include keeps exact_days and surfaces +Fay membership diff
        rr_in = asks.rerun_decision(self.store, dec1, 2, new_answers={"Fay": "include"})
        self.assertEqual(rr_in["replay_after_new_answer"]["chosen_rule_id"], "exact_days")
        self.assertEqual(rr_in["diff"]["added"], ["Fay"])

        # A decision that chose exact_visits (Bo=include, Cy=exclude) does NOT collide with exact_consecutive_days
        dec_visits = asks.build_decision_row(
            self.store, "came-twice-may", 1, "tester", {"Bo": "include", "Cy": "exclude"},
        )
        rr_v = asks.rerun_decision(self.store, dec_visits, 2)
        self.assertEqual(rr_v["rerun_state"], "still_settled_membership_changed")
        self.assertEqual(rr_v["replay_before_new_answer"]["chosen_rule_id"], "exact_visits")
        self.assertEqual(rr_v["diff"]["added"], ["Fay"])

    def test_rejection_survives_cli_preview_write_and_reload(self):
        with tempfile.TemporaryDirectory() as tmp:
            rows = shutil.copytree(asks.ROWS_DIR, os.path.join(tmp, "rows"))

            def cli(*args):
                return json.loads(subprocess.check_output(
                    [sys.executable, asks.__file__, "--rows", rows, *args], text=True))

            rejected = cli("decide", "--by", "tester", "--answer", "Bo=include",
                           "--answer", "Cy=exclude", "--none-fit", "--write")
            replay = ("rerun", "--decision", rejected["decision_id"], "--rev", "2")
            preview = cli(*replay)
            self.assertEqual(preview["candidates_for_review"], ["exact_visits"])
            self.assertEqual(preview["replay_before_new_answer"]["status"], "none_fit")
            saved = cli(*replay, "--answer", "Fay=include", "--write")["saved_decision"]
            self.assertEqual(saved["status"], "none_fit")
            self.assertEqual(saved["supersedes"], rejected["decision_id"])
            for field in ("chosen_rule_id", "contact_list", "contact_count"):
                self.assertEqual(saved[field], "")
            self.assertEqual(asks.load_store(rows)["decisions"][-1], saved)
            restored = cli("rerun", "--decision", saved["decision_id"], "--rev", "2",
                           "--reconsider", "--write")["saved_decision"]
            self.assertEqual(restored["chosen_rule_id"], "exact_visits")
            self.assertEqual(restored["contact_list"], "Ada|Bo|Fay")

    def test_automatic_mismatch_is_distinct_from_rejection(self):
        row = asks.build_decision_row(self.store, "came-twice-may", 1, "tester",
                                      {"Ada": "exclude"})
        self.assertEqual(row["status"], "no_match")
        self.assertFalse(asks.rerun_decision(self.store, row, 2)["requires_reconsideration"])

    def test_synthetic_witness_when_no_real_row_separates_new_rule(self):
        # Drop Fay from entities/events and add exact_consecutive_days at rev 1 -> distinguish_pair synthesizes May 1 & May 3
        mod = copy.deepcopy(self.store)
        mod["entities"] = [e for e in mod["entities"] if e["entity_id"] != "Fay"]
        mod["events"] = [ev for ev in mod["events"] if ev["entity_id"] != "Fay"]
        dec1 = next(d for d in mod["decisions"] if d["decision_id"] == "dec-001")
        rr = asks.rerun_decision(mod, dec1, 2)
        self.assertEqual(rr["rerun_state"], "reopened_by_new_interpretation")
        self.assertEqual(rr["reopen_witness"], "")
        self.assertIsNotNone(rr["synthetic_witness"])
        self.assertEqual(rr["synthetic_witness"]["dates"], ["2026-05-01", "2026-05-03"])

    def test_ex133_transfer_rerun(self):
        dec3 = next(d for d in self.store["decisions"] if d["decision_id"] == "dec-003")
        rr = asks.rerun_decision(self.store, dec3, 2, new_answers={"p62": "include"})
        self.assertEqual(rr["rerun_state"], "reopened_by_new_interpretation")
        self.assertEqual(rr["reopen_witness"], "p62")
        self.assertEqual(rr["replay_after_new_answer"]["chosen_rule_id"], "revised_with_grace")
        self.assertEqual(rr["diff"]["added"], ["p62"])

    def test_all_six_hold_controls_fire(self):
        results = asks.run_hold_checks(self.store)
        self.assertEqual(len(results), 6)
        for r in results:
            self.assertTrue(r["passed"], f"Hold {r['hold_id']} failed: {r}")

    def test_validation_rejects_bad_rows(self):
        # Empty window (start == stop)
        bad_win = copy.deepcopy(self.store)
        bad_win["asks"][0]["window_stop_exclusive"] = bad_win["asks"][0]["window_start"]
        with self.assertRaises(asks.HoldError) as ctx:
            asks.validate_store(bad_win)
        self.assertEqual(ctx.exception.code, "bad_window")

        # Unknown coverage
        bad_cov = copy.deepcopy(self.store)
        bad_cov["asks"][0]["complete_register"] = "0"
        with self.assertRaises(asks.HoldError) as ctx:
            asks.validate_store(bad_cov)
        self.assertEqual(ctx.exception.code, "coverage_unknown")

        # Duplicate event key
        bad_dup = copy.deepcopy(self.store)
        bad_dup["events"].append(dict(bad_dup["events"][0]))
        with self.assertRaises(asks.HoldError) as ctx:
            asks.validate_store(bad_dup)
        self.assertEqual(ctx.exception.code, "duplicate_event_key")

        # Invalid consecutive_only with grain=visits
        with self.assertRaises(asks.HoldError) as ctx:
            asks.validate_rule({
                "rule_id": "bad", "grain": "visits", "comparison": "exactly",
                "threshold": "2", "consecutive_only": "1",
            })
        self.assertEqual(ctx.exception.code, "bad_rule")

    def test_fork_benchmark_matches_committed_rows(self):
        fresh = asks.run_fork_benchmark(self.store)
        self.assertEqual(fresh, self.store["fork_trials"])
        rev1 = [r for r in fresh if r["revision"] == "1"]
        self.assertEqual(sum(int(r["resolved_by_pivot"]) for r in rev1), 2)
        self.assertEqual(len(rev1), 4)

    def test_built_page_is_fresh_and_lf_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "index.html")
            asks.build_page(out_path=out)
            with open(out, "rb") as f:
                fresh_bytes = f.read()
        with open(os.path.join(HERE, "index.html"), "rb") as f:
            committed_bytes = f.read()
        self.assertNotIn(b"\r\n", committed_bytes)
        self.assertEqual(committed_bytes, fresh_bytes)


if __name__ == "__main__":
    unittest.main()
