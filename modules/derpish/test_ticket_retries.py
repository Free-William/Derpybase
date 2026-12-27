import unittest
import derpish
from ticket_retries import make_attempt_replay


class Attempts(unittest.TestCase):
    def test_attempts(self):
        for compiled in (False, True):
            replay = make_attempt_replay(compiled, data="sandbox")
            sale = ("a", "S")
            prefix = [sale, sale, sale]
            self.assertEqual(replay(1, prefix), (0, None, None))
            self.assertEqual(replay(1, prefix + [("b", "C"), sale]), (1, None, None))
            for item, note in [(("a", "C"), "conflicting retry"), (("b", "S"), "oversold"),
                               (derpish.Held("broken"), "broken"), (("", "S"), "bad attempt"),
                               (("b", "X"), "bad attempt")]:
                def stream():
                    yield from prefix
                    yield item
                    self.fail("read past first failure")
                self.assertEqual(replay(1, stream()), (None, 4, note))
            self.assertEqual(replay(1, []), (1, None, None))

    def test_every_short_stream(self):
        from itertools import product

        def expected(size, attempts):
            seen = {}
            free = size
            for n, (key, action) in enumerate(attempts, 1):
                if key in seen:
                    if seen[key] != action:
                        return None, n, "conflicting retry"
                    continue
                seen[key] = action
                free += -1 if action == "S" else 1
                if free < 0:
                    return None, n, "oversold"
                if free > size:
                    return None, n, "no seat to cancel"
            return free, None, None

        engines = [make_attempt_replay(mode, data="sandbox") for mode in (False, True)]
        for size in range(3):
            for length in range(5):
                for stream in product(list(product("abc", "SC")), repeat=length):
                    for replay in engines:
                        self.assertEqual(replay(size, iter(stream)), expected(size, stream), stream)
