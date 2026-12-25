import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import run_score as s


class Replay(unittest.TestCase):
    def test_reference(self):
        refs = s.references()
        self.assertEqual(len(refs), 197)
        for key, (program, fixtures) in refs.items():
            self.assertGreaterEqual(len(fixtures), 2, key)
            self.assertTrue(s.same(program, program, fixtures), key)
            self.assertGreater(len({str(s.execute(program, q)) for q in fixtures}), 1, key)

    def test_boundary(self):
        program, fixtures = s.references()['cb002', '1']
        self.assertFalse(s.same(program, ['more than', '$x', 20], fixtures))
        self.assertFalse(s.same(program, ['at least', '$x', 19], fixtures))

    def test_coverage(self):
        rows = s.replay()
        self.assertEqual(len(rows), 197 * 4)
        self.assertEqual({r['cat'] for r in rows if r['run']}, set('C04 C05 C06 C10 C11 C12 C13'.split()))
        disagreements = [r for r in rows if r['run'] and r['run'] != r['judge']]
        self.assertEqual(len(disagreements), 9)
        self.assertCountEqual(s.read(s.HERE / 'rows/w02_disagreements.csv'), disagreements)
        self.assertTrue(all(not r['run'] for r in rows if r['model'] == 'control-haiku'))

    def test_friday_intruder(self):
        # Counterexample by Codex on DERPY. The rank and weekday are different elements.
        rank, _ = s.references()['cb001', '1']
        weekday, _ = s.references()['cb001', '2']
        def result(sales, predicate):
            times = [t for day, t in sales if s.execute(predicate, {'x': day})]
            return s.execute(rank, {'x': times})
        sales = [('Saturday', t) for t in (10, 8, 9)]
        self.assertEqual(result(sales, weekday), result(sales, True))
        sales.append(('Friday', 7))
        self.assertEqual(result(sales, weekday), [8, 9, 10])
        self.assertEqual(result(sales, True), [7, 8, 9])
        sales.append(('Saturday', 6))
        self.assertEqual(result(sales, weekday), [6, 8, 9])
