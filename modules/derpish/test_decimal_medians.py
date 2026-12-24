"""B35. Check the complete ordered 7 + 49 + 343 + 2401 sample space."""
import itertools
import unittest
from decimal import Decimal
from fractions import Fraction
from statistics import median

import compile as compiler
import derpish


class DecimalMedians(unittest.TestCase):
    def test_ordered_samples(self):
        lang = derpish.Language(packs=["bi"])
        key = "site decimal medians", "business/reporting"
        standalone = {}
        exec(compiler.to_python(lang, *key), standalone)
        engines = (lambda rows: derpish.run(lang, *key, {"rows": rows}),
                   compiler.load_python(lang, *key), standalone["answer"])
        from measurements import measurement
        domain = (None, 0, 3, "1.0", "-0.25", "0.10", "9007199254740993.01")
        count = 0
        for length in range(1, 5):
            for sample in itertools.product(domain, repeat=length):
                rows = [measurement("A", x) for x in sample]
                rows.extend([measurement("B", 7), measurement("C", None)])
                values = [Fraction(x) for x in sample if x is not None]
                for run in engines:
                    result = run(rows)
                    self.assertEqual(set(result), set("ABC"))
                    self.assertEqual(result["B"], 7)
                    self.assertEqual(result["C"].note, "no middle of nothing")
                    if values:
                        self.assertEqual(result["A"], median(values), sample)
                    else:
                        self.assertEqual(result["A"].note, "no middle of nothing")
                count += 1
        self.assertEqual(count, 2800)

    def test_validation(self):
        from measurements import measurement
        for bad in ("", "bad", "NaN", Decimal("Infinity"), True, 0.1):
            with self.assertRaisesRegex(ValueError, "reading"):
                measurement("A", bad)
        self.assertEqual(measurement("A", "0.10")["value"].as_tuple(), Decimal("0.10").as_tuple())
        self.assertTrue(measurement("A", 0)["present"])
        self.assertFalse(measurement("A", None)["present"])
