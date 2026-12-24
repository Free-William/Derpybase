import unittest
import routes


class Routes(unittest.TestCase):
    def test_fallthrough(self):
        rows = [{'backend': 'code'}, {'backend': 'cloud'}]
        def attempt(row):
            return float(row['backend'] == 'cloud')
        self.assertEqual(routes.choose(rows, attempt), (1, 1, 1))
        self.assertEqual(routes.choose(rows, lambda _: 0.5), (0, 1, 2))
        self.assertEqual(routes.choose(rows, lambda _: 1), (1, 0, 0))

    def test_replay(self):
        report = routes.replay()
        self.assertEqual(len(report), 6)
        self.assertEqual(sum(r['cloud'] for r in report), 3)
        self.assertTrue(all(r['score'] == 1 for r in report))

    def test_translation(self):
        high = [dict(name='answer', word='count where', args='books|late')]
        self.assertIsNone(routes.translation('High to plain', high, lambda steps: False))
        result = routes.translation('High to plain', high, lambda steps: [s['word'] for s in steps] == ['keep', 'count'])
        self.assertEqual(result[-1]['name'], 'answer')
        self.assertIsNone(routes.translation('synthetic phrasing', 'unknown', self.fail))
