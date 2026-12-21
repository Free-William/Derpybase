# SPDX-License-Identifier: Apache-2.0
"""The five-day MDS target must fall within the skilled nursing stay."""
import datetime as dt
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sim


class MdsStay(unittest.TestCase):
    def test_five_day_target_stops_at_discharge(self):
        world = sim.World(active_target=1)
        member = {"mid": "M", "frail": 0, "conds": set()}
        admission = dt.date(2024, 2, 27)
        for days, expected in [(0, admission), (2, dt.date(2024, 2, 29)),
                               (4, dt.date(2024, 3, 2)), (9, dt.date(2024, 3, 2))]:
            with self.subTest(days_after_admission=days):
                discharge = admission + dt.timedelta(days=days)
                world.mds_stay(member, {"fac_id": "F"}, admission, discharge, "01")
                assessment, exit_record = world.mds[-2:]
                self.assertEqual((assessment["a0310b"], assessment["target"]), ("01", expected))
                self.assertEqual((exit_record["a0310f"], exit_record["target"]), ("10", discharge))


if __name__ == "__main__":
    unittest.main()
