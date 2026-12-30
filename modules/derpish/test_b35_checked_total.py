"""A bad line must survive a later correction and agree in every engine."""
import csv
from pathlib import Path
import sqlite3
import unittest

import compile as cp
import derpish as dl
from test_counted_totals import paths
from test_c55_sqlite_s2 import _add_prog


class CheckedTotal(unittest.TestCase):
    def test_lines(self):
        lang = dl.Language()
        _add_prog(lang, 'line value', 'tables', 'row', 'x', [('x', 'field', 'row|"x"')])
        key = _add_prog(lang, 'line total', 'tables', 'rows', 'answer', [
            ('values', 'each', 'rows|line value'), ('answer', 'add up', 'values')])
        engines = list(paths(lang, key))
        sql = cp.to_sql(lang, *key, 'sales', order_col='seq')
        db = sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        db.execute('CREATE TABLE sales(seq, x)')
        hi = 2**63 - 1
        for xs, expected in [
            ([], 0), ([1, 2], 3), ([-4, 5.5], 1.5), ([hi, -hi], 0),
            ([2, None], 'line 2: a missing value in add up'),
            ([1, '2'], 'line 2: not a number'),
            ([b'1'], 'line 1: not a number'),
            ([1, float('inf')], 'line 2: not a finite number'),
            ([hi, 1, -1], hi), ([hi, 1, 2], 'line 2: add up outside 64-bit integer range'),
            ([-2**63, -1], 'line 2: add up outside 64-bit integer range'),
            ([1e308, 1e308], 'line 2: add up outside finite range'),
            ([hi, 145224706, -9.223372037e18], 2048.0),
            ([-hi, -145224706, 9.223372037e18], -2048.0),
            ([hi, 1025, 0.0], float(2**63)),
            ([hi, 1026, 0.0], float(2**63 + 2048)),
            ([hi, hi, -hi], hi),
            ([2**60+1, -2**60, -0.5], 0.5),
        ]:
            with self.subTest(xs=xs):
                db.execute('DELETE FROM sales')
                db.executemany('INSERT INTO sales VALUES (?, ?)', reversed(list(enumerate(xs))))
                want = (None, expected) if isinstance(expected, str) else (expected, None)
                self.assertEqual(db.execute(sql).fetchone(), want)
                for mode, run, held in engines:
                    got = run(rows=[dict(x=x) for x in xs])
                    self.assertEqual((None, got.note) if isinstance(got, held) else (got, None), want, mode)

    def test_ticket_sales(self):
        lang = dl.Language(packs=['ticketing'])
        fixture = Path(__file__).parent / 'examples/checked-sales/steps.csv'
        with fixture.open() as stream:
            steps = list(csv.DictReader(stream))
        with fixture.with_name('programs.csv').open() as stream:
            programs = list(csv.DictReader(stream))
        for program in programs:
            key = program['program'], program['scope']
            self.assertNotIn(key, lang.programs)
            lang.programs[key] = program
            lang.steps[key] = [r for r in steps if (r['program'], r['scope']) == key]
        for label, ok, detail in dl.check(lang):
            self.assertTrue(ok, (label, detail))
        key = 'sales total', 'business/ticketing'
        ns = {}
        exec(cp.to_python(lang, *key, data="sandbox"), ns)
        engines = [('run', lambda **kw: dl.run(lang, *key, kw, data='sandbox'), dl.Held),
                   ('loaded', cp.load_python(lang, *key, data="sandbox"), dl.Held),
                   ('standalone', ns['answer'], ns['Held'])]
        for xs, expected in [([2, 1], 3), ([2, -1], 'line 2: negative sale'),
                             ([0, None], 'line 2: sold is blank'),
                             ([1, b'2'], "line 2: sold X'32' is not a whole number"),
                             ([b'\xff\0'], "line 1: sold X'FF00' is not a whole number"),
                             ([2**63 - 1, 1], 'line 2: add up outside 64-bit integer range')]:
            rows = [dict(sold=x) for x in xs]
            want = (None, expected) if isinstance(expected, str) else (expected, None)
            self.assertEqual(cp.run_sql_rows(lang, *key, rows, data='sandbox'), [want])
            for mode, run, held in engines:
                got = run(rows=rows)
                self.assertEqual((None, got.note) if isinstance(got, held) else (got, None), want, mode)

    def test_sql_computed_flags(self):
        lang = dl.Language()
        _add_prog(lang, 'sale flag', 'tables', 'row', 'flag',
                  [('x', 'field', 'row|"x"'), ('flag', 'at least', 'x|1')])
        key = _add_prog(lang, 'flag total', 'tables', 'rows', 'answer', [
            ('flags', 'each', 'rows|sale flag'), ('answer', 'add up', 'flags')])
        self.assertEqual(cp.run_sql_rows(lang, *key, [dict(x=1), dict(x=0)]),
                         [(None, 'line 1: not a number; line 2: not a number')])

    def test_flags(self):
        self.assertEqual(dl.add_up([1, True]).note, 'line 2: not a number')


if __name__ == '__main__':
    unittest.main()
