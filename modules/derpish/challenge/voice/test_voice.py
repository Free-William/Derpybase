import unittest
from string import Formatter
from datetime import date
from trial import ARMS, PATTERNS, deck, score


class Trial(unittest.TestCase):
    def setUp(self):
        self.cards = list(deck())
        self.answers = [dict(id=c['id'], row=r.copy()) for c, _, r in self.cards]

    def test_slots(self):
        for arm in ARMS:
            cards = [(c, r) for c, a, r in self.cards if a == arm]
            self.assertEqual(len(set(c['answer'] for c, _ in cards)), 12)
            for c, r in cards:
                slots = [k for _, k, _, _ in Formatter().parse(PATTERNS[r['op']][arm]) if k]
                self.assertCountEqual(slots, r.keys() - {'op'})
                self.assertEqual(set(c), {'id', 'question', 'answer'})

    def test_hard_cases(self):
        for arm in ARMS:
            by_op = {r['op']: c['answer'].lower() for c, a, r in self.cards if arm == a}
            for term in ['r7', 'owner', 'ask', 'publish']:
                self.assertIn(term, by_op['refuse'])
            self.assertRegex(by_op['refuse'], "cannot|can't")
            with self.assertRaises(ValueError):
                date.fromisoformat('2026-02-29')
            for term in ['visit_date', '2026-02-29', 'calendar']:
                self.assertIn(term, by_op['hold'])
            self.assertRegex(by_op['hold'], 'corrected date|what date')
            self.assertRegex(by_op['hold'], 'hold|out of')
            for term in ['a7', '2 lines', 'order id', 'once', '1800 cents']:
                self.assertIn(term, by_op['join'])

    def test_diff(self):
        self.assertEqual([s['mean'] for s in score(self.answers)], [1, 1])
        for r in self.answers:
            for k in list(r['row']):
                old = r['row'].pop(k)
                self.assertEqual(sum(len(s['losses']) for s in score(self.answers)), 1)
                r['row'][k] = old
        self.answers[0]['row']['extra'] = True
        self.assertIn(1, list(score(self.answers))[0]['losses'])
        with self.assertRaises(ValueError):
            list(score(self.answers * 2))
        self.assertEqual([s['mean'] for s in score([])], [0, 0])
        self.assertEqual([s['mean'] for s in score([], True)], [None, None])

    def test_ratings(self):
        ratings = [dict(id=c['id'], rating=4) for c, _, _ in self.cards]
        ratings[0]['rating'] = 6
        self.assertEqual([(s['n'], s['mean']) for s in score(ratings, True)], [(11, 4), (12, 4)])
