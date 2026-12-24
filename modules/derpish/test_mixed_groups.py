"""Grouped reports keep numeric and text identifiers distinct in every Python path."""
import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compile as cp
import derpish as dl


class MixedGroups(unittest.TestCase):
    def test_reports(self):
        cases = [
            ("library-circulation", "circulation report", "business/library circulation", "loan",
             [dict(kind="out", day="2024-02-20", due="2024-02-27"),
              dict(kind="back", day="2024-02-21", due="")],
             ["late", "return without checkout"]),
            ("receipt-replay", "receipt report", "tables/replay", "id",
             [dict(rev=1, units=n) for n in (10, 20)], [10, 20]),
            ("bi", "site pooled means", "business/reporting", "site",
             [dict(mean=n, n=1) for n in (10, 20)], [10, 20]),
        ]
        for pack, program, scope, field, payload, expected in cases:
            language = dl.Language(packs=[pack])
            args = language, program, scope
            namespace = {}
            exec(cp.to_python(*args), namespace)
            engines = {"interpreter": lambda rows: dl.run(*args, {"rows": rows}),
                       "loaded": cp.load_python(*args), "standalone": namespace["answer"]}
            for keys in [(1, 2), ("01", "1"), (1, "1"), (0, "0"), (1.5, "1.5"), (10, "02")]:
                rows = [{field: k, **row} for k, row in zip(keys, payload)]
                for reverse in (False, True):
                    for engine, run in engines.items():
                        with self.subTest(pack=pack, keys=keys, reverse=reverse, engine=engine):
                            answer = run(rows[::-1] if reverse else rows)
                            self.assertEqual(list(answer), list(keys))
                            self.assertEqual(list(map(type, answer)), list(map(type, keys)))
                            values = list(answer.values())
                            if field == "loan":
                                values[1] = values[1].note
                            self.assertEqual(values, expected)

    def test_group_consumers(self):
        a, b = dl.Held("z"), dl.Held("a")
        keys = [a, "2", 10, b, "10", 2, 2]
        groups = dl._groups(keys, lambda k: k)
        order = [2, 10, "10", "2", a, b]
        self.assertEqual(list(groups), order)
        self.assertEqual(dl.OPS["keys_of"](None, groups), order)
        self.assertEqual(dl.OPS["values_of"](None, groups), [[2, 2]] + [[k] for k in order[1:]])
        self.assertEqual(dl.OPS["first_group"](None, groups, 7), {2: 7})
        self.assertEqual(dl.OPS["last_group"](None, groups, 7), {b: 7})
        self.assertEqual(dl.share_out(1, {"1": 1, 1: 1}), {1: 1, "1": 0})


if __name__ == "__main__":
    unittest.main()
