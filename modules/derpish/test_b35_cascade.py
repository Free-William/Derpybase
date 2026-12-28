"""Compare each recorded inlet schedule with water moving one unit at a time."""
import csv
from functools import cache
from itertools import product
from pathlib import Path
import sqlite3
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compile as compiler
import derpish as d
from cascade import replay, language, ROUTE, TANK


def reference(cap, opening, days):
    level = list(opening)
    missed = [0, 0]
    waste = 0
    for inlet, rain, a, b in days:
        for _ in range(rain):
            for i in ([0, 1] if inlet == 'A' else [1, 0]):
                if level[i] < cap[i]:
                    level[i] += 1
                    break
            else:
                waste += 1
        for i, draw in enumerate((a, b)):
            for _ in range(draw):
                if level[i]:
                    level[i] -= 1
                else:
                    missed[i] += 1
    return waste, *missed, *level


class Cascade(unittest.TestCase):
    def test_examples(self):
        with Path(__file__).with_name('examples').joinpath('cascade/cases.csv').open() as f:
            for row in csv.reader(f):
                if row[0] == 'case':
                    continue
                _, route, *values = row
                a, b, x, y, *v = map(int, values)
                days = [(route[0], *v[:3]), (route[1], *v[3:6])]
                self.assertEqual(replay((a,b), (x,y), days), tuple(v[6:]), row)
        for day in [('?',1,0,0), ('A',0,-1,0), ('B',0,0,1.5)]:
            self.assertIsInstance(replay((1,1), (0,0), [day]), d.Held)

    def test_grid(self):
        lang = language()
        program = lang.programs[ROUTE]
        self.assertEqual(tuple(program[k] for k in ('approval','origin','approved_by')),
                         ('proposed','inferred',''))
        for label, ok, why in d.check(lang):
            self.assertTrue(ok, (label, why))
        db = sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        db.execute('create table t(capacity, opening, rain, demand)')
        engines = [(key, compiler.load_python(lang, *key), compiler.checked_sql(db, 't', lang, *key, data='sandbox'))
                   for key in TANK]

        @cache
        def step(capacity, opening, rain, demand):
            line = dict(capacity=capacity, opening=opening, rain=rain, demand=demand)
            db.execute('delete from t')
            db.execute('insert into t values(?,?,?,?)', tuple(line.values()))
            result = []
            for key, fn, sql in engines:
                [(answer, *holds)] = db.execute(sql)
                self.assertFalse(any(holds))
                self.assertEqual((fn(line), d.run(lang, *key, {'line':line}, data='sandbox')),
                                 (answer, answer))
                result.append(answer)
            return result

        count = hidden = improved = 0
        for a, b in product((1,2), repeat=2):
            for x, y in product(range(a+1), range(b+1)):
                for seq in product(range(3), repeat=6):
                    shortages = []
                    for first, second in product('AB', repeat=2):
                        days = [(first,*seq[:3]), (second,*seq[3:])]
                        result = replay((a,b), (x,y), days, lang=lang, step=step)
                        self.assertEqual(result, reference((a,b), (x,y), days), (a,b,x,y,days))
                        shortages.append(sum(result[1:3]))
                    level = x+y
                    pooled = 0
                    for _, rain, u, v in days:
                        _, short, level = step(a+b, level, rain, u+v)
                        pooled += short
                    hidden += shortages[0] > 0 == pooled
                    improved += min(shortages) < min(shortages[0], shortages[-1])
                    count += 1
        self.assertEqual((count, hidden, improved), (18225, 3070, 197))


if __name__ == '__main__':
    unittest.main()
