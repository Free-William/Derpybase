"""Missing policy rows must never silently supply zero."""
import unittest

from test_b35_booking_grid import diary, engines, rows


class Buffers(unittest.TestCase):
    def test_prepared_grid(self):
        from booking_preview import prepared
        data = dict(context=rows('room-buffers', 'context'), first=diary(15), second=diary(15),
                    rooms=[dict(name='A', diary=diary(15))], duration=1, now=0)
        for run in engines('book prepared room', 'booking-grid', 'room-buffers'):
            for requested in (Ellipsis, 1):
                for posted in (None, 0, {}, {1: False}, iter([1]), '1'):
                    got = prepared(run, posted=posted, requested=requested, **data)
                    self.assertEqual(got.note, 'posted times need a list or tuple')
                for posted in ([1], (1,)):
                    got = prepared(run, posted=posted, requested=requested, **data)
                    self.assertEqual(got, dict(room='A', start=1, end=2))

    def test_context(self):
        from booking_preview import prepared
        context = rows('room-buffers', 'context')
        data = dict(first=diary(6), second=diary(6), duration=2, now=0, posted=[2, 1, 0],
                    rooms=[dict(name='A', diary=diary(15)), dict(name='Z', diary=diary(2))])
        for run in engines('book prepared room', 'booking-grid', 'room-buffers'):
            def check(ctx, **kw):
                return prepared(run, context=ctx, **dict(data, **kw))

            self.assertEqual(check(context), dict(start=1, end=3, room='A'))
            for i, row in enumerate(context):
                expected = 'no ' + row['key'] + (' time stated for ' + row['room']
                                                if row['room'] else ' stated')
                self.assertEqual(check(context[:i]+context[i+1:]).note, expected)
                for bad in ('-1', '1.0', '', True, None):
                    changed = context.copy()
                    changed[i] = dict(row, minutes=bad)
                    self.assertIn(row['key'], check(changed).note)
                self.assertIn(row['key'], check(context+[row]).note)
            for mask in (7, 14):
                rooms = [dict(name='A', diary=diary(mask))]
                self.assertIn('no shared slot', check(context, rooms=rooms).note)
            for k, v in [('notice', '2'), ('horizon', '1')]:
                changed = [dict(r, minutes=v) if r['key'] == k else r for r in context]
                expected = ('no shared slot for full visit' if k == 'notice' else
                            'notice leaves no booking window; no posted start meets notice and horizon')
                self.assertEqual(check(changed).note, expected)


if __name__ == '__main__':
    unittest.main()
