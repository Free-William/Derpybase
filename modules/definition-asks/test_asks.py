# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Unit tests for modules/definition-asks (B20: The definition asks)."""
import copy
import csv
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import asks  # noqa: E402


class TestDefinitionAsks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Loading saved decisions replays both evaluators. Keep that assertion in
        # a test so a disagreement cannot prevent the boundary cases from running.
        cls.store = {
            name: asks.read_csv(os.path.join(asks.ROWS_DIR, name + ".csv"))
            for name in ("asks", "entities", "events", "interpretations", "decisions", "holds", "fork_trials")
        }

    def test_saved_decisions_validate(self):
        self.assertEqual(asks.load_store(), self.store)

    def test_may_membership_by_evaluator(self):
        ask, entities, events, rules, _ = asks.slice_revision(self.store, "came-twice-may", 2)
        # Ada also visited June 1, Fay skipped May 2, and Cy visited a third day.
        expected = {
            "exact_visits": ["Ada", "Bo", "Fay"],
            "at_least_visits": ["Ada", "Bo", "Cy", "Dee", "Fay"],
            "exact_consecutive_days": ["Ada", "Dee"],
        }
        by_id = {r["rule_id"]: r for r in rules}
        for evaluate in (asks.evaluate_python, asks.evaluate_sqlite):
            for rid, members in expected.items():
                with self.subTest(evaluator=evaluate.__name__, rule=rid):
                    self.assertEqual(evaluate(ask, entities, events, by_id[rid]), members)

    def test_unknown_coverage_before_any_decision(self):
        store = copy.deepcopy(dict(self.store, decisions=[]))
        store["asks"][0]["complete_register"] = "0"
        with self.assertRaises(asks.HoldError) as ctx:
            asks.validate_store(store)
        self.assertEqual(ctx.exception.code, "coverage_unknown")

    def test_duplicate_event_before_any_decision(self):
        store = copy.deepcopy(dict(self.store, decisions=[]))
        store["events"].append(dict(store["events"][0]))
        with self.assertRaises(asks.HoldError) as ctx:
            asks.validate_store(store)
        self.assertEqual(ctx.exception.code, "duplicate_event_key")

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

    def test_explicit_rejection_preserved_on_replay_against_paired_control(self):
        # Paired control: Bo=include, Cy=exclude -> settles exact_visits at Rev 1 and Rev 2
        ctrl_r1 = asks.build_decision_row(
            self.store, "came-twice-may", 1, "fixture", {"Bo": "include", "Cy": "exclude"},
        )
        self.assertEqual(ctrl_r1["status"], "settled")
        self.assertEqual(ctrl_r1["chosen_rule_id"], "exact_visits")
        self.assertEqual(ctrl_r1["none_fit_reason"], "")
        self.assertEqual(ctrl_r1["rejected_rules"], "")
        ctrl_rr = asks.rerun_decision(self.store, ctrl_r1, 2)
        self.assertEqual(ctrl_rr["rerun_state"], "still_settled_membership_changed")
        self.assertEqual(ctrl_rr["replay_before_new_answer"]["status"], "settled")
        self.assertEqual(ctrl_rr["replay_before_new_answer"]["chosen_rule_id"], "exact_visits")
        self.assertEqual(ctrl_rr["replay_before_new_answer"]["contact_list"], ["Ada", "Bo", "Fay"])

        # Explicit rejection: same answers + none_fit=True -> must NOT auto-settle on exact_visits at Rev 2
        rej_r1 = asks.build_decision_row(
            self.store, "came-twice-may", 1, "fixture",
            {"Bo": "include", "Cy": "exclude"}, none_fit=True,
        )
        self.assertEqual(rej_r1["status"], "none_fit")
        self.assertEqual(rej_r1["chosen_rule_id"], "")
        self.assertEqual(rej_r1["none_fit_reason"], "explicit_rejection")
        self.assertEqual(
            rej_r1["rejected_rules"],
            "at_least_days|at_least_visits|exact_days|exact_visits",
        )
        rej_rr = asks.rerun_decision(self.store, rej_r1, 2)
        self.assertEqual(rej_rr["rerun_state"], "held_explicit_rejection")
        self.assertEqual(rej_rr["new_candidates_arrived"], ["exact_consecutive_days"])
        self.assertEqual(rej_rr["new_candidates_compatible"], [])
        for key in ("replay_before_new_answer", "replay_after_new_answer"):
            self.assertEqual(rej_rr[key]["status"], "none_fit")
            self.assertEqual(rej_rr[key]["chosen_rule_id"], "")
            self.assertEqual(rej_rr[key]["contact_list"], [])
            self.assertIsNone(rej_rr[key]["contact_count"])
            self.assertEqual(rej_rr[key]["none_fit_reason"], "explicit_rejection")
            self.assertEqual(rej_rr[key]["rejected_but_answer_compatible"], ["exact_visits"])
            self.assertIn("exact_visits", rej_rr[key]["rejected_rules"])

        # Accepting a rejected rule without explicit reconsideration must hold
        with self.assertRaises(asks.HoldError) as ctx:
            asks.rerun_decision(self.store, rej_r1, 2, accept_rule="exact_visits")
        self.assertEqual(ctx.exception.code, "rule_explicitly_rejected")

        # Explicit reconsideration reinstates exact_visits and keeps other rejected rules rejected
        recons = asks.rerun_decision(self.store, rej_r1, 2, reconsider_rules=["exact_visits"])
        self.assertEqual(recons["reconsidered_rules"], ["exact_visits"])
        self.assertEqual(recons["replay_after_new_answer"]["status"], "settled")
        self.assertEqual(recons["replay_after_new_answer"]["chosen_rule_id"], "exact_visits")
        self.assertEqual(recons["replay_after_new_answer"]["contact_list"], ["Ada", "Bo", "Fay"])
        self.assertNotIn("exact_visits", recons["replay_after_new_answer"]["rejected_rules"])
        self.assertIn("exact_days", recons["replay_after_new_answer"]["rejected_rules"])

    def test_explicit_rejection_shows_new_candidate_pending_until_accepted(self):
        # Rev 1: Bo=exclude, Cy=exclude + none_fit -> rejects all 4 Rev 1 rules (including exact_days)
        rej = asks.build_decision_row(
            self.store, "came-twice-may", 1, "fixture",
            {"Bo": "exclude", "Cy": "exclude"}, none_fit=True,
        )
        # Rev 2 adds exact_consecutive_days, which matches Bo=exclude, Cy=exclude.
        # Must show exact_consecutive_days as a new candidate, keep exact_days rejected, and keep contact list pending!
        rr = asks.rerun_decision(self.store, rej, 2)
        self.assertEqual(rr["rerun_state"], "reopened_new_candidate_after_rejection")
        self.assertEqual(rr["new_candidates_arrived"], ["exact_consecutive_days"])
        self.assertEqual(rr["new_candidates_compatible"], ["exact_consecutive_days"])
        before = rr["replay_before_new_answer"]
        self.assertEqual(before["status"], "reopened")
        self.assertEqual(before["chosen_rule_id"], "")
        self.assertEqual(before["compatible_rules"], ["exact_consecutive_days"])
        self.assertEqual(before["contact_list"], [])
        self.assertIsNone(before["contact_count"])
        self.assertTrue(before["review_required"])
        self.assertEqual(before["rejected_but_answer_compatible"], ["exact_days"])

        # Explicit acceptance settles exact_consecutive_days while keeping Rev 1 rules rejected
        rr_acc = asks.rerun_decision(self.store, rej, 2, accept_rule="exact_consecutive_days")
        after = rr_acc["replay_after_new_answer"]
        self.assertEqual(after["status"], "settled")
        self.assertEqual(after["chosen_rule_id"], "exact_consecutive_days")
        self.assertEqual(after["contact_list"], ["Ada", "Dee"])
        self.assertIn("exact_days", after["rejected_rules"])

        # Explicitly reconsidering exact_days opens a split between exact_days and exact_consecutive_days with witness Fay
        rr_rec = asks.rerun_decision(self.store, rej, 2, reconsider_rules=["exact_days"])
        self.assertEqual(rr_rec["replay_after_new_answer"]["status"], "open")
        self.assertEqual(
            rr_rec["replay_after_new_answer"]["compatible_rules"],
            ["exact_consecutive_days", "exact_days"],
        )
        self.assertEqual(rr_rec["replay_after_new_answer"]["next_separating_cases"][0], "Fay")

    def test_conflicting_answers_separated_from_explicit_rejection(self):
        # Bo=include, Cy=exclude, Dee=include matches zero Rev 1 rules without clicking none_fit
        conflict = asks.build_decision_row(
            self.store, "came-twice-may", 1, "fixture",
            {"Bo": "include", "Cy": "exclude", "Dee": "include"}, none_fit=False,
        )
        self.assertEqual(conflict["status"], "none_fit")
        self.assertEqual(conflict["none_fit_reason"], "conflicting_answers")
        self.assertEqual(conflict["rejected_rules"], "")

        # Standard Rev 2 still has no match -> invalidated_no_match with conflicting_answers provenance
        rr_none = asks.rerun_decision(self.store, conflict, 2)
        self.assertEqual(rr_none["rerun_state"], "invalidated_no_match")
        self.assertEqual(rr_none["replay_after_new_answer"]["none_fit_reason"], "conflicting_answers")
        self.assertEqual(rr_none["replay_after_new_answer"]["rejected_rules"], [])

        # If a new Rev 2 rule genuinely matches Bo=include, Cy=exclude, Dee=include, it needs a fresh decision
        mod = copy.deepcopy(self.store)
        mod["events"].append({
            "ask_id": "came-twice-may", "entity_id": "Ada", "event_id": "v-special-a",
            "event_date": "2026-05-05", "layer": "vip", "arrived_rev": "2",
        })
        mod["events"].append({
            "ask_id": "came-twice-may", "entity_id": "Bo", "event_id": "v-special-b",
            "event_date": "2026-05-05", "layer": "vip", "arrived_rev": "2",
        })
        mod["events"].append({
            "ask_id": "came-twice-may", "entity_id": "Dee", "event_id": "v-special-d",
            "event_date": "2026-05-05", "layer": "vip", "arrived_rev": "2",
        })
        vip_rule = [{
            "rule_id": "vip_layer_any",
            "label": "VIP layer visit",
            "grain": "visits",
            "comparison": "at_least",
            "threshold": "1",
            "consecutive_only": "0",
            "layer_filter": "vip",
            "exclude_weekends": "0",
            "arrived_rev": "2",
        }]
        rr_match = asks.rerun_decision(mod, conflict, 2, extra_rules=vip_rule)
        self.assertEqual(rr_match["rerun_state"], "needs_review_after_conflict")
        self.assertEqual(rr_match["replay_before_new_answer"]["status"], "reopened")
        self.assertEqual(rr_match["replay_before_new_answer"]["chosen_rule_id"], "")
        self.assertTrue(rr_match["replay_after_new_answer"]["review_required"])

    def test_legacy_review_follows_only_complete_supersedes_chains(self):
        answers = {"Bo": "exclude", "Cy": "exclude"}
        origin = dict(self.store["decisions"][0], decision_id="origin", status="none_fit",
                      none_fit_reason="", rejected_rules="", chosen_rule_id="", contact_list="",
                      contact_count="", compatible_rules="", answers_json=asks.wire(answers))
        store = dict(self.store, decisions=[origin])
        prior = origin
        for _ in range(2):
            res = asks.rerun_decision(store, prior, 2)["replay_after_new_answer"]
            self.assertTrue(res["legacy_review_required"])
            self.assertEqual(res["contact_list"], [])
            prior = asks.decision_row_from_resolution(
                store, asks.analyze_revision(store, origin["ask_id"], 2), res,
                "reviewer", answers, supersedes=prior["decision_id"])
            store["decisions"].append(prior)

        candidate = "exact_consecutive_days"
        accepted = asks.rerun_decision(store, prior, 2, accept_rule=candidate)
        self.assertEqual(accepted["replay_after_new_answer"]["chosen_rule_id"], candidate)
        with self.assertRaises(asks.HoldError) as held:
            asks.rerun_decision(store, prior, 2, accept_rule="exact_days")
        self.assertEqual(held.exception.code, "rule_requires_reconsideration")
        for broken in ("missing", prior["decision_id"]):
            store["decisions"][1]["supersedes"] = broken
            with self.assertRaises(asks.HoldError) as held:
                asks.rerun_decision(store, prior, 2, accept_rule=candidate)
            self.assertEqual(held.exception.code, "rule_requires_reconsideration")

    def test_legacy_none_fit_row_with_ambiguous_provenance_asks_for_review(self):
        # Simulate a legacy CSV row lacking none_fit_reason and rejected_rules
        legacy_row = {
            "decision_id": "dec-099",
            "at": "2026-12-12T23:59:00Z",
            "by": "legacy-user",
            "ask_id": "came-twice-may",
            "revision": "1",
            "supersedes": "",
            "answers_json": asks.wire({"Bo": "include", "Cy": "exclude"}),
            "status": "none_fit",
            "chosen_rule_id": "",
            "compatible_rules": "",
            "contact_list": "",
            "contact_count": "",
            "holdout_case": "",
            "holdout_ok": "",
            "reopen_witness": "",
            "note": "legacy row",
            "spec_sha256": "",
        }
        rr = asks.rerun_decision(self.store, legacy_row, 2)
        self.assertTrue(rr["prior_is_legacy_ambiguous"])
        self.assertEqual(rr["rerun_state"], "needs_review_legacy_none_fit")
        for key in ("replay_before_new_answer", "replay_after_new_answer"):
            self.assertEqual(rr[key]["status"], "reopened")
            self.assertEqual(rr[key]["chosen_rule_id"], "")
            self.assertEqual(rr[key]["contact_list"], [])
            self.assertIsNone(rr[key]["contact_count"])
            self.assertTrue(rr[key]["legacy_review_required"])

        pending = asks.decision_row_from_resolution(
            self.store, asks.analyze_revision(self.store, "came-twice-may", 2),
            rr["replay_after_new_answer"], "reviewer", {"Bo": "include", "Cy": "exclude"})
        again = asks.rerun_decision(self.store, pending, 2)["replay_after_new_answer"]
        self.assertTrue(again["legacy_review_required"])
        self.assertEqual(again["contact_list"], [])

        # Accepting a prior-rev rule without explicit reconsideration must hold
        with self.assertRaises(asks.HoldError) as ctx:
            asks.rerun_decision(self.store, legacy_row, 2, accept_rule="exact_visits")
        self.assertEqual(ctx.exception.code, "rule_requires_reconsideration")

        # Confirming rejection (--none-fit) upgrades legacy row to explicit_rejection
        rr_rej = asks.rerun_decision(self.store, legacy_row, 2, none_fit=True)
        self.assertEqual(rr_rej["replay_after_new_answer"]["status"], "none_fit")
        self.assertEqual(rr_rej["replay_after_new_answer"]["none_fit_reason"], "explicit_rejection")
        self.assertIn("exact_visits", rr_rej["replay_after_new_answer"]["rejected_rules"])

        # Explicit reconsideration reinstates exact_visits
        rr_rec = asks.rerun_decision(self.store, legacy_row, 2, reconsider_rules=["exact_visits"])
        self.assertEqual(rr_rec["replay_after_new_answer"]["status"], "settled")
        self.assertEqual(rr_rec["replay_after_new_answer"]["chosen_rule_id"], "exact_visits")
        self.assertEqual(rr_rec["replay_after_new_answer"]["contact_list"], ["Ada", "Bo", "Fay"])

    def test_cli_paired_control_vs_explicit_rejection_disk_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            rows_dir = os.path.join(tmp, "rows")
            shutil.copytree(os.path.join(HERE, "rows"), rows_dir)

            def cli(*args):
                result = subprocess.run(
                    [sys.executable, os.path.join(HERE, "asks.py"), "--rows", rows_dir, *args],
                    text=True, capture_output=True,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                return json.loads(result.stdout)

            # Paired control
            c1 = cli("decide", "--by", "fixture", "--answer", "Bo=include", "--answer", "Cy=exclude", "--write")
            c2_rr = cli("rerun", "--decision", c1["decision_id"], "--rev", "2", "--write")
            c2 = c2_rr["saved_decision"]
            self.assertEqual(c2["status"], "settled")
            self.assertEqual(c2["chosen_rule_id"], "exact_visits")
            self.assertEqual(c2["contact_list"], "Ada|Bo|Fay")

            # Paired explicit rejection
            r1 = cli(
                "decide", "--by", "fixture", "--answer", "Bo=include", "--answer", "Cy=exclude",
                "--none-fit", "--write",
            )
            self.assertEqual(r1["status"], "none_fit")
            self.assertEqual(r1["none_fit_reason"], "explicit_rejection")
            r2_rr = cli("rerun", "--decision", r1["decision_id"], "--rev", "2", "--write")
            r2 = r2_rr["saved_decision"]
            self.assertEqual(r2["supersedes"], r1["decision_id"])
            self.assertEqual(r2["status"], "none_fit")
            self.assertEqual(r2["chosen_rule_id"], "")
            self.assertEqual(r2["contact_list"], "")
            self.assertEqual(r2["none_fit_reason"], "explicit_rejection")
            self.assertEqual(r2["rejected_rules"], r1["rejected_rules"])
            # Preview and persisted row match exactly
            self.assertEqual(r2["status"], r2_rr["replay_after_new_answer"]["status"])
            self.assertEqual(r2["chosen_rule_id"], r2_rr["replay_after_new_answer"]["chosen_rule_id"])

            # Disk CSV round-trip
            with open(os.path.join(rows_dir, "decisions.csv"), newline="", encoding="utf-8") as f:
                saved = list(csv.DictReader(f))
            self.assertEqual(saved[-2:], [r1, r2])

            # Explicit reconsideration via CLI settles exact_visits
            r3_rr = cli(
                "rerun", "--decision", r1["decision_id"], "--rev", "2",
                "--reconsider", "exact_visits", "--write",
            )
            r3 = r3_rr["saved_decision"]
            self.assertEqual(r3["status"], "settled")
            self.assertEqual(r3["chosen_rule_id"], "exact_visits")
            self.assertEqual(r3["contact_list"], "Ada|Bo|Fay")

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

        # Invalid none_fit_reason
        bad_nfr = copy.deepcopy(self.store)
        bad_nfr["decisions"][0]["none_fit_reason"] = "guessed"
        with self.assertRaises(asks.HoldError) as ctx:
            asks.validate_store(bad_nfr)
        self.assertEqual(ctx.exception.code, "bad_decision")

        # Chosen rule cannot also appear in rejected_rules
        bad_rej = copy.deepcopy(self.store)
        bad_rej["decisions"][0]["rejected_rules"] = bad_rej["decisions"][0]["chosen_rule_id"]
        with self.assertRaises(asks.HoldError) as ctx:
            asks.validate_store(bad_rej)
        self.assertEqual(ctx.exception.code, "bad_decision")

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
