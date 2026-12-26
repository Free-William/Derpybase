from itertools import product
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from unittest.mock import patch
import ticketing
from ticketing import make_replay


class Resale(unittest.TestCase):
    def test_proposed_replay_waits(self):
        language = ticketing.derpish.Language(packs=["ticketing"])
        language.program("seat change", ticketing.SCOPE).update(approval="proposed", approved_by="")
        with patch.object(ticketing.derpish, "Language", return_value=language):
            for compiled in (False, True):
                for state in ("unstated", "approved"):
                    with self.assertRaisesRegex(ValueError, "program gate"):
                        make_replay(compiled, data=state)

    def test_prefixes(self):
        for compiled in (False, True):
            replay = make_replay(compiled, data="sandbox")
            hidden = invalid = 0
            for size in range(1, 5):
                for length in range(9):
                    for events in product("SC", repeat=length):
                        sold = 0
                        for index, event in enumerate(events, 1):
                            sold += 1 if event == "S" else -1
                            if not 0 <= sold <= size:
                                reason = "oversold" if sold > size else "no seat to cancel"
                                expected = None, index, reason
                                invalid += 1
                                hidden += 0 <= events.count("S") - events.count("C") <= size
                                break
                        else:
                            expected = size - sold, None, None
                        self.assertEqual(replay(size, iter(events)), expected, (size, events))
            self.assertEqual((invalid, hidden), (1780, 645))
            self.assertEqual(replay(1, "X"), (None, 1, "unknown event"))
            self.assertEqual(replay(1, "CSS"), (None, 1, "no seat to cancel"))
            with self.assertRaises(ValueError):
                replay(True, "")
