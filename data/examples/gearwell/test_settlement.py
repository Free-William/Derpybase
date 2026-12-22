# SPDX-License-Identifier: Apache-2.0
"""A monthly provider settlement must cover the latest receipt in its batch."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import render
import sim
sys.path.pop(0)


class Settlement(unittest.TestCase):
    def test_latest_receipt_by_month_and_payee(self):
        r = render.Render(sim.World(), None, None, None)
        r.w.fac_by_kind = {"SNF": []}
        for month, payee, day in [(2, "a", 29), (2, "b", 25), (2, "a", 20),
                                  (3, "a", 24), (3, "b", 26)]:
            r.put((2024, month), "MCD_CLAIMS", {
                "billing_npi": payee, "paid_amount": "12.35",
                "received_date": f"2024-{month:02d}-{day:02d}"})
        r.payments()
        actual = [(p["payee_npi"], p["payment_date"], p["claim_count"], p["amount"])
                  for month in (2, 3) for p in r.files[(2024, month), "PAYMENTS"]
                  if p["payment_type"] == "CLAIMS"]
        self.assertCountEqual(actual, [
            ("a", "2024-02-29", "2", "24.70"), ("b", "2024-02-25", "1", "12.35"),
            ("a", "2024-03-25", "1", "12.35"), ("b", "2024-03-26", "1", "12.35")])


if __name__ == "__main__":
    unittest.main()
