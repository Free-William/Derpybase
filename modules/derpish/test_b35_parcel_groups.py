"""A broken scan holds its entire parcel, even if a different scan looks newer."""
import csv
from itertools import permutations
import json
from pathlib import Path
import unittest

import compile as c
import derpish as d

KEY = 'parcel results', 'business/order disputes'


def scan(parcel, minute, state):
    return dict(parcel=parcel, minute=minute, state=state)


class Parcels(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        lang = d.Language(packs=['order-disputes'])
        cls.lang = lang
        assert lang.programs[KEY]['approval'] == 'proposed'
        ns = {}
        exec(c.to_python(lang, *KEY, data="sandbox"), ns)
        cls.engines = [lambda it: d.run(lang, *KEY, dict(it=it), data='sandbox'),
                       c.load_python(lang, *KEY, data="sandbox"), ns['answer']]

    def test_contract(self):
        for label, ok, why in d.check(self.lang):
            self.assertTrue(ok, (label, why))

    def test_other_ties(self):
        for run in self.engines:
            for states, note in [(('sent', 'returned'), 'returned and sent'),
                                 (('returned', 'sent', 'delivered'), 'delivered and returned and sent')]:
                for order in permutations(states):
                    rows = [scan('B', 3, s) for s in order]
                    self.assertEqual(run(rows)['B'], d.Held('conflicting scans: ' + note, 'disagree'))
            source = d.Held('carrier offline', 'missing')
            self.assertEqual(run([scan('B', 2, source), scan('B', 3, 'sent')])['B'], source)
        self.assertIsInstance(d.run(self.lang, *KEY, {'it': []}, data='approved'), d.Waits)

    def test_orders(self):
        with (Path(__file__).parent / 'packs/order-disputes/parcel-cases.csv').open() as f:
            for case in csv.DictReader(f):
                rows = [scan('A', 9, 'sent'), scan('A', 10, 'returned'),
                        scan('B', 2, 'delivered'), dict(parcel='B', **json.loads(case['extra']))]
                for order in permutations(rows):
                    for run in self.engines:
                        got = run(list(order))
                        self.assertEqual(list(got), ['A', 'B'])
                        self.assertEqual(got['A'], 'returned')
                        if case['note']:
                            self.assertIsInstance(got['B'], d.Held, case)
                            self.assertIn(case['note'], got['B'].note, case)
                            if case['kind']:
                                self.assertEqual(got['B'].kind, case['kind'])
                        else:
                            self.assertEqual(got['B'], case['answer'])

    def test_identity_and_multiple_faults(self):
        for run in self.engines:
            self.assertEqual(run([]), {})
            for key in (..., None, '', ' ', ' A', 'A ', 0, False, []):
                orphan = dict(minute=5, state='sent')
                if key is not ...:
                    orphan['parcel'] = key
                got = run([orphan, scan('A', 1, 'returned')])
                self.assertEqual(got['A'], 'returned')
                self.assertEqual(len(got), 2)
                held = next(k for k in got if k != 'A')
                self.assertIsInstance(held, d.Held)
                self.assertEqual(got[held], held)
            rows = [scan('A', True, 'sent'), scan('A', 7, 'returned'),
                    scan('B', 2, 'sent'), scan('C', 5, None), scan('C', 5, 'sent')]
            for order in (rows, rows[::-1]):
                got = run(order)
                self.assertEqual(list(got), ['A', 'B', 'C'])
                self.assertIn('minute', got['A'].note)
                self.assertEqual(got['B'], 'sent')
                self.assertIn('state', got['C'].note)


if __name__ == '__main__':
    unittest.main()
