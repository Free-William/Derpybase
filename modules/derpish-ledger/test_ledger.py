#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY (Antigravity / Gemini P35 fork), 2026-12-15.
"""Self-contained verification suite for modules/derpish-ledger."""

import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import eval_challenge
import hearth_gate
import ledger
import twin_slices


class TestDerpishLedger(unittest.TestCase):
    def test_all_six_uncertainty_kinds_present(self):
        kinds = ledger.load_kinds()
        self.assertEqual(set(kinds), {"missing", "cannot_judge", "disagree", "readings", "late_fix", "worked_out"})
        self.assertNotEqual(kinds["missing"]["hearth_verb"], kinds["cannot_judge"]["hearth_verb"])
        self.assertNotEqual(kinds["missing"]["hearth_reason_code"], kinds["cannot_judge"]["hearth_reason_code"])

    def test_conservation_beats_baseline_and_fork_a(self):
        res = ledger.evaluate_cases()
        base = res["baseline_pr362"]
        fa = res["fork_a_regex_patch"]
        fb = res["fork_b_conservation"]

        # Baseline fails 2/4 real Carry t5 replies (answer-rows Sonnet & Haiku) on missing '?'
        self.assertEqual(base["t5_correct"], 2)
        self.assertGreater(base["false_accept"], 8)

        # Fork A fixes t5 but still misses binding swaps, midpoints, witnesses, and 5/6 kinds
        self.assertEqual(fa["t5_correct"], 4)
        self.assertGreater(fa["false_accept"], 5)

        # Fork B achieves 100% pass/fail AND 100% exact rule-ID match across all 26 cases
        self.assertEqual(fb["correct"], fb["total"])
        self.assertEqual(fb["false_accept"], 0)
        self.assertEqual(fb["false_reject"], 0)
        for c in fb["cases"]:
            self.assertEqual(c["broken"], c["expected_broken"], f"Rule mismatch on {c['case_id']}")

    def test_hearth_gate_and_retroactive_cascade(self):
        h = hearth_gate.evaluate_hearth()
        self.assertEqual(len(h), 12)
        for row in h:
            self.assertTrue(row["ok"], f"Hearth check failed on {row}")

        stale = hearth_gate.run_cascade_demo(
            [
                {"answer_id": "RPT-04", "value": "14 or 19", "depends_on": ["U1"]},
                {"answer_id": "SLIDE-09", "value": "14 or 19", "depends_on": ["U1"]},
                {"answer_id": "OTHER-01", "value": "50", "depends_on": ["U9"]},
            ],
            {"resolution_id": "RES-1", "closed_u": "U1", "valid_time": "2026-04-01", "known_at": "2026-05-10"},
        )
        self.assertEqual([x["answer_id"] for x in stale], ["RPT-04", "SLIDE-09"])

    def test_slices_eliminate_inverse_and_program_leakage(self):
        items, plans = twin_slices.collect_corpus(None)
        base = twin_slices.audit_split(twin_slices.build_policy(items, plans, "baseline_pr362"))
        fa = twin_slices.audit_split(twin_slices.build_policy(items, plans, "fork_a_canonical_pair"))
        fb = twin_slices.audit_split(twin_slices.build_policy(items, plans, "fork_b_program_and_twins"))

        self.assertGreater(base["rev_leak_rows"], 0)
        self.assertEqual(fa["rev_leak_rows"], 0)
        self.assertGreater(fa["same_program_leak_rows"], 0)
        self.assertEqual(fb["rev_leak_rows"], 0)
        self.assertEqual(fb["same_program_leak_rows"], 0)
        self.assertEqual(fb["inherited_dupes"], 0)
        self.assertEqual(fb["twins_derpish"], 12)
        self.assertEqual(fb["twins_english_ctrl"], 12)

    def test_non_commutative_counterexample(self):
        nc = twin_slices.check_non_commutative_dedup()
        self.assertEqual(nc["distinct_final_states"], 2)
        self.assertEqual(nc["pr362_bag_dedup_kept"], 1)
        self.assertEqual(nc["row_flagged_non_commutative_kept"], 2)

    def test_dual_channel_carry_packet_properties(self):
        st = eval_challenge.carry_packet_stats()
        self.assertLess(st["DC01"]["words"], 220)
        self.assertTrue(st["DC01"]["has_posture_gate"])
        self.assertTrue(st["DC01"]["splits_considered_from_open"])
        self.assertTrue(st["DC02"]["has_posture_gate"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
