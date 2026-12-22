# SPDX-License-Identifier: Apache-2.0
"""Check the cash dates and delivery months of Gearwell Medicaid reversals."""
import datetime
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import render
import sim
sys.path.pop(0)


class Recoupment(unittest.TestCase):
    def check_gap(self, **changes):
        w = sim.World()
        member = dict(mid="test", medicaid_id="test", seg="AGED_HCBS", pcp=None, death=None)
        member.update(changes)
        w.members = [member]
        r = render.Render(w, None, None, None)
        r.mcd()
        rows = {x["claim_id"]: (dm, x) for (dm, feed), batch in r.files.items() for x in batch}
        self.assertEqual(len(rows), 4)
        notes = {x["key"]: x["detail"] for x in r.ledger}
        reversals = [(dm, x) for dm, x in rows.values() if x["adjustment_type"] == "1"]
        self.assertEqual(sorted(dm for dm, x in reversals), [(2023, 1), (2023, 2)])
        for dm, x in reversals:
            key = x["original_claim_id"]
            original_dm, original = rows[key]
            self.assertGreater(dm, original_dm)
            self.assertGreater(x["paid_date"], original["paid_date"])
            self.assertEqual(x["paid_date"], sim.ym_str(dm) + "-21")
            self.assertTrue(notes[key].endswith("recouped " + sim.ym_str(dm)))
            self.assertEqual(float(x["paid_amount"]), -float(original["paid_amount"]))

    def test_late_term(self):
        self.check_gap(late_term=((2022, 11), (2023, 1)))

    def test_late_death_report(self):
        self.check_gap(death=datetime.date(2022, 10, 15), death_reported=(2023, 1))


class MedicaidLedger(unittest.TestCase):
    def replay(self, cutoff):
        w = sim.World()
        m = dict(mid="test", medicaid_id="test", seg="AGED_HCBS", pcp=None,
                 death=datetime.date(2022, 10, 15), death_reported=(2022, 12),
                 late_term=((2022, 11), (2022, 12)), retro_add=((2022, 11), (2022, 12)))
        w.members = [m]
        day = datetime.date(2022, 11, 20)
        claim = dict(cid="medicare", fac=None, dx=[], **{"from": day, "thru": day})
        w.claims = [claim]
        w.crossover(m, claim, 12, "coinsurance")
        r = render.Render(w, None, None, None)
        r.last_dm = cutoff
        r.lag_days = lambda _: 0
        r.mcd()
        delivered = {(sim.ym_str(dm), x["claim_id"]) for (dm, feed), batch in r.files.items() for x in batch}
        notes = [x for x in r.ledger if x["buster"] != "B40"]
        for x in notes:
            self.assertIn((x["delivery_month"], x["key"]), delivered)
        return {x["buster"]: x["detail"] for x in notes}

    def test_originals_after_cutoff(self):
        self.assertEqual(self.replay((2022, 11)), {})

    def test_adjustments_after_cutoff(self):
        notes = self.replay((2022, 12))
        self.assertEqual(set(notes), {"B10", "B12", "B13", "B14"})
        for bid in ("B12", "B13", "B14"):
            self.assertIn("outside archive in 2023-01", notes[bid])

    def test_adjustments_at_cutoff(self):
        notes = self.replay((2023, 1))
        self.assertEqual(notes["B13"], "denied, then repaid in 2023-01")
        for bid in ("B12", "B14"):
            self.assertEqual(notes[bid], "paid for 2022-11, recouped 2023-01")
