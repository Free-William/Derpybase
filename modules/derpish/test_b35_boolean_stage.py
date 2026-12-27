"""A Python flag cannot be recovered once SQLite has stored it as 0 or 1."""
import csv
import json
from pathlib import Path
import unittest

from test_c55_sqlite_s2 import _add_prog

import compile as cp
import derpish as dl


class BooleanStage(unittest.TestCase):
    def test_mixed_batch(self):
        lang = dl.Language(packs=['ticketing'])
        key = 'waiting rank', 'business/ticketing'
        rows = [dict(rank=x, spare=True) for x in (1, True, 0, False, 3)]
        got = cp.stage_sql_rows(lang, *key, iter(rows))
        self.assertEqual([got[i] for i in (0, 2, 4)], [(1,), (0,), (3,)])
        for i in (1, 3):
            self.assertIsInstance(got[i], dl.Held)
            self.assertIn("row %d field 'rank'" % (i + 1), got[i].note)
        with self.assertRaises(cp.SQLTableError):
            cp.run_sql_rows(lang, *key, rows)

    def test_seat_counts(self):
        lang = dl.Language(packs=['ticketing'])
        fields = ['size', 'booked', 'cancelled']
        key = _add_prog(lang, 'staged balance', 'business/ticketing', 'row', 'answer',
                        [(f, 'whole number field', 'row|"%s"' % f) for f in fields] +
                        [('answer', 'seats free', '|'.join(fields))])
        with Path(__file__).with_name('packs').joinpath('ticketing/boolean-stage.csv').open() as stream:
            cases = list(csv.DictReader(stream))
        answers = cp.stage_sql_rows(lang, *key, ({f: json.loads(c[f]) for f in fields} for c in cases))
        self.assertEqual(len(answers), len(cases))
        for n, (case, got) in enumerate(zip(cases, answers), 1):
            expected = case['expected']
            if expected.isdigit():
                self.assertEqual(got, (int(expected), None))
            else:
                self.assertIsInstance(got, dl.Held)
                for field in expected.split('|'):
                    self.assertIn("row %d field %r" % (n, field), got.note)

    def test_invalid_fields_on_and_after_boolean_rows(self):
        lang = dl.Language(packs=['ticketing'])
        key = _add_prog(lang, 'staged pair', 'business/ticketing', 'row', 'answer',
                        [('a', 'field', 'row|"a"'), ('b', 'field', 'row|"b"'),
                         ('answer', 'is', 'a|b')])
        good = dict(a=1, b=1)
        flag = dict(a=True, b=1)
        for bad in [{}, dict(b=float('nan')), dict(b=2**63),
                    dict(b=dl.Held('unknown', 'missing')), dict(b=[])]:
            for first in (True, 1):
                with self.subTest(bad=bad, first=first):
                    rows = [flag, good, flag, dict(bad, a=first)]
                    with self.assertRaisesRegex(cp.SQLTableError, "^row 4 field 'b' "):
                        cp.stage_sql_rows(lang, *key, iter(rows))

    def test_no_fields_leaves_stream_untouched(self):
        lang = dl.Language()
        key = _add_prog(lang, 'constant', 'tables', 'row', 'answer',
                        [('answer', 'is', '1|1')])
        rows = iter([{}])
        with self.assertRaisesRegex(cp.NoSQL, 'needs no source fields'):
            cp.stage_sql_rows(lang, *key, rows)
        self.assertEqual(next(rows), {})

    def test_never_split_a_list(self):
        with self.assertRaises(cp.NoSQL):
            cp.stage_sql_rows(dl.Language(packs=['ticketing']), 'waiting line',
                              'business/ticketing', [dict(rank=True)])


if __name__ == '__main__':
    unittest.main()
