# SPDX-License-Identifier: Apache-2.0
"""A10: PCP attribution and care fees follow the service month."""
from collections import Counter
from decimal import Decimal
import os
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render
import sim


class PCPMonth(unittest.TestCase):
    def test_no_active_pcp(self):
        w = sim.World()
        w.build_providers()
        w.clin_by_role["pcp"] = [{"start": w.months[1], "end": None}]
        with self.assertRaisesRegex(ValueError, "No active PCP"):
            w.new_member(w.first, True)

    def test_expiry_without_visit(self):
        w = sim.World()
        w.build_providers()
        w.months = w.months[:2]
        first, second = w.months
        w.last = second
        m = w.new_member(first, True)
        w.calibrate()
        old = m["pcp"]
        old["end"] = first
        new = next(c for c in w.active_clins("pcp", second) if c["group"] != old["group"])
        w.clin_by_role["pcp"] = [old, new]
        with patch.object(w, "routine_month"):
            for k, ym in enumerate(w.months):
                w.member_month(m, ym, sim.month_start(ym), sim.month_end(ym), k)
        r = render.Render(w, {}, None, None)
        r.providers()
        r.payments()
        r.eligibility()
        for ym, doc in zip(w.months, [old, new]):
            self.assertEqual([(x["pcp_npi"], x["pcp_group_facility_id"])
                              for x in r.files[ym, "ATTRIB"]], [(r.clin_npi(doc), doc["group"])])
            self.assertEqual([x["pcp_npi"] for x in r.files[ym, "MCD_ROSTER"]], [r.clin_npi(doc)])
            g = r.fac[doc["group"]]
            self.assertEqual([(x["payee_npi"], Decimal(x["amount"])) for x in r.files[ym, "PAYMENTS"]
                              if x["payment_type"] == "CARE COORDINATION PMPM"], [(g["npi"], 18)])

    def test_render_matches_simulated_months(self):
        snapshots = {}

        class Replay(sim.World):
            def member_month(self, m, ym, *args):
                super().member_month(m, ym, *args)
                snapshots[m["mid"], ym] = m["pcp"]

        w = Replay(active_target=50, seed=1217)
        w.simulate(log=lambda *_: None)
        r = render.Render(w, None, None, None)
        r.providers()
        for ym in w.months:
            expected = Counter()
            for m in w.members:
                if w.active(m, ym):
                    d = snapshots[m["mid"], ym]
                    self.assertLessEqual(d["start"], ym)
                    self.assertLessEqual(ym, d["end"] or w.last)
                    expected[m["medicaid_id"], r.clin_npi(d), d["group"]] += 1
            self.assertEqual(expected, Counter((x["medicaid_id"], x["pcp_npi"], x["pcp_group_facility_id"])
                                               for x in r.files[ym, "ATTRIB"]))
