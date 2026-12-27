#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Tests for B35 room turnover buffer companion programs in packs/booking."""
import itertools
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import compile as cp
import derpish as dl

SCOPE = "calendar/booking"


def _three_paths(T, prog):
    ns = {}
    exec(cp.to_python(T, prog, SCOPE), ns)
    takes = T.program(prog, SCOPE)["takes"].split("|")
    return [
        ("interp", lambda **kw: dl.run(T, prog, SCOPE, {k: kw[k] for k in takes}), dl.Held),
        ("loaded", cp.load_python(T, prog, SCOPE), dl.Held),
        ("standalone", ns["answer"], ns["Held"]),
    ]


def _spans(mask, base):
    return [{"start": base + i, "end": base + i + 1} for i in reversed(range(4)) if (mask >> i) & 1]


class TestB35RoomBuffers(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.T = dl.Language(packs=["booking"])
        cls.paths = _three_paths(cls.T, "book with buffers")
        cls.orig_paths = _three_paths(cls.T, "book one room")

    def test_pack_checks_round_trip_and_frozen_words(self):
        self.assertEqual(len(dl.Language().words), 132)
        fails = [(tid, msg) for tid, ok_flag, msg in dl.check(self.T) if not ok_flag]
        self.assertEqual(fails, [], fails)
        for prog in ("trim room span", "trim room diary", "book with buffers"):
            self.assertEqual(dl.round_trip(self.T, prog, SCOPE), [], prog)
        with self.assertRaises(cp.NoSQL):
            cp.to_sql(self.T, "book with buffers", SCOPE, "requests")

    def test_touching_room_spans_merge_before_buffer_trim(self):
        """09:00-09:30 visit with 5m setup + 10m cleanup picks B (merged 08:55-09:40) and returns actual visit times."""
        people = [{"start": 540, "end": 570}]
        rooms = [
            {"name": "A", "diary": [{"start": 540, "end": 570}]},
            {"name": "B", "diary": [{"start": 550, "end": 580}, {"start": 535, "end": 550}]},
        ]
        for mode, fn, _H in self.paths:
            got = fn(first=people, second=people, rooms=rooms, duration=30, setup=5, cleanup=10)
            self.assertEqual(got, {"room": "B", "start": 540, "end": 570}, mode)
        # Existing caller without buffers still picks A by alphabetical tie-break
        for mode, fn, _H in self.orig_paths:
            got = fn(first=people, second=people, rooms=rooms, duration=30)
            self.assertEqual(got, {"room": "A", "start": 540, "end": 570}, mode)

    def test_2048_minute_mask_schedules_match_independent_oracle(self):
        """All 2,048 (setup, cleanup, duration, room-A, room-B) schedules match the occupied-minute oracle across 3 paths."""
        offers = unavailable = 0
        for setup, cleanup, duration in itertools.product(range(2), range(2), (1, 2)):
            for a, b in itertools.product(range(16), repeat=2):
                base = [-2, 1439, 2**53 + 1, 0][(a + b) % 4]
                first_mask = 15 if a % 2 else 14
                second_mask = 15 if b % 2 else 7
                rooms = [
                    {"name": "B", "diary": _spans(b, base)},
                    {"name": "A", "diary": _spans(a, base)},
                ]
                args = dict(
                    first=_spans(first_mask, base),
                    second=_spans(second_mask, base),
                    rooms=rooms,
                    duration=duration,
                    setup=setup,
                    cleanup=cleanup,
                )
                want = next(
                    (
                        {"room": name, "start": base + i, "end": base + i + duration}
                        for i in range(setup, 5 - duration - cleanup)
                        for name, mask in (("A", a), ("B", b))
                        if all((first_mask & second_mask) & (1 << j) for j in range(i, i + duration))
                        and all(mask & (1 << j) for j in range(i - setup, i + duration + cleanup))
                    ),
                    None,
                )
                if want is None:
                    unavailable += 1
                else:
                    offers += 1
                for mode, fn, H in self.paths:
                    got = fn(**args)
                    if want is None:
                        self.assertIsInstance(got, H, (mode, args, got))
                        self.assertEqual(got.note, "no room free for full visit", (mode, args, got))
                    else:
                        self.assertEqual(got, want, (mode, args, got))
        self.assertEqual(offers, 1031)
        self.assertEqual(unavailable, 1017)

    def test_invalid_buffers_malformed_diaries_and_room_name_guards(self):
        free = [{"start": 0, "end": 10}]
        for field in ("setup", "cleanup"):
            for bad in (-1, None, True, False, 1.0, "1", [], {}):
                args = dict(first=free, second=free, rooms=[{"name": "A", "diary": free}], duration=2, setup=1, cleanup=1)
                args[field] = bad
                for mode, fn, H in self.paths:
                    got = fn(**args)
                    self.assertIsInstance(got, H, (mode, field, bad, got))
                    self.assertEqual(got.note, "need nonnegative whole minute buffers", (mode, field, bad, got))

        # Held buffer input holds cleanly
        for mode, fn, H in self.paths:
            got = fn(first=free, second=free, rooms=[{"name": "A", "diary": free}],
                     duration=2, setup=H("upstream"), cleanup=0)
            self.assertIsInstance(got, H, mode)

        # Malformed diary inside a room still holds cleanly without crashing trim room diary
        bad_rooms = [{"name": "A", "diary": [{"start": "bad", "end": 10}]}]
        for mode, fn, H in self.paths:
            got = fn(first=free, second=free, rooms=bad_rooms, duration=2, setup=1, cleanup=1)
            self.assertIsInstance(got, H, (mode, got))
            self.assertEqual(got.note, "start 'bad' is not a whole number", (mode, got))
            self.assertEqual(got.kind, "cannot judge", mode)
            # A well-typed but reversed interval still needs the booking-level diagnostic.
            reversed_rooms = [{"name": "A", "diary": [{"start": 11, "end": 10}]}]
            invalid = fn(first=free, second=free, rooms=reversed_rooms, duration=2, setup=1, cleanup=1)
            self.assertIsInstance(invalid, H, mode)
            self.assertEqual(invalid.note, "check duration and free intervals", (mode, invalid))

        # Blank room name holds and duplicate room names ask cleanly
        for mode, fn, H in self.paths:
            got_blank = fn(first=free, second=free, rooms=[{"name": "  ", "diary": free}], duration=2, setup=1, cleanup=1)
            self.assertIsInstance(got_blank, H, (mode, got_blank))
            self.assertEqual(got_blank.note, "room name needs nonblank text", (mode, got_blank))

            got_dup = fn(
                first=free, second=free,
                rooms=[{"name": "A", "diary": free}, {"name": "A", "diary": free}],
                duration=2, setup=1, cleanup=1,
            )
            self.assertIsInstance(got_dup, dict, (mode, got_dup))
            self.assertEqual(got_dup.get("act"), "ask", (mode, got_dup))


if __name__ == "__main__":
    unittest.main()
