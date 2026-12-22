# SPDX-License-Identifier: Apache-2.0
"""Check Part D reversal notes against the delivered rows."""
import datetime
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import render
import sim
sys.path.pop(0)


class PartD(unittest.TestCase):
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
