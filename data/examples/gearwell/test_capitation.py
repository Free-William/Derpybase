# SPDX-License-Identifier: Apache-2.0
"""Gearwell CAP_820 checks for delayed enrollment crossing a coverage boundary."""
import datetime
import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import render
import sim
sys.path.pop(0)


class RetroEnrollment(unittest.TestCase):
    def payments(self, **changes):
        w = sim.World()
        may, july = w.months[4], w.months[6]
        m = dict(mid="test", medicaid_id="test", seg=next(iter(w.rate_cells)),
                 status_changes=[], spans=[(may, may)], death=None, retro_add=(may, july))
        m.update(changes)
        w.members = [m]
        r = render.Render(w, None, None, None)
        r.capitation()
        return [(dm, sim.parse_ym(row["coverage_month"]), row["adjustment_reason"],
                 float(row["capitation_amount"]) / r.rate(m, sim.parse_ym(row["coverage_month"])))
                for (dm, feed), rows in r.files.items() for row in rows]

    def test_ordinary_end_before_notice(self):
        self.assertEqual(self.payments(), [((2022, 7), (2022, 5), "RETRO ENROLLMENT", 1)])

    def test_gap_then_return(self):
        may, july = (2022, 5), (2022, 7)
        self.assertEqual(self.payments(spans=[(may, may), (july, july)]),
                         [(july, july, "", 1), (july, may, "RETRO ENROLLMENT", 1)])

    def test_report_already_received(self):
        for month in (6, 7):
            self.assertEqual(self.payments(death=datetime.date(2022, 5, 31), death_reported=(2022, month)),
                             [((2022, 7), (2022, 5), "RETRO ENROLLMENT", 1)])

    def test_later_report_recoups_both_kinds_of_payment(self):
        may, june, july, august = [(2022, k) for k in range(5, 9)]
        for reason, fields in [("RETRO TERMINATION", dict(late_term=(june, august))),
                               ("DEATH", dict(death=datetime.date(2022, 5, 31), death_reported=august))]:
            with self.subTest(reason=reason):
                self.assertEqual(self.payments(**fields), [
                    (july, july, "", 1), (july, may, "RETRO ENROLLMENT", 1),
                    (july, june, "RETRO ENROLLMENT", 1),
                    (august, june, reason, -1), (august, july, reason, -1)])
