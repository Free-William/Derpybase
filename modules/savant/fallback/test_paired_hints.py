# SPDX-License-Identifier: Apache-2.0
import csv
import unittest
from pathlib import Path
from unittest.mock import patch

import paired_hints

RESULTS = Path(__file__).with_name("bench-results") / "beast-592"


class PairedHintTests(unittest.TestCase):
    def setUp(self):
        self.baseline = {"task": "tiles", "support": "rich", "set": "set1",
                         "id": "a", "ok": "1", "seconds": "0.2"}
        self.hinted = dict(self.baseline, support="rich+savant", seconds="0.3")

    def test_saved_benchmark(self):
        path = RESULTS / "patched-scorer" / "bench-phi4-mini-effort-none.csv"
        with path.open(encoding="utf-8-sig", newline="") as stream:
            result = paired_hints.evaluate(csv.DictReader(stream))
        self.assertEqual(result, {
            "gate_id": "B22", "status": "ready_for_review", "repairs": 15,
            "regressions": 21, "untouched_tasks": 28, "both_pass": 19,
            "both_fail": 9, "outside_comparison_tasks": 30, "paired_tasks": 64,
            "baseline_cost_seconds": "44.3", "with_hint_cost_seconds": "80.3",
            "total_cost_seconds": "124.6",
        })

    def test_zero_changes_are_reported(self):
        result = paired_hints.evaluate([self.hinted, self.baseline])
        self.assertEqual(result["status"], "ready_for_review")
        self.assertEqual(result["total_cost_seconds"], "0.5")
        self.assertEqual(result["repairs"], 0)
        self.assertEqual(result["regressions"], 0)
        self.assertEqual(result["untouched_tasks"], 1)

    def test_incomplete_or_invalid_rows_hold(self):
        for rows in (
            [], [self.baseline], [self.baseline, dict(self.hinted, id="b")],
            [self.baseline, self.hinted, self.hinted],
            [self.baseline, dict(self.hinted, seconds="")],
            [self.baseline, dict(self.hinted, seconds="NaN")],
            [self.baseline, dict(self.hinted, ok="")],
        ):
            with self.subTest(rows=rows):
                self.assertEqual(paired_hints.evaluate(rows)["status"], "hold")

    def test_gate_requires_every_metric(self):
        rule = paired_hints.gate_rule()
        rows = [self.baseline, self.hinted]
        full_report = paired_hints.score(rows, rule)
        for field in rule["required_metrics"].split("|"):
            with self.subTest(field=field):
                incomplete = {key: value for key, value in full_report.items() if key != field}
                with patch.object(paired_hints, "score", return_value=incomplete):
                    result = paired_hints.evaluate(rows)
                self.assertEqual(result["status"], "hold")
                self.assertIn(field, result["reason"])


if __name__ == "__main__":
    unittest.main()
