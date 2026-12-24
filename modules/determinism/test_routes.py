import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import routes


class Routes(unittest.TestCase):
    def test_fallthrough(self):
        rows = routes.options_for('notes to actions to email')
        self.assertEqual([r['step'] for r in rows], ['first', 'fresh', 'other'])
        for invalid in (0.5, False, None):
            with self.subTest(invalid=invalid):
                decisions = iter([invalid, True])
                result = routes.choose(rows, lambda r: next(decisions))
                self.assertEqual(result, ('fresh', ['first', 'fresh'], ['first']))
        self.assertEqual(routes.choose(rows, lambda r: False),
                         ('held', ['first', 'fresh', 'other'], ['first', 'fresh', 'other']))

    def test_gates(self):
        for task, fn in [('D01', routes.claims), ('D02', routes.identity), ('D06', routes.tickets)]:
            answer = fn()
            self.assertTrue(routes.gate(task, answer))
            answer[next(iter(answer))] = 999
            self.assertFalse(routes.gate(task, answer))
        self.assertFalse(routes.gate('D03', dict(count='19', ask_user='which?')))
        self.assertFalse(routes.gate('D04', dict(code='def money_by_month(*a): return {}',
                                                step2={}, step3={}, held_in_production=None)))
        self.assertFalse(routes.gate('D05', dict(total_hours=7, email='Hi', actions=[])))

    def test_replay(self):
        with patch.dict(sys.modules, {'conditions': None}):
            decisions = routes.route_all()
        self.assertEqual(len(decisions), 72)
        self.assertEqual(len({(d['task'], d['condition']) for d in decisions}), 72)
        self.assertTrue(all(d['step'] == 'code' for d in decisions if d['task'] in ('D01','D02','D06')))

    def test_translation(self):
        high = [dict(name='answer', word='count where', args='books|late')]
        self.assertIsNone(routes.translation('High to plain', high, lambda steps: False))
        result = routes.translation('High to plain', high, lambda steps: [s['word'] for s in steps] == ['keep', 'count'])
        self.assertEqual(result[-1]['name'], 'answer')
        self.assertIsNone(routes.translation('synthetic phrasing', 'unknown', self.fail))

    def test_setup_boundaries(self):
        for i in range(12):
            setup = 'S%02d' % i
            options = routes.options_for('claims report', setup)
            self.assertEqual(options[0]['backend'], 'code')
            models = {r['model'] for r in options if r['backend'] == 'cloud'}
            if i in (7, 8):
                self.assertFalse(models)
            elif i not in (0, 10, 11):
                self.assertEqual(len(models), 1)
        with self.assertRaises(ValueError):
            routes.route_all('typo')
        local = routes.route_all('S07')
        self.assertEqual(sum(d['cloud'] for d in local), 0)
        self.assertEqual(sum(d['step'] == 'held' for d in local), 36)

    def test_missing_pass_is_not_a_catch(self):
        rows = routes.options_for('notes to actions to email')
        def attempt(row):
            if row['step'] == 'fresh':
                raise FileNotFoundError
            if row['step'] == 'first':
                raise ValueError('malformed reply')
            return True
        self.assertEqual(routes.choose(rows, attempt), ('other', ['first', 'other'], ['first']))
