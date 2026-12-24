import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import unittest
from refresh import refresh


class Sweep(unittest.TestCase):
    def test_replay(self):
        old = dict(id='C09', pri='1', round='3', status='in round', target='PR 2 old',
                   next_due='', taken_by='someone', result='old')
        final = dict(id='C09', round='3', final='2028-02-20', winner='new bar')
        pr = dict(pr='20', merged='2028-03-05', sizeable='yes', title='feature',
                  pri='2', built_by='other', kind='code', beat_it_by='test', bar_set='one')
        before = refresh([old], [final], [], '2028-03-04', '2028-03-05')
        self.assertEqual(before[0]['next_due'], '2028-03-05')
        run = lambda rows: refresh(rows, [final], [pr, pr], '2028-03-04', '2028-03-06')
        result = run(before)
        self.assertEqual(run(result), result)
        self.assertEqual([r['id'] for r in result], ['C09', 'C10'])
        self.assertEqual(result[0]['bar_set'], 'new bar')
        self.assertEqual(result[0]['round'], '4')
        self.assertEqual(result[0]['taken_by'], '')
        self.assertEqual(old['status'], 'in round')
        self.assertEqual(refresh([dict(old, pri='2')], [final], [], '2028-02-01',
                                 '2028-02-21')[0]['next_due'], '2028-03-12')
        for change in [dict(sizeable='no'), dict(merged='2028-03-04'), dict(merged='')]:
            self.assertFalse(refresh([], [], [dict(pr, **change)], '2028-03-04', '2028-03-06'))
        with self.assertRaises(ValueError):
            refresh([old], [final, dict(final, winner='other')], [], '2028-03-04', '2028-03-06')
