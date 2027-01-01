"""Synthetic half-open windows. The oracle counts coverage one minute at a time."""
from itertools import product
import unittest
import decimal

import compile as c
import derpish as d

KEY = 'warm stretch', 'business/food pantry/food safety'


class Stretch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lang = d.Language(packs=['food-safety'])

    def test_decimal_readings(self):
        ns = {}
        exec(c.to_python(self.lang, *KEY, data='sandbox'), ns)
        for run in (lambda **kw: d.run(self.lang, *KEY, kw, data='sandbox'),
                    c.load_python(self.lang, *KEY, data='sandbox'), ns['answer']):
            for text, want in [('Infinity', None), ('-Infinity', None), ('sNaN', None),
                               ('NaN', None), ('5.00000', 0), ('5.00001', 3), ('4.99999', 0)]:
                with self.subTest(reading=text, engine=run), decimal.localcontext() as ctx:
                    ctx.prec, ctx.Emin, ctx.Emax = 3, -2, 2
                    ctx.traps[decimal.Clamped] = ctx.traps[decimal.InvalidOperation] = True
                    ctx.clear_flags()
                    got = run(samples=[dict(start=0, end=3, warmth=decimal.Decimal(text))], lo=0, hi=3)
                    if want is None:
                        self.assertIsInstance(got, d.Held)
                    else:
                        self.assertEqual(got, want)
                    self.assertFalse(any(ctx.flags.values()))

    def test_bounds(self):
        lang = self.lang
        self.assertEqual(lang.programs[KEY]['approval'], 'proposed')
        for label, ok, why in d.check(lang):
            self.assertTrue(ok, (label, why))
        ns = {}
        exec(c.to_python(lang, *KEY, data='sandbox'), ns)
        engines = [lambda **kw: d.run(lang, *KEY, kw, data='sandbox'),
                   c.load_python(lang, *KEY, data='sandbox'), ns['answer']]

        def check(rows, want, lo=17, hi=20):
            for run in engines:
                got = run(samples=rows, lo=lo, hi=hi)
                if want is None:
                    self.assertIsInstance(got, d.Held, rows)
                else:
                    self.assertEqual(got, want, rows)

        for run in engines:
            missing = run(samples=[], lo=17, hi=20)
            self.assertEqual(missing, d.Held('incomplete recording window', 'missing'))
            lost = d.Held('sensor offline', 'missing')
            self.assertEqual(run(samples=[dict(start=17, end=20, warmth=lost)], lo=17, hi=20), lost)
        self.assertIsInstance(d.run(lang, *KEY, dict(samples=[], lo=17, hi=20),
                                    data='approved'), d.Waits)
        parts = [dict(start=a, end=b, warmth=t) for a in range(17, 20)
                 for b in range(a+1, 21) for t in (5, 7)]
        for size in range(4):
            for rows in product(parts, repeat=size):
                minutes = [[r['warmth'] for r in rows if r['start'] <= m < r['end']]
                           for m in range(17, 20)]
                valid = all(len(v) == 1 for v in minutes)
                bits = ''.join('1' if v == [7] else '0' for v in minutes)
                check(list(rows), max(map(len, bits.split('0'))) if valid else None)
        for t, want in [(5, 31), (5.01, 63), (True, None), ('7', None),
                        (float('nan'), None), (float('inf'), None), (None, None),
                        (d.Held('sensor offline', 'missing'), None)]:
            rows = [dict(start=32, end=63, warmth=7), dict(start=0, end=31, warmth=7),
                    dict(start=31, end=32, warmth=t)]
            check(rows, want, 0, 63)
        for field in ('start', 'end', 'warmth'):
            row = dict(start=17, end=20, warmth=5)
            del row[field]
            check([row], None)
        for lo, hi in [(17.0, 20), (17, 20.0), (None, 20), (17, None)]:
            check([dict(start=17, end=20, warmth=5)], None, lo, hi)
        for a in range(17, 21):
            for b in range(17, a+1):
                check([dict(start=17, end=20, warmth=5), dict(start=a, end=b, warmth=7)], None)

    def test_compare_repeated_slots(self):
        # A repeated placeholder must still refer to the same argument.
        lang = self.lang
        line = '1. *pair* is *a* and *b* side by side, with the change from *a* to *b*.'
        parse = lambda text: d.parse_step(lang, None, KEY[1], text, {'a', 'b'})
        self.assertEqual(parse(line), [('pair', 'compare', 'a|b')])
        self.assertEqual(parse(line.replace('to *b*', 'to *a*')), [])

    def test_refusal(self):
        with self.assertRaisesRegex(c.NoSQL, 'independent window bounds.*lo.*hi'):
            c.to_sql(self.lang, *KEY, 'samples', data='sandbox')


if __name__ == '__main__':
    unittest.main()
