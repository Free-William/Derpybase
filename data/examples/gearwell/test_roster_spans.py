# SPDX-License-Identifier: Apache-2.0
"""A later enrollment must never rewrite the prior span's termination."""
import datetime
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render
import sim


class RosterSpans(unittest.TestCase):
    def terms(self, **changes):
        w = sim.World(active_target=1)
        m = dict(mid="R", spans=[[(2022, 1), (2022, 2)], [(2022, 5), (2022, 6)]],
                 death=None, dob=datetime.date(1950, 12, 1), first="A", last="B", model="C",
                 medicaid_id="1", mbi="2", sex="1", race="1", county="", zip="", nf=None,
                 pcp=None, seg="LTC_NF", status_changes=[], dual_changes=[], dual0="02")
        m.update(changes)
        w.members = [m]
        r = render.Render(w, {}, None, None)
        r.bust["B31"]["rate"] = "0"
        r.cclf8_row = lambda *args: None
        r.eligibility()
        return [(dm, row["eligibility_start"], row["eligibility_end"], row["maintenance_reason"])
                for (dm, feed), rows in r.files.items() for row in rows if row["maintenance_type"] == "024"]

    first = ((2022, 3), "2022-01-01", "2022-02-28", "TERMINATED")

    def test_return(self):
        self.assertEqual(self.terms(), [self.first, ((2022, 7), "2022-05-01", "2022-06-30", "TERMINATED")])

    def test_later_death(self):
        self.assertEqual(self.terms(death=datetime.date(2022, 6, 8), death_reported=(2022, 8)),
                         [self.first, ((2022, 8), "2022-05-01", "2022-06-08", "DEATH")])

    def test_later_retro_term(self):
        self.assertEqual(self.terms(late_term=((2022, 7), (2022, 9))),
                         [self.first, ((2022, 9), "2022-05-01", "2022-06-30", "TERMINATED (RETRO)")])


if __name__ == "__main__":
    unittest.main()
