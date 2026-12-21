# SPDX-License-Identifier: Apache-2.0
"""Revenue lines must account for each inpatient day exactly once."""
import datetime
import sys
from pathlib import Path
import unittest
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sim
sys.path.pop(0)


class InpatientDays(unittest.TestCase):
    def test_room_days_and_payments(self):
        world = sim.World()
        world.rng = Mock()
        world.rng.random.return_value = 0.9
        for reason, room in (("PSYCH", "0114"), ("OTHER", "0120")):
            for days in range(1, 5):
                for draw in range(4):
                    with self.subTest(reason=reason, days=days, draw=draw):
                        world.rng.randint.return_value = draw
                        claim = {"days": days, "icu": bool(draw), "reason": reason,
                                 "from": datetime.date(2025, 1, 1), "allowed": 100.03}
                        lines = world.ip_lines(claim)
                        beds = [(code, units) for code, _, units, _ in lines
                                if code in ("0200", "0114", "0120")]
                        icu = min(days, draw)
                        expected = [("0200", icu)] if icu else []
                        if days > icu:
                            expected.append((room, days - icu))
                        self.assertEqual(beds, expected)
                        self.assertAlmostEqual(sum(x[3] for x in lines[:len(beds)]),
                                               60.02 if icu else 35.01)
