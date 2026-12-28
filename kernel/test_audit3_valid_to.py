# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""audit3 AG-P0-4: valid_to is the last valid day on every surface, for a span that ends on the 1st of a month.

Antigravity (on 1abf99e1) reproduced a span [2024-01-01, 2024-02-01] with a claim on 2024-02-01: the tall store
filed it under GOLD, while wide_view and wide_table said '(none on anchor date)' and the member timeseries dropped
February. t22 only unit-tested the helpers and t24 checks wide_view only, for a mid-month end. These ask the same
questions on tall, wide_view, wide_table and timeseries_member and require identical rows.
Run: python3 test_audit3_valid_to.py
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import semantic_demo as demo  # noqa: E402
import semantic_layer as sl  # noqa: E402

AT = "2099-04-01T00:00:00Z"


class EndsOnTheFirst(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.conn, _ = demo.build()
        m, e = "member:AUDIT3-M1", "hwclm:AUDIT3-FEB1#1"
        sl.admit_rows(cls.conn, "audit3-span", [(m, "plan_code", "AUDIT3-GOLD", "2024-01-01", "2024-02-01")], AT,
                      origin="observed", source="test: a span ending on the 1st")
        sl.admit_rows(cls.conn, "audit3-claim", [
            (e, "hw_claim_id", "AUDIT3-FEB1"), (e, "adj_type", "ORIG"), (e, "member_key", m), (e, "claim_form", "PROF"),
            (e, "bill_kind", "OFFICE"), (e, "encounter_flag", "FFS"), (e, "service_from", "2024-02-01"),
            (e, "paid_date", "2024-02-01"), (e, "paid_delta", "100.00")], AT, origin="observed", source="test: claim on 2024-02-01")
        # regenerate the materialized surfaces after the new rows, as the demo builds them
        sl.build_surfaces(cls.conn, "hwclm", ["member", "provider", "practice"],
                          ("paid_by_service_month_form", "paid_amount", ["service_month", "claim_form"]), "2099-04-02T00:00:00Z")
        sl.build_timeseries(cls.conn, "member", "2099-04-02T00:00:00Z")

    def plan(self, q, surface):
        return sl.plan(self.conn, dict(q, force_surface=surface), record=False, _witness=True)

    def test_claim_on_the_last_day_finds_its_plan_on_every_wide_surface(self):
        q = {"measures": ["paid_amount"], "dimensions": ["plan_code"], "filters": {"service_month": "2024-02"}}
        s0 = self.plan(q, "surface:tall")
        self.assertEqual(s0["status"], "answered")
        self.assertIn({"plan_code": "AUDIT3-GOLD", "paid_amount": 100.0}, s0["rows"])
        for surface in ("surface:wide_view", "surface:wide_table"):
            r = self.plan(q, surface)
            self.assertEqual(r["status"], "answered", (surface, r["status"]))
            self.assertEqual(r["rows"], s0["rows"], surface)

    def test_member_months_keep_february_on_the_timeseries(self):
        q = {"measures": ["member_months"], "dimensions": ["coverage_month"], "filters": {"plan_code": "AUDIT3-GOLD"}}
        s0 = self.plan(q, "surface:tall")
        self.assertEqual(s0["rows"], [{"coverage_month": "2024-01", "member_months": 1},
                                      {"coverage_month": "2024-02", "member_months": 1}])
        ts = self.plan(q, "surface:timeseries_member")
        self.assertEqual(ts["status"], "answered", ts["status"])
        self.assertEqual(ts["rows"], s0["rows"])


if __name__ == "__main__":
    unittest.main()
