# SPDX-License-Identifier: Apache-2.0
"""Gearwell pharmacy answer keys must match the delivered drops."""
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


if __name__ == "__main__":
    unittest.main()
