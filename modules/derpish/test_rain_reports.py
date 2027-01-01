"""Independent unit-event replay for the two worked rain-tank reports."""
from itertools import combinations, product
from pathlib import Path
import runpy
import csv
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
            self.loaded[name] = compiler.load_python(self.lang, name, scope, data="sandbox")
        return self.loaded[name](line)

    def test_corrections(self):
        def sql(name, line):
            [(value, note)] = compiler.run_sql_rows(self.lang, name, scope, [line], data="sandbox")
            return d.Held(note) if note else value == 1

        ns = {}
        exec(compiler.to_python(self.lang, "check tank report", scope, data="sandbox"), ns)
        with (example["HERE"] / "corrections.csv").open(newline="") as f:
            for row in csv.DictReader(f):
                case, expected = row.pop("case"), row.pop("expected")
                inputs = {k: int(v) if v else None for k, v in row.items()}
                for call in (self.call, sql, lambda n, x: ns["answer"](x),
                             lambda n, x: d.run(self.lang, n, scope, {"line": x}, data="sandbox")):
                    result = example["corrections"](call, **inputs)
                    if expected == "ok":
                        self.assertIs(result, True)
                    else:
                        self.assertIsInstance(result, d.Held)
                        self.assertEqual(result.note, expected, case)

    def test_correction_limits(self):
        limit = example["LIMIT"]
        check = example["corrections"]
        for i in range(7):
            for bad in (True, "1", 1.5, -1, limit + 1):
                args = [1, 0, 2, 1, 1, 0, 0]
                args[i] = bad
                result = check(self.call, *args)
                self.assertIsInstance(result, d.Held)
                self.assertNotIn("suggest", result.note)
        for i in range(3):
            meters = [1, 0, 0]
            meters[i] = None
            got = check(self.call, 1, 0, 2, 1, *meters)
            self.assertEqual(got.note, ("suggest spill=1", "suggest miss=0", "suggest closing=0")[i])
        self.assertIs(check(self.call, limit, limit, limit, limit, 0, 0, limit), True)

    def test_correction_grid(self):
        for c in range(1, 4):
            for o, r, t in product(range(c+1), range(4), range(4)):
                valid = {replay(c, o, events) for events in orders(r, t)}
                for readings in product(range(r+2), range(t+2), range(c+2)):
                    got = example["corrections"](self.call, c, o, r, t, *readings)
                    if readings in valid:
                        self.assertIs(got, True)
                        continue
                    changes = []
                    for i, name in enumerate(("spill", "miss", "closing")):
                        for other in valid:
                            if sum(a != b for a, b in zip(other, readings)) == 1 and other[i] != readings[i]:
                                changes.append(f"{name}={other[i]}")
                    expected = ("no consistent fix" if not changes else
                                "suggest " + changes[0] if len(changes) == 1 else
                                "possible fixes: " + ", ".join(changes))
                    self.assertEqual(got.note, expected, (c, o, r, t, readings))

    def test_rows(self):
        standalone = {}

        def compiled(name, line):
            if name not in standalone:
                ns = {}
                exec(compiler.to_python(self.lang, name, scope, data="sandbox"), ns)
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
