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

    def test_grouped_targets(self):
        targets = ['PRs 210-220 rooms', 'Groovy (PRs 129 142 162 170-173 186)',
                   'PR 183 + 190 voices', 'PR 192/209 code', 'PR 237 239 241 stills',
                   'PRs 329+331+344 README', 'PR #299 docs + PR 320 promises W1-W8']
        rows = [dict(id=f'C{i}', target=t, status='open') for i, t in enumerate(targets)]
        ids = [210, 215, 220, 129, 142, 162, 171, 186, 190, 209, 239, 241, 344, 320, 8, 221]
        merges = [dict(pr=str(n), merged='2028-03-06', sizeable='yes', title='feature',
                       pri='2', built_by='other', kind='code', beat_it_by='test', bar_set='one',
                       mode=' ', judge='') for n in ids]
        result = refresh(rows, [], merges, '2028-03-04', '2028-03-06')
        self.assertEqual([r['target'] for r in result[len(rows):]], ['PR 8 feature', 'PR 221 feature'])
        self.assertEqual((result[-1]['mode'], result[-1]['judge']), ('blind', 'other family'))

    def test_unknown_final(self):
        with self.assertRaisesRegex(ValueError, 'unknown challenge C99'):
            refresh([], [dict(id='C99', round='1', winner='x')], [], '2028-03-04', '2028-03-06')
