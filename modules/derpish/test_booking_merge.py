"""One diary at a time. A minute belongs to the union iff any input covers it."""
import itertools
import unittest

import compile as cc
import derpish as dl


class Booking(unittest.TestCase):
    def test_merge(self):
        lang = dl.Language(packs=["booking"])
        key = "merge free intervals", "calendar/booking"
        compiled = cc.load_python(lang, *key)
        spans = [{"start": a, "end": b} for a, b in itertools.combinations(range(-1, 4), 2)]
        for size in range(4):
            for rows in itertools.combinations_with_replacement(spans, size):
                occupied = {m for r in rows for m in range(r["start"], r["end"])}
                want = []
                for m in sorted(occupied):
                    if not want or want[-1]["end"] != m:
                        want.append({"start": m, "end": m})
                    want[-1]["end"] += 1
                diary = list(reversed(rows))
                self.assertEqual(dl.run(lang, *key, {"diary": diary}), want)
                self.assertEqual(compiled(diary), want)
        for bad in [{}, {"start": False, "end": 2}, {"start": 1, "end": 1}, {"start": 3, "end": 2}]:
            diary = spans[:1] + [bad]
            self.assertIsInstance(dl.run(lang, *key, {"diary": diary}), dl.Held)
            self.assertIsInstance(compiled(diary), dl.Held)

    def test_room_inputs(self):
        lang = dl.Language(packs=["booking"])
        key = "book one room", "calendar/booking"
        ns = {}
        exec(cc.to_python(lang, *key), ns)
        free = [dict(start=0, end=30)]
        good = dict(name="Z", diary=free)
        for path, call, held in [
                ("run", lambda **kw: dl.run(lang, *key, kw), dl.Held),
                ("loaded", cc.load_python(lang, *key), dl.Held),
                ("standalone", ns["answer"], ns["Held"])]:
            def book(rooms):
                return call(first=free, second=free, rooms=rooms, duration=15)

            for bad in [None, True, 1, "", "  ", "\t", [], {}, held("unknown")]:
                for row in [dict(name=bad, diary=free), dict(diary=free), None]:
                    for rooms in ([row, good], [good, row]):
                        with self.subTest(path=path, rooms=rooms):
                            result = book(rooms)
                            self.assertIsInstance(result, held)
                            if row is None:
                                expected = held("missing collection", "missing")
                            elif "name" not in row:
                                expected = held("nothing kept under 'name'", "missing")
                            elif isinstance(bad, held):
                                expected = bad
                            elif bad is None or isinstance(bad, str):
                                expected = held("room name needs nonblank text")
                            else:
                                expected = held("%s is not text" % bad, "cannot judge")
                            self.assertEqual(result, expected)
            for diary in [None, 1, True, {}, "", [{}]]:
                with self.subTest(path=path, diary=diary):
                    self.assertIsInstance(book([dict(name="A", diary=diary), good]), held)
            self.assertIsInstance(book([dict(name="A"), good]), held)
            self.assertEqual(book([dict(name="A", diary=[]), good]), dict(room="Z", start=0, end=15))
            for diary in [free, [], [dict(start=15, end=30)]]:
                for rooms in ([good, dict(name="Z", diary=diary)], [dict(name="Z", diary=diary), good]):
                    with self.subTest(path=path, rooms=rooms):
                        result = book(rooms)
                        self.assertEqual(result["act"], "ask")
                        self.assertIn("room", result["what"])

    def test_one_room(self):
        lang = dl.Language(packs=["booking"])
        key = "book one room", "calendar/booking"
        compiled = cc.load_python(lang, *key)

        def diary(bits):
            # Give the program individual minutes, including touching intervals.
            return [{"start": i, "end": i + 1} for i in range(3) if bits & (1 << i)]

        def check_case(p, q, a, b, duration, interpret):
            rooms = [{"name": "B", "diary": diary(b)}, {"name": "A", "diary": diary(a)}]
            args = dict(first=diary(p), second=diary(q), rooms=rooms, duration=duration)
            want = next(({"room": name, "start": i, "end": i + duration}
                         for i in range(4 - duration) for name, mask in [("A", a), ("B", b)]
                         if all((p & q & mask) & (1 << j) for j in range(i, i + duration))), None)
            answers = [compiled(**args)]
            if interpret:
                answers.append(dl.run(lang, *key, args))
            for answer in answers:
                if want is None:
                    self.assertIsInstance(answer, dl.Held, args)
                else:
                    self.assertEqual(answer, want, args)
            return want is not None

        # Later availability, impossible pooled room, a tie and an empty diary.
        for case in [(7, 7, 6, 1, 2), (7, 7, 2, 1, 2), (7, 7, 7, 7, 3), (0, 7, 7, 7, 1)]:
            check_case(*case, True)
        hits = sum(check_case(p, q, a, b, duration, False)
                   for p, q, a, b in itertools.product(range(8), repeat=4) for duration in (1, 2, 3))
        self.assertEqual(hits, 2121)
        for bad in [0, -1, True, "2", None]:
            self.assertIsInstance(compiled(diary(7), diary(7), [{"name": "A", "diary": diary(7)}], bad), dl.Held)


if __name__ == "__main__":
    unittest.main()
