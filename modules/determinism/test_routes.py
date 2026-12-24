import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import routes


class Routing(unittest.TestCase):
    def test_reject_then_hold(self):
        bad = {'count': 5, 'avg_age_days': 15.5, 'oldest_id': 'B2', 'closing_by_2026_12_24': None}
        rows = [dict(backend='cloud', model='haiku'), dict(backend='code', model='tickets')]
        answer, calls, catches = routes.choose('D06', rows, lambda model: bad)
        self.assertEqual((answer['count'], calls, catches), (4, 1, 1))
        self.assertEqual(routes.choose('D06', rows[:1], lambda model: bad), (None, 1, 1))

    def test_ambiguity(self):
        result = routes.visits()
        self.assertIn('14', result['count'])
        self.assertIn('19', result['count'])
        self.assertFalse(routes.gate('D03', dict(result, hit_target=True)))

    def test_no_cloud(self):
        self.assertEqual(routes.claims()['total_paid'], 320)
        self.assertEqual(routes.identity()['people'], 3)
        self.assertEqual(routes.tickets()['oldest_id'], 'B2')

    def test_reconcile(self):
        self.assertFalse(routes.gate('D01', dict(routes.claims(), pmpm_feb=350)))
        self.assertFalse(routes.gate('D02', dict(routes.identity(), top_first_half='4TR9DE2QA55')))
        self.assertTrue(routes.gate('D01', routes.claims()))
        self.assertTrue(routes.gate('D02', routes.identity()))

    def test_serialized(self):
        reply = routes.json.dumps(routes.tickets())
        self.assertEqual(routes.choose('D06', [dict(model='haiku', backend='cloud')],
                                       lambda model: reply)[1:], (1, 0))
