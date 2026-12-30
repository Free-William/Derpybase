# SPDX-License-Identifier: Apache-2.0
"""Replay every movement in time order, dispatching before evening receipts."""
import itertools
import unittest

import compile as cp
import derpish as dl


class Dispatch(unittest.TestCase):
    def test_running_balance(self):
        lang = dl.Language(packs=["ledger"])
        key = "dispatch risk", "business/ledger"
        for state in ("unstated", "approved"):
            self.assertIsInstance(dl.run(lang, *key, {"rows": []}, data=state), dl.Held)
        generated = cp.load_python(lang, *key, data="sandbox")
        moves = list(itertools.product(range(3), (-2, -1, 1, 2)))
        total = shortages = hidden = 0
        for length in range(4):
            for events in itertools.product(moves, repeat=length):
                balance = low = 2
                for _, delta in sorted(events):
                    balance += delta
                    low = min(low, balance)
                want = dict(closing=balance, extra=max(0, -low))
                rows = [dict(day=t, delta=q) for t, q in events]
                self.assertEqual(dl.run(lang, *key, {"rows": rows}, data="sandbox"), want, rows)
                self.assertEqual(generated(rows), want, rows)
                total += 1
                shortages += low < 0
                hidden += low < 0 <= balance
        self.assertEqual((total, shortages, hidden), (1885, 534, 210))


if __name__ == "__main__":
    unittest.main()
