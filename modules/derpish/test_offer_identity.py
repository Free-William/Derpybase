"""Recreate the double-release cases from the B35 offer expiry probe."""
import itertools
import unittest

from unittest.mock import patch

import ticketing


def take(space, waiting):
    chosen = []
    for rank, size in waiting.items():
        if size <= space:
            chosen.append(rank)
            space -= size
    return chosen, space


class OfferIdentity(unittest.TestCase):
    def test_gate(self):
        from offer_identity import make_offers
        lang = ticketing.derpish.Language(packs=["ticketing"])
        lang.program("cancel offer", ticketing.SCOPE).update(approval="proposed", approved_by="")
        with patch.object(ticketing.derpish, "Language", return_value=lang):
            for mode in (False, True):
                with self.assertRaisesRegex(ValueError, "program gate"):
                    make_offers(mode)

    def test_overlap_grid(self):
        from offer_identity import make_offers
        engines = [make_offers(mode, data="sandbox") for mode in (False, True)]
        overlaps = 0
        for capacity, sizes in itertools.product(range(1, 7), itertools.product(range(1, 5), repeat=4)):
            groups = dict(enumerate(sizes, 1))
            first, left = take(capacity, groups)
            waiting = {r: s for r, s in groups.items() if r not in first}
            for old in first:
                replacement, free = take(left + groups[old], waiting)
                pending = {r: s for r, s in waiting.items() if r not in replacement}
                doubled = free + groups[old]
                if doubled > capacity or not take(doubled, pending)[0]:
                    continue
                overlaps += 1
                for start in engines:
                    book = start("show", capacity, 0, 0, [dict(rank=r, size=groups[r]) for r in reversed(groups)])
                    self.assertEqual([r.rank for r in book.rows], first)
                    key = next(r.offer_id for r in book.rows if r.rank == old)
                    book.expire(key)
                    snapshot = book.rows
                    self.assertEqual([r.rank for r in snapshot], first + replacement)
                    self.assertEqual(len({r.offer_id for r in snapshot}), len(snapshot))
                    for row in snapshot:
                        self.assertEqual(row.size, groups[row.rank])
                        self.assertEqual(row.state, "expired" if row.rank == old else "held")
                    book.expire(key)
                    self.assertEqual(book.rows, snapshot)
                    self.assertEqual(book.free, free)
        self.assertEqual(overlaps, 923)

    def test_next_expiry_and_foreign_event(self):
        from offer_identity import make_offers
        for mode in (False, True):
            start = make_offers(mode, data="sandbox")
            groups = [dict(rank=i, size=1) for i in range(1, 5)]
            book = start("a", 3, 3, 1, groups)
            other = start("b", 3, 3, 1, groups)
            first = book.rows[0].offer_id
            book.expire(other.rows[0].offer_id)
            self.assertEqual(len(book.rows), 1)
            book.expire(first)
            book.expire(first)
            self.assertEqual([r.rank for r in book.rows], [1, 2])
            book.expire(book.rows[1].offer_id)
            self.assertEqual([(r.rank, r.state) for r in book.rows],
                             [(1, "expired"), (2, "expired"), (3, "held")])
            self.assertEqual(book.free, 0)


if __name__ == "__main__":
    unittest.main()
