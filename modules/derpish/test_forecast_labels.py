"""Independent unit-by-unit replay for the proposed B35 sender and receiver."""
from itertools import product, combinations
import unittest

from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import derpish

sys.path.insert(0, str(Path(__file__).parent / "examples" / "forecast-labels"))
try:
    from forecast_labels import Forecast, rows
finally:
    sys.path.pop(0)


def move(caps, levels, day, first):
    water = list(levels)
    for _ in range(day[0]):
        for side in (first, 1-first):
            if water[side] < caps[side]:
                water[side] += 1
                break
    missed = 0
    for side, demand in enumerate(day[1:]):
        for _ in range(demand):
            if water[side]:
                water[side] -= 1
            else:
                missed += 1
    return tuple(water), missed


class ForecastTest(unittest.TestCase):
    def test_capacity_and_reply(self):
        f = Forecast('through4')
        args = ((1,1), (0,0), (1,0,0), ('through4','3'))
        self.assertEqual(f.receive((1,5), *args[1:]).note, 'labels not proven for capacity 5')
        self.assertEqual(f.receive(*args), ('B', True))
        self.assertEqual(f.receive(*args, f.reply((0,0,0))), ('AB', False))
        self.assertEqual(f.receive(*args, f.reply((0,0,1))), ('B', False))
        self.assertEqual(f.decide(*args, lambda: f.reply((0,0,0))), ('AB', False))
        self.assertEqual(f.decide(*args, lambda: None), ('B', True))
        self.assertEqual(f.decide(*args[:2], (0,0,0), args[3], self.fail), ('AB', False))
        for bad in [('small','3',0), ('through4','2',0), ('through4','3',True),
                    ('through4','3',15), ('through4','3',-1), (), '0']:
            self.assertIsInstance(f.receive(*args, bad), derpish.Held)

    def test_bounds(self):
        for scope, limit, high, bound in [('small', 3, 2, 4), ('through3', 3, 3, 5),
                                          ('through4', 4, 3, 7)]:
            f = Forecast(scope)
            days = list(product(range(high+1), repeat=3))
            labels = [f.send(day) for day in days]
            replies = [f.reply(day) for day in days]
            self.assertTrue(all(r[:2] == (scope, tag) and 0 <= r[2] < 16
                                for r, tag in zip(replies, labels)))
            self.assertEqual(len(set(labels)), bound)
            self.assertFalse(derpish.round_trip(f.lang, *f.key))
            for name, ok, why in derpish.check(f.lang):
                self.assertTrue(ok, (name, why))
            clique = list(map(int, f.context['clique'].split()))
            self.assertEqual(len(set(clique)), bound)
            pending = set(combinations(sorted(clique), 2))
            if limit == 4:
                alternative = rows('exact')
                self.assertEqual([r['safe'] for r in alternative], labels)
                self.assertEqual([int(r['id']) for r in alternative], list(range(64)))
                exact = [r['exact'] for r in alternative]
                self.assertEqual(len(set(exact)), 49)
            mixed = hidden = 0
            for caps in product(range(1, limit+1), repeat=2):
                levels = list(product(*(range(n+1) for n in caps)))
                future = {start: [min(move(caps, start, day, i)[1] for i in (0, 1))
                                  for day in days] for start in levels}
                for start, today in product(levels, days):
                    costs = []
                    for side in (0, 1):
                        end, loss = move(caps, start, today, side)
                        costs.append([loss+x for x in future[end]])
                    diff = [a-b for a, b in zip(*costs)]
                    if limit == 4:
                        choices = {}
                        for tag, delta in zip(exact, diff):
                            sign = (delta > 0) - (delta < 0)
                            self.assertEqual(choices.setdefault(tag, sign), sign)
                    pending = {(i,j) for i,j in pending if diff[i]*diff[j] >= 0}
                    for label in set(labels):
                        group = [d for d, tag in zip(diff, labels) if tag == label]
                        common = ('A' if max(group) <= 0 else '') + ('B' if min(group) >= 0 else '')
                        self.assertTrue(common, (scope, caps, start, today, label))
                        uncertain = 0 in group and common != 'AB'
                        self.assertEqual(f.receive(caps, start, today, (scope, label)),
                                         (common, uncertain))
                        if uncertain:
                            answers = {}
                            for delta, reply in zip(diff, replies):
                                if reply[1] != label:
                                    continue
                                if reply not in answers:
                                    answers[reply] = f.receive(caps, start, today, (scope, label), reply)
                                self.assertEqual(answers[reply], (common if delta else 'AB', False))
                            mixed += len(group)
                            hidden += group.count(0)
            self.assertFalse(pending, (scope, pending))
            if limit == 4:
                self.assertEqual((mixed, hidden), (143484, 73604))

    def test_holds(self):
        f = Forecast('small')
        day = (0, 0, 0)
        msg = ('small', f.send(day))
        for change in [dict(spill='discard'), dict(drawB=3), dict(drawA=-1)]:
            thing = dict(rain=0, drawA=0, drawB=0, size=3, spill=f.context['spill'])
            thing.update(change)
            self.assertIsInstance(derpish.run(f.lang, *f.key, {'thing': thing, 'list': f.labels},
                                              data='sandbox'), derpish.Held)
        for bad in [(3,0,0), (0,-1,0), (True,0,0), (1.5,0,0), ()]:
            self.assertIsInstance(f.send(bad), derpish.Held)
        for caps, start, today, packet in [
                ((4,1),(0,0),day,msg), ((1,1),(2,0),day,msg),
                ((1,1),(0,0),(3,0,0),msg), ((1,1),(0,0),day,('through4','0')),
                ((1,1),(0,0),day,('small','unknown'))]:
            self.assertIsInstance(f.receive(caps, start, today, packet), derpish.Held)
        self.assertIsInstance(Forecast('unknown').send(day), derpish.Held)
        f.groups['broken'] = [(0, 1, 0), (0, 0, 1)]
        conflict = f.receive((1, 1), (0, 0), (1, 0, 0), ('small', 'broken'))
        self.assertIsInstance(conflict, derpish.Held)
        for text in ['(0, 1, 0)', '(0, 0, 1)']:
            self.assertIn(text, conflict.note)
        for spill in ['', 'discard', None]:
            context = dict(f.context, spill=spill)
            if spill is None:
                del context['spill']
            bad = Forecast('small', context)
            self.assertIsInstance(bad.send(day), derpish.Held)
            self.assertIsInstance(bad.receive((1,1),(0,0),day,msg), derpish.Held)


if __name__ == '__main__':
    unittest.main()
