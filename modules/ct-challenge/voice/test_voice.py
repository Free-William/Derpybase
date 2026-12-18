import io
import unittest
from contextlib import redirect_stdout
from string import Formatter
from voice import *


class Trial(unittest.TestCase):
    def test_slots(self):
        with (ROOT / 'cases.csv').open(newline='') as f:
            for row in csv.DictReader(f):
                for voice in ('plain', 'critter'):
                    slots = {int(i) for _, i, _, _ in Formatter().parse(row[voice]) if i is not None}
                    self.assertEqual(slots, set(range(len(json.loads(row['args'])))))

    def test_fixtures(self):
        rows = {op: args for _, _, _, _, (op, *args) in trial()}
        self.assertLess(*rows['refuse'])
        self.assertEqual(rows['hold'], ['start money', 7])
        visits, badges = ['a', 'a', 'b'], ['a', 'a']
        matches = [badges.count(person) for person in visits]
        self.assertEqual(rows['join'], ['visits', 'badges', 'person', len(matches),
                                        max(matches), matches.count(0)])
        self.assertEqual(sum(max(1, n) for n in matches), 5)
        first, any_leg, extra = rows['ask']
        self.assertEqual(first + extra, any_leg)
        boxes, hours, rate, served = rows['minimum']
        self.assertEqual(min(boxes, hours * rate), served)
        self.assertLess(hours * rate, boxes)  # clock runs out first
        self.assertEqual(rows['fix'], ['Tuesday', 'Friday', 8, 6])

    def test_score(self):
        answers = {k: [row, 3, True] for k, _, _, _, row in trial()}
        self.assertEqual(len(answers), 12)
        answers['R'][0][1:3] = ['Friday', 'Tuesday']
        out = io.StringIO()
        with redirect_stdout(out):
            score(answers)
        self.assertIn('R expected', out.getvalue())
        self.assertIn('critter exact 5', out.getvalue())
        self.assertIn('plain exact 6', out.getvalue())
        del answers['R']
        self.assertRaises(ValueError, score, answers)
