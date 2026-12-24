"""B35 whole-number readings. Keep even the sites with no observations."""
import itertools
import unittest
import warnings
from fractions import Fraction
from statistics import median

import compile as compiler
import derpish


class SiteMedians(unittest.TestCase):
    def test_ordered_samples(self):
        lang = derpish.Language(packs=["bi"])
        key = "site medians", "business/reporting"
        standalone = {}
        with warnings.catch_warnings():
            warnings.simplefilter("error", SyntaxWarning)
            exec(compiler.to_python(lang, *key), standalone)
        engines = {
            "interpreter": lambda rows: derpish.run(lang, *key, {"rows": rows}),
            "loaded": compiler.load_python(lang, *key),
            "standalone": standalone["answer"],
        }
        for run in engines.values():
            self.assertEqual(run([]), {})

        domain = (None, -3, 0, 4, 2**53, 2**53 + 1)
        for size in range(1, 5):
            for sample in itertools.product(domain, repeat=size):
                observed = [Fraction(x) for x in sample if x is not None]
                expected = median(observed) if observed else None
                rows = [{"site": "A", "value": x} for x in sample]
                rows.insert(1, {"site": "B", "value": 7})
                for name, run in engines.items():
                    with self.subTest(engine=name, sample=sample):
                        result = run(rows)
                        self.assertEqual(set(result), {"A", "B"})
                        self.assertEqual(result["B"], 7)
                        if observed:
                            self.assertEqual(result["A"], expected)
                        else:
                            hold = result["A"]
                            self.assertEqual((hold.kind, hold.note), ("missing", "no middle of nothing"))


if __name__ == "__main__":
    unittest.main()
