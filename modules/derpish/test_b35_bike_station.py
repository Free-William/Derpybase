"""B35 v2. Compare each station with every possible within-interval order."""
import sqlite3
import sys
from pathlib import Path
import unittest
from functools import cache
from itertools import product

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compile as compiler
import derpish as d


@cache
def orders(r, h):
    return [p for p in product('RH', repeat=r+h) if p.count('R') == r]


def ride(capacity, bikes, path):
    refused = missed = 0
    for interval in path:
        for event in interval:
            if event == 'R':
                if bikes == capacity:
                    refused += 1
                else:
                    bikes += 1
            elif bikes:
                bikes -= 1
            else:
                missed += 1
    return refused, missed, bikes


class Station(unittest.TestCase):
    def test_paths(self):
        lang = d.Language(packs=['bike-station'])
        for label, ok, detail in d.check(lang):
            self.assertTrue(ok, (label, detail))
        fields = 'capacity opening rain1 demand1 rain2 demand2 rain3 demand3'.split()
        db = sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        db.execute('pragma reverse_unordered_selects=on')
        db.execute('create table bikes(seq integer primary key,' + ','.join(fields) + ')')
        cases = []
        count = 0
        for cap in range(1, 4):
            for start in range(cap+1):
                for moves in product(range(3), repeat=6):
                    intervals = list(zip(moves[::2], moves[1::2]))
                    paths = product(*(orders(r, h) for r, h in intervals))
                    results = [ride(cap, start, path) for path in paths]
                    count += len(results)
                    bikes = start
                    witness = []
                    for r, h in intervals:
                        pair = 'HR' if bikes == cap else 'RH'
                        witness.append(pair * min(r, h) + 'R' * (r-h) + 'H' * (h-r))
                        bikes = ride(cap, bikes, witness[-1:])[2]
                    best = ride(cap, start, witness)
                    self.assertEqual(best[:2], tuple(map(min, list(zip(*results))[:2])))
                    cases.append(((cap, start, *moves), best))
        self.assertEqual((len(cases), count), (6561, 61731))
        for change in [dict(capacity=0), dict(opening=2), dict(rain1=-1),
                       dict(demand3=-1), dict(rain2=1.5)]:
            line = dict.fromkeys(fields, 1)
            line.update(opening=0)
            line.update(change)
            cases.append((tuple(line.values()), None))
        db.executemany('insert into bikes values(null,?,?,?,?,?,?,?,?)', (x for x, _ in cases))
        for i, name in enumerate(['fewest refused returns', 'fewest missed hires', 'bikes left after pairing']):
            key = name, 'business/bike station'
            row = lang.programs[key]
            self.assertEqual((row['approval'], row['origin'], row['approved_by']), ('proposed', 'inferred', ''))
            fn = compiler.load_python(lang, *key, data="sandbox")
            sql = compiler.checked_sql(db, 'bikes', lang, *key, data='sandbox', order_col='seq')
            for (values, best), (answer, *holds) in zip(cases, db.execute(sql), strict=True):
                line = dict(zip(fields, values))
                results = fn(line), d.run(lang, *key, {'line': line}, data='sandbox')
                if best is None:
                    self.assertTrue(all(isinstance(v, d.Held) for v in results))
                    self.assertTrue(answer is None and any(holds))
                else:
                    self.assertFalse(any(holds))
                    self.assertEqual((*results, answer), (best[i],)*3, line)


if __name__ == '__main__':
    unittest.main()
