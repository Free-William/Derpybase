"""Property occupancy counts distinct (room, local date) pairs."""
from datetime import date, timedelta
from itertools import permutations
import unittest

import compile as cc
import derpish as d


class Occupancy(unittest.TestCase):
    def test_room_nights(self):
        lang = d.Language(packs=["booking"])
        key = "occupied room nights", "calendar/booking"
        pivot = date(2024, 3, 1)
        rows = [dict(room=r, arrival=pivot + timedelta(days=a), departure=pivot + timedelta(days=b))
                for r, a, b in [("A", -2, 1), ("A", 0, 2), ("B", -1, 1), ("C", 0, 0)]]
        pairs = {(row["room"], row["arrival"] + timedelta(days=i)) for row in rows
                 for i in range((row["departure"] - row["arrival"]).days)}
        self.assertEqual((len(pairs), len({day for _, day in pairs})), (6, 4))
        self.assertIn(key, lang.programs)
        compiled = cc.load_python(lang, *key)
        for stays in [list(p) for p in permutations(rows)] + [[], rows * 2, rows[3:]]:
            expected = 6 if len(stays) >= 4 else 0
            self.assertEqual(d.run(lang, *key, {"stays": stays}), expected)
            self.assertEqual(compiled(stays), expected)
        self.assertFalse(d.round_trip(lang, *key))
