# SPDX-License-Identifier: Apache-2.0
"""Run with python3 test_readmissions.py from the Cedar Valley directory."""
import csv
from pathlib import Path
import tempfile
import unittest

import memberyear


class Readmissions(unittest.TestCase):
    def test_overlapping_stays_and_multiple_discharges(self):
        stays = [("2025-01-01", "2025-01-10"), ("2025-01-02", "2025-02-12"),
                 ("2025-01-11", "2025-01-12"), ("2025-01-13", "2025-01-14")]
        # The second stay overlaps. The third and fourth each count exactly once.
        self.assertEqual(memberyear.readmissions(stays[::-1], 30), {"2025": 2})
        self.assertEqual(memberyear.readmissions(stays[:2], 30), {})

    def test_reversed_stay_neither_counts_nor_qualifies_a_return(self):
        reversed_stay = ("2025-01-02", "2025-01-01")
        with self.assertWarnsRegex(UserWarning, "HOLD-ORDER"):
            self.assertEqual(memberyear.readmissions([reversed_stay], 30), {})
        # Jan 31 is 31 days from the valid discharge but 30 from the reversed one.
        stays = [("2024-12-29", "2024-12-31"), reversed_stay,
                 ("2025-01-31", "2025-02-01"), ("2025-02-02", "2025-02-02")]
        with self.assertWarnsRegex(UserWarning, "discharge .* precedes admission"):
            self.assertEqual(memberyear.readmissions(stays, 30), {"2025": 1})

    def test_annual_builder(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as folder:
            root = Path(folder)
            for name in ("fact_rx", "fact_member_condition"):
                (root / (name + ".csv")).write_text("member_id\n")
            with (root / "fact_eligibility.csv").open("w", newline="") as eligibility, \
                    (root / "fact_claim.csv").open("w", newline="") as claims:
                e, c = csv.writer(eligibility), csv.writer(claims)
                e.writerow("member_id month product county age_band".split())
                c.writerow("member_id service status adjusts_claim_id from_date thru_date allowed paid member_paid".split())
                for m, start in enumerate(("2024-12-31", "2025-01-01", "2025-01-30", "2025-01-31")):
                    for month in ("2024-12", "2025-01"):
                        e.writerow([m, month, "", "", ""])
                    c.writerow([m, "ip", "paid", "", start, start, "", "", ""])
                    c.writerow([m, "ip", "paid", "", "2024-12-28", "2024-12-31", "", "", ""])
            memberyear.main(folder)
            result = {r["member_year"]: int(r["readmits"]) for r in memberyear.rd(root / "fact_member_year.csv")}
            self.assertEqual({k: n for k, n in result.items() if n}, {"1:2025": 1, "2:2025": 1})
            self.assertEqual(len(result), 8)


if __name__ == "__main__":
    unittest.main()
