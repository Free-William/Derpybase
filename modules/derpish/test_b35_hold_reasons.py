"""Compare complete notes in order, including simultaneous failures."""
import unittest

from booking_preview import prepared
from test_b35_booking_grid import d, diary, engines, rows


class Reasons(unittest.TestCase):
    def test_malformed_diaries(self):
        args = dict(context=rows('room-buffers', 'context'), first=diary(15), second=diary(15),
                    rooms=[dict(name='A', diary=diary(15))], duration=1, now=0, posted=[1])
        note = 'check duration and free intervals'

        def reject(expected=note, **changes):
            got = prepared(self.fail, **dict(args, **changes))
            self.assertIsInstance(got, d.Held)
            self.assertEqual(got.note, expected)

        for key in ('first', 'second', 'room'):
            stream = iter(diary(15))
            for bad in (None, {}, stream, [None], [{}], [dict(start=True, end=2)]):
                reject(**({'rooms': [dict(name='A', diary=bad)]} if key == 'room' else {key: bad}))
            self.assertEqual(list(stream), diary(15))
        reject(rooms=[dict(name='A')])
        reject('off the slot grid: 4; ' + note + '; check current minute',
               requested=4, first=None, now=None)

    def test_window(self):
        cases = rows('hold-reasons', 'cases')
        self.assertEqual(len(cases), 1536)
        self.assertEqual(sum(r['start'] == 'held' for r in cases), 1173)
        self.assertEqual(sum('no posted start' in r['reasons'] for r in cases), 740)
        for run in engines('book prepared room', 'booking-grid', 'room-buffers'):
            for r in cases:
                context = [dict(key=k, room='', minutes=r[k]) for k in ('notice', 'horizon')]
                context += [dict(key=k, room='A', minutes=0) for k in ('setup', 'cleanup')]
                t = int(r['duration'])
                got = prepared(run, context=context, first=diary(15), second=diary(15),
                               rooms=[dict(name='A', diary=diary(15*int(r['free'])))],
                               posted=list(map(int, r['posted'].split())), duration=t, now=int(r['now']))
                if r['start'] == 'held':
                    self.assertIsInstance(got, d.Held)
                    self.assertEqual(got.note, r['reasons'], r)
                else:
                    start = int(r['start'])
                    self.assertEqual(got, dict(room='A', start=start, end=start+t))

    def test_independent_availability(self):
        from itertools import product
        buffers = [dict(key=k, room='A', minutes=0) for k in ('setup', 'cleanup')]
        for run in engines('book prepared room', 'booking-grid', 'room-buffers'):
            for notice, horizon, clock, free in product((False, True), repeat=4):
                context = buffers.copy()
                expected = []
                for key, present, minutes in [('notice', notice, 0), ('horizon', horizon, 3)]:
                    if present:
                        context.append(dict(key=key, room='', minutes=minutes))
                    else:
                        expected.append('no ' + key + ' stated')
                if not clock:
                    expected.append('check current minute')
                if not free:
                    expected.append('no shared slot for full visit')
                got = prepared(run, context=context, first=diary(15), second=diary(15),
                               rooms=[dict(name='A', diary=diary(15 if free else 0))],
                               posted=[0], duration=1, now=0 if clock else None)
                if expected:
                    self.assertIsInstance(got, d.Held)
                    self.assertEqual(got.note, '; '.join(expected))
                else:
                    self.assertEqual(got, dict(room='A', start=0, end=1))

    def test_no_diagnostic_without_buffers(self):
        got = prepared(self.fail, context=[], first=[], second=[], rooms=[dict(name='A', diary=[])],
                       posted=[0], duration=1, now=None)
        self.assertEqual(got.note, 'no notice stated; no horizon stated; no cleanup time stated for A; '
                         'no setup time stated for A; check current minute')

    def test_simultaneous(self):
        for run in engines('book prepared room', 'booking-grid', 'room-buffers'):
            got = prepared(run, context=[], first=[], second=[], rooms=[dict(name='A', diary=[])],
                           posted=[], duration=0, now=0, requested=3)
            self.assertEqual(got.note, 'off the slot grid: 3; check duration and free intervals; '
                             'no notice stated; no horizon stated; no cleanup time stated for A; '
                             'no setup time stated for A; no starts posted')


if __name__ == '__main__':
    unittest.main()
