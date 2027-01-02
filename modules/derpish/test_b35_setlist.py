"""Synthetic live sets. Check both time and order before booking."""
from itertools import permutations
import unittest
import sqlite3

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import compile as compiler
import derpish as d


class Setlist(unittest.TestCase):
    def test_sets(self):
        lang = d.Language(packs=['setlist'])
        scope = 'music/groovy'
        names = ['set time', 'past curfew', 'checked order']
        for name in names:
            self.assertEqual(lang.programs[name, scope]['approval'], 'proposed')
            self.assertFalse(d.round_trip(lang, name, scope))
        for label, ok, why in d.check(lang):
            self.assertTrue(ok, (label, why))
        compiled = [compiler.load_python(lang, name, scope, data='sandbox') for name in names]
        db = sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        db.execute('create table tunes(seq integer primary key, slot, seconds, reset)')
        queries = [compiler.checked_sql(db, 'tunes', lang, name, scope,
                                        order_col='seq', data='sandbox') for name in names[:2]]

        def check(songs, total, order):
            db.execute('delete from tunes')
            db.executemany('insert into tunes values(?,?,?,?)',
                           [(i, row['slot'], row['seconds'], row['reset']) for i, row in enumerate(songs)])
            expected = (total, None if total is None else total > 900, order)
            for i, (name, want) in enumerate(zip(names, expected)):
                got = d.run(lang, name, scope, {'songs': songs}, data='sandbox')
                other = compiled[i](songs)
                if want is None:
                    self.assertIsInstance(got, d.Held)
                    self.assertIsInstance(other, d.Held)
                    self.assertEqual(got.note, other.note)
                else:
                    self.assertEqual((got, other), (want, want))
                if i < 2:
                    (value, *holds), = db.execute(queries[i])
                    self.assertEqual(value, want)
                    self.assertEqual(any(holds), want is None)

        check([], 0, [])
        for change, total in [({},900), ({'seconds':299},899), ({'seconds':301},901),
                              ({'reset':10},910), ({'reset':-1},None), ({'seconds':''},None),
                              ({'slot':'02'},900), ({'slot':2},900), ({'slot':-1},900)]:
            rows = [dict(slot=k, seconds=300, reset=0) for k in (1,2,10)]
            rows[-1].update(change)
            for sequence in permutations(rows):
                check(list(sequence), total, None if 'slot' in change else rows)
        rows = [dict(slot=k, seconds=0, reset=0) for k in (0, 2**62, 2**63-1)]
        check(rows[::-1], 0, rows)


if __name__ == '__main__':
    unittest.main()
