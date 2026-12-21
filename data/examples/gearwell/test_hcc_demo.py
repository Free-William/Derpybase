# SPDX-License-Identifier: Apache-2.0
"""Gearwell CMS-HCC demographic age-group checks for ages 65-69 across enrollment statuses."""
import collections
import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import score
sys.path.pop(0)


def make_hcc():
    """Minimal offline HCC fixture mirroring CMS-HCC V24/V28 age-group layouts."""
    h = score.HCC.__new__(score.HCC)
    h.map = {2024: {}}
    h.hier = collections.defaultdict(set)
    h.disease = []
    h.inter = []
    h.disabled = []
    h.count = []
    h.enroll = []
    h.labels = {}
    h.adj = {
        2024: [
            {"model_version": "CMS-HCC-V24", "normalization_factor": "1.0",
             "ma_coding_pattern_adjustment": "0.0", "blend_weight": "0.67"},
            {"model_version": "CMS-HCC-V28", "normalization_factor": "1.0",
             "ma_coding_pattern_adjustment": "0.0", "blend_weight": "0.33"},
        ],
    }
    h.demo = []
    for model, base in (("CMS-HCC-V24", 0.40), ("CMS-HCC-V28", 0.50)):
        # New enrollees carry 1-year age buckets 65..69 (no 65-69 bucket)
        for age in range(65, 70):
            h.demo.append({
                "model_version": model, "enrollment_status": "New",
                "gender": "Female", "age_group": str(age),
                "medicaid_status": "Yes", "dual_status": "",
                "orec": "Aged", "institutional_status": "",
                "coefficient": "%.3f" % (base + 0.50 + 0.01 * (age - 65)),
            })
        # Continuing and Institutional carry the 5-year 65-69 bucket (plus 70-74 control)
        for ag, delta in (("65-69", 0.0), ("70-74", 0.10)):
            h.demo.append({
                "model_version": model, "enrollment_status": "Continuing",
                "gender": "Female", "age_group": ag,
                "medicaid_status": "Yes", "dual_status": "Full",
                "orec": "Aged", "institutional_status": "No",
                "coefficient": "%.3f" % (base + delta),
            })
            h.demo.append({
                "model_version": model, "enrollment_status": "Institutional",
                "gender": "Female", "age_group": ag,
                "medicaid_status": "", "dual_status": "",
                "orec": "", "institutional_status": "Yes",
                "coefficient": "%.3f" % (base + 0.80 + delta),
            })
    return h


class DemographicAgeGroup(unittest.TestCase):
    def setUp(self):
        self.hcc = make_hcc()

    def test_continuing_ages_65_to_69_match_five_year_bucket(self):
        for model, expected in (("CMS-HCC-V24", 0.40), ("CMS-HCC-V28", 0.50)):
            for age in range(65, 70):
                st = {
                    "enrollment_status": "Continuing", "medicaid_status": "Yes",
                    "dual_status": "Full", "orec": "Aged", "institutional_status": "No",
                    "gender": "Female", "age": age, "orig_disabled": False,
                }
                raw, _, parts = self.hcc.score(model, 2024, st, set())
                self.assertEqual(parts, [("demographic", "", expected)], (model, age))
                self.assertAlmostEqual(raw, expected, places=6)

    def test_institutional_ages_65_to_69_match_five_year_bucket(self):
        for model, expected in (("CMS-HCC-V24", 1.20), ("CMS-HCC-V28", 1.30)):
            for age in range(65, 70):
                st = {
                    "enrollment_status": "Institutional", "medicaid_status": "",
                    "dual_status": "", "orec": "", "institutional_status": "Yes",
                    "gender": "Female", "age": age, "orig_disabled": False,
                }
                raw, _, parts = self.hcc.score(model, 2024, st, set())
                self.assertEqual(parts, [("demographic", "", expected)], (model, age))
                self.assertAlmostEqual(raw, expected, places=6)

    def test_new_enrollee_keeps_single_year_buckets(self):
        for age in range(65, 70):
            st = {
                "enrollment_status": "New", "medicaid_status": "Yes",
                "dual_status": "Full", "orec": "Aged", "institutional_status": "No",
                "gender": "Female", "age": age, "orig_disabled": False,
            }
            expected = round(0.50 + 0.50 + 0.01 * (age - 65), 3)
            raw, _, parts = self.hcc.score("CMS-HCC-V28", 2024, st, set())
            self.assertEqual(parts, [("demographic", "", expected)], age)
            self.assertAlmostEqual(raw, expected, places=6)

    def test_payment_score_nonzero_for_age_66_continuing_without_hccs(self):
        st = {
            "enrollment_status": "Continuing", "medicaid_status": "Yes",
            "dual_status": "Full", "orec": "Aged", "institutional_status": "No",
            "gender": "Female", "age": 66, "orig_disabled": False,
        }
        out, _ = self.hcc.payment_score(2024, st, set())
        self.assertAlmostEqual(out["risk_score"], round(0.40 * 0.67 + 0.50 * 0.33, 3), places=3)
        self.assertGreater(out["risk_score"], 0.0)

    def test_control_age_70_unchanged(self):
        st = {
            "enrollment_status": "Continuing", "medicaid_status": "Yes",
            "dual_status": "Full", "orec": "Aged", "institutional_status": "No",
            "gender": "Female", "age": 70, "orig_disabled": False,
        }
        raw, _, parts = self.hcc.score("CMS-HCC-V28", 2024, st, set())
        self.assertEqual(parts, [("demographic", "", 0.60)])
        self.assertAlmostEqual(raw, 0.60, places=6)
