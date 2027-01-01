"""Synthetic B35 solar checks. Reference uses external energy, without tick scaling."""
import sqlite3
import sys
from pathlib import Path
import unittest
from fractions import Fraction as F
from itertools import product

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compile as compiler
import derpish as d
from solar import replay, PROGRAMS


def reference(cap, state, events, efficiency=F(4, 5)):
    spill = unmet = 0
    for supply, load in events:
        accepted = min(supply, (cap-state)/efficiency)
        spill += supply-accepted
        state += accepted*efficiency
        served = min(load, state*efficiency)
        unmet += load-served
        state -= served/efficiency
    return spill, unmet, state


class Solar(unittest.TestCase):
    def test_events(self):
        lang = d.Language(packs=['solar'])
        for label, ok, detail in d.check(lang):
            self.assertTrue(ok, (label, detail))
        db = sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        db.execute('create table t(capacity,opening,generation,load)')
        programs = []
        for key in PROGRAMS:
            row = lang.programs[key]
            self.assertEqual((row['approval'], row['origin'], row['approved_by']), ('proposed', 'inferred', ''))
            programs.append((key, compiler.load_python(lang, *key, data="sandbox"), compiler.checked_sql(db, 't', lang, *key, data='sandbox')))

        for values in [(20, 0, 1, 1), (20, 21, 0, 0), (20, 0, -1, 0), (20, 0, 0, 0.5)]:
            line = dict(zip(('capacity', 'opening', 'generation', 'load'), values))
            db.execute('delete from t')
            db.execute('insert into t values(?,?,?,?)', values)
            for key, fn, sql in programs:
                [(v, *holds)] = db.execute(sql)
                self.assertTrue(v is None and any(holds))
                self.assertIsInstance(fn(line), d.Held)
                self.assertIsInstance(d.run(lang, *key, {'line': line}, data='sandbox'), d.Held)

        seen = {}

        def step(line):
            values = tuple(line[k] for k in ('capacity', 'opening', 'generation', 'load'))
            if values not in seen:
                db.execute('delete from t')
                db.execute('insert into t values(?,?,?,?)', values)
                out = []
                for key, fn, sql in programs:
                    [(v, *holds)] = db.execute(sql)
                    self.assertFalse(any(holds), (line, holds))
                    self.assertEqual((fn(line), d.run(lang, *key, {'line': line}, data='sandbox')), (v, v))
                    out.append(v)
                seen[values] = out
            return seen[values]

        pooled = lossless = cases = 0
        for cap in range(1, 4):
            for opening in range(cap+1):
                for seq in product(range(3), repeat=6):
                    days = list(zip(seq[::2], seq[1::2]))
                    events = list(zip(['generation', 'load']*3, seq))
                    expected = reference(cap, opening, days)
                    self.assertEqual(replay(cap, opening, events, 'Wh', step), expected, (cap, opening, seq))
                    together = [(sum(seq[::2]), sum(seq[1::2]))]
                    pooled += expected[1] > 0 == reference(cap, opening, together)[1]
                    lossless += expected[1] > 0 == reference(cap, opening, days, F(1))[1]
                    cases += 1
        self.assertEqual((cases, pooled, lossless), (6561, 132, 2032))
        events = [('generation', 1), ('load', 1)]
        self.assertEqual(replay(1, 0, events, 'kWh'), (0, F(9, 25), 0))
        self.assertEqual(replay(1, 0, events[::-1], 'Wh'), (0, 1, F(4, 5)))
        self.assertEqual(replay(1, 0, [('generation', '0.001')], 'kWh'), (0, 0, F(1, 1250)))
        for args in [(1, 2, [], 'Wh'), (1, 0, events, 'W'), (1, 0, [('load', -1)], 'Wh'),
                     (1, 0, [('other', 1)], 'Wh'), (1, 0, [('load', '0.1')], 'Wh')]:
            with self.assertRaises(ValueError):
                replay(*args)


if __name__ == '__main__':
    unittest.main()
