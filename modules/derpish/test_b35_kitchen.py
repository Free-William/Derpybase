"""Synthetic B35 examples across the interpreter and both Python entry points."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compile as compiler
import derpish as d


class Examples(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lang = d.Language(packs=["kitchen"])
        cls.paths = {}

    def expect(self, name, want, *args):
        key = name, "business/whole amount"
        if name not in self.paths:
            env = {}
            exec(compiler.to_python(self.lang, *key, data="sandbox"), env)
            self.paths[name] = compiler.load_python(self.lang, *key, data="sandbox"), env["answer"]
        inputs = dict(zip(self.lang.programs[key]["takes"].split("|"), args))
        results = [d.run(self.lang, *key, inputs, data="sandbox")]
        results.extend(fn(*args) for fn in self.paths[name])
        for result in results:
            if want is None or isinstance(want, str):
                self.assertIsInstance(result, d.Held, args)
                if want:
                    self.assertEqual(result.note, want, args)
            else:
                self.assertIs(type(result), type(want), args)
                self.assertEqual(result, want, args)

    def test_rows(self):
        for label, ok, detail in d.check(self.lang):
            self.assertTrue(ok, (label, detail))
        for key, row in self.lang.programs.items():
            if key[1] == "business/whole amount":
                self.assertEqual((row["approval"], row["origin"], row["approved_by"]),
                                 ("proposed", "inferred", ""))
                self.assertFalse(d.round_trip(self.lang, *key))
                self.assertIsInstance(self.lang.gate(row, "approved"), d.Held)

    def test_unknown_before_shortage(self):
        for stock in ({}, {"salt": None}, {"salt": ""}, {"salt": "  "}):
            for needs in (dict(flour=100, salt=1), dict(salt=1, flour=100)):
                given = dict(stock, flour=0)
                self.expect("count all", "stock unknown", needs, given)
                self.expect("enough left", "stock unknown", needs, given, 1)

    def test_whole_grams(self):
        for bad in (1.5, True, "2", 2.0):
            for need, have in ((bad, 10), (1, bad)):
                self.expect("count all", None, {"a": need}, {"a": have})
                self.expect("enough left", None, {"a": need}, {"a": have}, 1)

    def test_counts(self):
        for unit in range(10, 501, 10):
            for size in range(1, 21):
                for offset in (-1, 0, 1):
                    stock = size * unit + offset
                    needs = dict(flour=unit, salt=1)
                    given = dict(flour=stock, salt=50)
                    self.expect("count all", stock // unit, needs, given)
                    self.expect("enough left", stock >= size * unit, needs, given, size)

    def test_conversion(self):
        for mg, want in ((300000, 300), (500, 1), (-500, -1), (499, 0),
                         (-499, 0), (1234500, 1235), (-1234500, -1235)):
            self.expect("whole amount", want, mg)
        self.expect("whole amount", "whole milligrams required", 1.5)
        self.expect("whole amount", "milligrams outside exact range", 2**53)

    def test_limits(self):
        self.expect("count all", "stock outside exact range", {"a": 1}, {"a": 2**53 + 1})
        self.expect("count all", "negative stock", {"a": 1}, {"a": -1})
        self.expect("count all", "grams per batch must be positive", {"a": 0}, {"a": 2})
        self.expect("enough left", "whole batch count required", {"a": 1}, {"a": 2}, 1.5)
        self.expect("enough left", "negative batch count", {"a": 1}, {"a": 2}, -1)
        self.expect("enough left", False, {"a": 1}, {"a": 0}, 1)


if __name__ == "__main__":
    unittest.main()
