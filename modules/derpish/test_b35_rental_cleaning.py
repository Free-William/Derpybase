# SPDX-License-Identifier: Apache-2.0
"""Check rental peak demand against a slot scan, including repeated bookings."""
import itertools
import unittest
from collections import Counter

import compile as cp
import derpish as dl


class RentalCleaning(unittest.TestCase):
    def test_schedules(self):
        lang = dl.Language(packs=["booking"])
        key = "rental summary", "calendar/booking"
        for state in ("unstated", "approved"):
            self.assertIsInstance(dl.run(lang, *key, {"rows": []}, data=state), dl.Held)
        generated = cp.load_python(lang, *key, data="sandbox")

        def check(rows):
            def peak(cleaning):
                return max(sum(r["qty"] for r in rows
                               if r["start"] <= t < r["end"] + cleaning * r["clean"])
                           for t in range(5))

            high = peak(True)
            want = dict(peak=high, short=max(0, high - 3), over=int(high > 3))
            self.assertEqual(dl.run(lang, *key, {"rows": rows}, data="sandbox"), want, rows)
            self.assertEqual(generated(rows), want, rows)
            return want["short"], high > 3 >= peak(False)

        check([])
        # A longer delay still blocks the next pickup, then frees stock exactly on time.
        for start, short in ((2, 1), (3, 0)):
            self.assertEqual(check([dict(start=0, end=1, qty=2, clean=2),
                                    dict(start=start, end=4, qty=2, clean=0)])[0], short)
        items = [dict(start=a, end=b, qty=q, clean=c)
                 for a, b in itertools.combinations(range(4), 2)
                 for q in (1, 2) for c in (0, 1)]
        shortages = Counter()
        missed = 0
        for bookings in itertools.product(items, repeat=3):
            short, hidden = check(list(bookings))
            shortages[short] += 1
            missed += hidden
        self.assertEqual(shortages, {0: 4440, 1: 4920, 2: 3348, 3: 1116})
        self.assertEqual(missed, 1512)


if __name__ == "__main__":
    unittest.main()
