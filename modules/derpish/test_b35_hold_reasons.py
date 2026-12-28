"""Compare complete notes in order, including simultaneous failures."""
import unittest

from booking_preview import prepared
from test_b35_booking_grid import d, diary, engines, rows


class Reasons(unittest.TestCase):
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

    def test_simultaneous(self):
        for run in engines('book prepared room', 'booking-grid', 'room-buffers'):
            got = prepared(run, context=[], first=[], second=[], rooms=[dict(name='A', diary=[])],
                           posted=[], duration=0, now=0, requested=3)
            self.assertEqual(got.note, 'off the slot grid: 3; check duration and free intervals; '
                             'no notice stated; no horizon stated; no cleanup time stated for A; '
                             'no setup time stated for A; no starts posted')


if __name__ == '__main__':
    unittest.main()
