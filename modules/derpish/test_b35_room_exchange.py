"""A room trade must leave both bookings intact or move both."""
import csv
from copy import deepcopy
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import compile as compiler
import derpish as d

SCOPE = 'calendar/booking'


class Exchange(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        lang = d.Language(packs=['booking'])
        cls.lang = lang
        cls.paths = {}
        for name in ('safe pair move', 'pair move reason', 'safe move'):
            key = name, SCOPE
            assert lang.programs[key]['approval'] == 'proposed'
            assert not d.round_trip(lang, *key)
            standalone = {}
            exec(compiler.to_python(lang, *key, data="sandbox"), standalone)
            cls.paths[name] = [lambda key=key, **kw: d.run(lang, *key, kw, data='sandbox'),
                               compiler.load_python(lang, *key, data="sandbox"), standalone['answer']]

    def check_pair(self, schedule, a, b, expected, reason):
        args = dict(schedule=schedule, first=a, second=b)
        before = deepcopy(args)
        for name, want in [('safe pair move', expected), ('pair move reason', reason)]:
            for run in self.paths[name]:
                got = run(**args)
                if want is None:
                    self.assertTrue(hasattr(got, 'note'), got)
                else:
                    self.assertEqual(got, want, args)
                self.assertEqual(args, before)

    def test_grid(self):
        for label, ok, why in d.check(self.lang):
            self.assertTrue(ok, (label, why))
        misses = total = 0
        with (HERE / 'packs/booking/pair-cases.csv').open() as stream:
            for r in csv.DictReader(stream):
                a = dict(id='01', room='A', start=int(r['a_start']), end=int(r['a_end']), note='keep')
                b = dict(id='1', room='B', start=int(r['b_start']), end=int(r['b_end']))
                c = dict(id='3', room=r['room'], start=int(r['start']), end=int(r['end']))
                rows = [c, b, a] if int(r['reverse']) else [a, b, c]
                x, y = dict(a, room='B'), dict(b, room='A')
                incoming = x if c['room'] == 'B' else y
                clear = c['room'] == 'C' or incoming['end'] <= c['start'] or c['end'] <= incoming['start']
                self.assertEqual(clear, bool(int(r['change'])))
                final = [x if t == a else y if t == b else t for t in rows]
                self.check_pair(rows, a, b, final if clear else rows, 'available' if clear else 'occupied')
                for order in ('ab', 'ba'):
                    state = rows
                    for k in order:
                        old, new = (a, x) if k == 'a' else (b, y)
                        state = self.paths['safe move'][1](schedule=state, original=old, proposal=new)
                    self.assertEqual(sum(t in state for t in (x, y)), int(r[order]))
                misses += clear and r['ab'] == r['ba'] == '0'
                total += 1
        self.assertEqual((total, misses), (672, 384))

    def test_identity_and_bad_inputs(self):
        a = dict(id='01', room='A', start=1, end=3)
        b = dict(a, id='1', room='B')
        for rows, reason in [([a], 'missing or duplicate'), ([a, b, b], 'missing or duplicate'),
                             ([a, dict(b, end=4)], 'stale'), ([a, b, dict(a, id='3')], 'occupied')]:
            self.check_pair(rows, a, b, rows, reason)
            self.check_pair(rows, b, a, rows, reason)
        self.check_pair([a, b], a, a, [a, b], 'same ticket')
        self.check_pair([a, b], a, dict(b, room='A'), [a, b], 'same room')
        self.check_pair([a, b, dict(b, end=None)], a, a, None, None)
        self.check_pair([a, b], None, b, None, None)


if __name__ == '__main__':
    unittest.main()
