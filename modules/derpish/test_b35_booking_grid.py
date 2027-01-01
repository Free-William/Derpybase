"""Synthetic booking previews. Exercise the same boundary on all three engines."""
import csv
import unittest
from pathlib import Path

import compile as compiler
import derpish as d

ROOT = Path(__file__).parent / 'examples'


def rows(folder, name):
    with (ROOT / folder / (name + '.csv')).open(encoding='utf8', newline='') as f:
        return list(csv.DictReader(f))


def engines(name, *folders):
    lang = d.Language(packs=['booking'])
    scope = 'calendar/booking'
    keys = []
    for folder in folders:
        for row in rows(folder, 'programs'):
            key = row['program'], row['scope']
            if key in lang.programs or row['approval'] != 'proposed' or row['approved_by']:
                raise ValueError(key)
            keys.append(key)
            lang.programs[key] = row
            lang.steps[key] = []
        for step in rows(folder, 'steps'):
            lang.steps[step['program'], step['scope']].append(step)
    for key in keys:
        if d.round_trip(lang, *key):
            raise ValueError(key)
    key = name, scope
    ns = {}
    exec(compiler.to_python(lang, *key, data='sandbox'), ns)
    return [lambda **kw: d.run(lang, *key, kw, data='sandbox'),
            compiler.load_python(lang, *key, data='sandbox'), ns['answer']]


def diary(mask):
    return [dict(start=i, end=i+1) for i in range(3, -1, -1) if mask & (1 << i)]


class Grid(unittest.TestCase):
    def test_rounding_counterexamples(self):
        from booking_preview import preview
        cases = rows('booking-grid', 'cases')
        self.assertEqual(len(cases), 466)
        for run in engines('book posted start', 'booking-grid'):
            for r in cases:
                a, z, t = (int(r[k]) for k in ('visitor', 'z', 'duration'))
                rooms = [dict(name='Z', diary=diary(z)), dict(name='A', diary=diary(a ^ z))]
                got = preview(run, first=diary(a), second=diary(15), rooms=rooms,
                              duration=t, posted=list(map(int, r['posted'].split())))
                if r['start'] == 'held':
                    self.assertIsInstance(got, d.Held)
                    self.assertEqual(got.note, 'no room free for full visit')
                else:
                    start = int(r['start'])
                    self.assertEqual(got, dict(room=r['room'], start=start, end=start+t))

    def test_grid_container(self):
        from booking_preview import preview
        for run in engines('book posted start', 'booking-grid'):
            data = dict(first=diary(15), second=diary(15), duration=1,
                        rooms=[dict(name='A', diary=diary(15))])
            for requested in (Ellipsis, 0):
                for posted in (None, {0: False}, iter([0]), '0', 0):
                    got = preview(run, posted=posted, requested=requested, **data)
                    self.assertIsInstance(got, d.Held)
                    self.assertEqual(got.note, 'posted times need a list or tuple')
                for posted in ([0], (0,)):
                    got = preview(run, posted=posted, requested=requested, **data)
                    self.assertEqual(got, dict(room='A', start=0, end=1))

    def test_exact_request(self):
        from booking_preview import preview
        for run in engines('book posted start', 'booking-grid'):
            data = dict(first=diary(15), second=diary(15), duration=1,
                        rooms=[dict(name='A', diary=diary(15))], posted=[2, 0])
            for value in (1, 2.0, False, '2', None):
                self.assertEqual(preview(run, requested=value, **data).note,
                                 f'off the slot grid: {value}')
            self.assertEqual(preview(run, requested=2, **data)['start'], 2)
            self.assertEqual(preview(run, **dict(data, posted=[0, 1.5])).note,
                             'off the slot grid: 1.5')


if __name__ == '__main__':
    unittest.main()
