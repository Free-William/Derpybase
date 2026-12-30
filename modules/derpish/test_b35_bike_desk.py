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
        cls.lang = d.Language(packs=["bike-desk"])
        cls.paths = {}

    def expect(self, name, want, *args):
        key = name, "business/thing time"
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
            if key[1] == "business/thing time":
                self.assertEqual((row["approval"], row["origin"], row["approved_by"]),
                                 ("proposed", "inferred", ""))
                self.assertFalse(d.round_trip(self.lang, *key))
                self.assertIsInstance(self.lang.gate(row, "approved"), d.Held)

    def test_bad_dates_cannot_disappear(self):
        request = dict(bike=1, start=2, end=5)
        for bad in (None, False, "3", 3.5):
            self.expect("free time", None, dict(request, start=bad), [])
            self.expect("free time", None, request, [dict(request, end=bad)])
        invalid = dict(request, end=2)
        for repairs in ([invalid, request], [request, invalid]):
            line = repairs.index(invalid) + 1
            self.expect("free time", f"line {line}: start must be before end", request, repairs)

    def test_missing_ids_cannot_clear_a_booking(self):
        request = dict(bike=1, start=2, end=5)
        for bad in (dict(start=2, end=5), dict(request, bike=None), dict(request, bike="")):
            self.expect("free time", "bike ID is missing", bad, [])
            self.expect("free time", "bike ID is missing", bad, [request])
            for repairs in ([bad], [request, bad], [bad, request], [dict(bad, start=6, end=7)]):
                line = 2 if repairs[0] == request else 1
                self.expect("free time", f"line {line}: bike ID is missing", request, repairs)
        for key in (0, "B-1"):
            row = dict(request, bike=key)
            self.expect("free time", True, row, [request])
            self.expect("free time", "bike under repair", row, [row])

    def test_intervals(self):
        for start in range(5):
            for end in range(5):
                for first in range(5):
                    for last in range(5):
                        for bike in (1, 2):
                            repair = dict(bike=bike, start=first, end=last)
                            request = dict(bike=1, start=start, end=end)
                            if start >= end:
                                want = "start must be before end"
                            elif first >= last:
                                want = "line 1: start must be before end"
                            elif bike == 1 and set(range(start, end)) & set(range(first, last)):
                                want = "bike under repair"
                            else:
                                want = True
                            self.expect("free time", want, request, [repair])

    def test_empty_and_multiple(self):
        request = dict(bike=1, start=2, end=5)
        self.expect("free time", True, request, [])
        self.expect("free time", "start must be before end", dict(request, end=2), [])
        self.expect("free time", "bike under repair", request,
                    [dict(request, bike=2), dict(request, start=4, end=7)])


if __name__ == "__main__":
    unittest.main()
