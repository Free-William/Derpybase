# SPDX-License-Identifier: Apache-2.0
"""Gearwell Part D: answer keys and reversal notes must match the delivered drops."""
import datetime
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import render
import sim
sys.path.pop(0)


class PartD(unittest.TestCase):
    def test_b44_late_fill_before_last_drop_fill(self):
        w = sim.World()
        w.members = [dict(mid="m", mbi="test", death=None)]
        w.facilities = [dict(fac_id="f", npi="pharmacy")]
        w.clinicians = [dict(clin_id="c", npi="prescriber")]
        r = render.Render(w, None, None, None)
        day = sim.month_start(r.last_dm) - datetime.timedelta(days=1)
        w.rx = [dict(mid="m", day=day, pharmacy="f", prescriber="c", ndc="test",
                     qty=30, days_supply=30, cost=10, ltc=False) for _ in range(2)]
        r.bust["B44"]["rate"] = "1"
        next_month = sim.month_start(sim.add_months(r.last_dm, 1))
        r.lag_days = Mock(side_effect=[(next_month - day).days, 1])
        r.part_d()

        self.assertEqual(list(r.files), [(r.last_dm, "CCLF7")])
        rows = r.files[r.last_dm, "CCLF7"]
        self.assertEqual([x["clm_adjsmt_type_cd"] for x in rows], ["0", "1", "0"])
        # The undelivered triplet still consumes its three control numbers.
        self.assertEqual(rows[0]["cur_clm_uniq_id"], "31000000000004")
        self.assertEqual([(x["buster"], x["delivery_month"], x["key"]) for x in r.ledger],
                         [("B44", sim.ym_str(r.last_dm), rows[0]["cur_clm_uniq_id"])])

    def render_gap(self, cutoff):
        w = sim.World()
        cond = next(k for k, v in w.cond_by.items() if v["rx_class"])
        w.members = [dict(mid="test", mbi="test", death=datetime.date(2026, 11, 10),
                          death_reported=(2027, 1), conds=[cond], pcp=None, sup_PHARM={"npi": "1"})]
        r = render.Render(w, None, None, None)
        r.last_dm = cutoff
        r.part_d()
        return r

    def test_reversal_outside_archive(self):
        r = self.render_gap((2026, 12))
        self.assertEqual(list(r.files), [((2026, 12), "CCLF7")])
        self.assertEqual([x["clm_adjsmt_type_cd"] for x in next(iter(r.files.values()))], ["0"])
        self.assertEqual([x["detail"] for x in r.ledger],
                         ["fill after death on 2026-11-10, reversal 2027-01 outside the archive"])

    def test_reversal_on_cutoff(self):
        r = self.render_gap((2027, 1))
        original, = r.files[(2026, 12), "CCLF7"]
        reversal, = r.files[(2027, 1), "CCLF7"]
        self.assertEqual(reversal["clm_adjsmt_type_cd"], "1")
        self.assertEqual(original["clm_line_rx_srvc_rfrnc_num"], reversal["clm_line_rx_srvc_rfrnc_num"])
        self.assertEqual([x["detail"] for x in r.ledger], ["fill after death on 2026-11-10, reversed 2027-01"])


if __name__ == "__main__":
    unittest.main()
