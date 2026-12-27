"""Independent unit-event replay for the two worked rain-tank reports."""
from itertools import combinations, product
from pathlib import Path
import runpy
import unittest

import compile as compiler
import derpish as d

example = runpy.run_path(str(Path(__file__).parent / "examples/rain-tank/reports.py"))
ranges, openings = example["ranges"], example["openings"]
scope = example["SCOPE"]


def orders(rain, demand):
    for positions in combinations(range(rain + demand), rain):
        yield tuple(1 if i in positions else -1 for i in range(rain + demand))


def replay(capacity, stock, events):
    spill = miss = 0
    for delta in events:
        if stock + delta > capacity:
            spill += 1
        elif stock + delta < 0:
            miss += 1
        else:
            stock += delta
    return spill, miss, stock


class Reports(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lang = d.Language(packs=["rain-tank"])
        cls.loaded = {}

    def call(self, name, line):
        if name not in self.loaded:
            self.loaded[name] = compiler.load_python(self.lang, name, scope)
        return self.loaded[name](line)

    def test_rows(self):
        standalone = {}

        def compiled(name, line):
            if name not in standalone:
                ns = {}
                exec(compiler.to_python(self.lang, name, scope), ns)
                standalone[name] = ns["answer"]
            return standalone[name](line)

        def sql(name, line):
            [(value, note)] = compiler.run_sql_rows(self.lang, name, scope, [line])
            self.assertIsNone(note)
            return value

        for call in (self.call, compiled, sql,
                     lambda n, x: d.run(self.lang, n, scope, {"line": x})):
            self.assertEqual(len(list(example["replay"](call))), 9)

    def test_ranges(self):
        for c in range(1, 6):
            for o, r, t in product(range(c+1), range(6), range(6)):
                a = ranges(self.call, c, o, r, t)
                outcomes = [replay(c, o, h) for h in orders(r, t)]
                for key, col in zip(("spill", "miss", "left"), zip(*outcomes)):
                    self.assertEqual((a[key+"_min"], a[key+"_max"]), (min(col), max(col)))
                witness = ((-1,)*a["initial_draws"] + (1, -1)*a["pairs"]
                           + (1,)*a["final_rain"] + (-1,)*a["final_draws"])
                self.assertEqual((witness.count(1), witness.count(-1)), (r, t))
                self.assertEqual(replay(c, o, witness)[:2], (a["spill_min"], a["miss_min"]))

    def test_openings(self):
        for seq in product(range(3), repeat=6):
            forecast = dict(zip(example["DAY_FIELDS"], seq))
            days = [orders(r, t) for r, t in zip(seq[::2], seq[1::2])]
            histories = [sum(parts, ()) for parts in product(*days)]
            minimum = None
            for c in range(7):
                a = openings(self.call, c, **forecast)
                first, every = [], []
                for o in range(c+1):
                    safe = [replay(c, o, h)[:2] == (0, 0) for h in histories]
                    if safe[0]:
                        first.append(o)
                    if all(safe):
                        every.append(o)
                if every and minimum is None:
                    minimum = c
                for k, valid in (("rain_first", first), ("any_order", every)):
                    self.assertEqual(list(range(a[k+"_min"], a[k+"_max"]+1)), valid)
                self.assertEqual(a["extra_capacity"], max(0, a["capacity_needed"]-c))
            self.assertEqual(a["capacity_needed"], minimum)

    def test_limits(self):
        m = example["LIMIT"]
        for bad in (None, False, -1, 1.5, m+1):
            self.assertIsInstance(ranges(self.call, 1, 0, bad, 0), d.Held)
        self.assertIsInstance(ranges(self.call, 0, 0, 1, 1), d.Held)
        self.assertIsInstance(ranges(self.call, 1, 2, 0, 0), d.Held)
        forecast = dict.fromkeys(example["DAY_FIELDS"], 0)
        forecast.update(rain1=m, rain2=1)
        self.assertIsInstance(openings(self.call, m, **forecast), d.Held)
        forecast.update(rain2=0, demand1=m)
        self.assertEqual(openings(self.call, m, **forecast)["capacity_needed"], 2*m)
        self.assertIsInstance(openings(lambda *_: None, m, **forecast), d.Held)
        held = d.Held("unavailable")
        self.assertIs(ranges(lambda *_: held, 1, 0, 0, 0), held)


if __name__ == "__main__":
    unittest.main()
