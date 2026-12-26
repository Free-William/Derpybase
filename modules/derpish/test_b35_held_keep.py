"""An upstream hold is distinct from an empty list or a malformed field."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import compile as cp
import derpish as dl


class HeldInputs(unittest.TestCase):
    def test_each_kind_survives_all_python_paths(self):
        language = dl.Language()
        scope = "tables"
        for word in ("whole number field", "first of", "last of", "every where", "share where"):
            name = "check " + word
            field = word == "whole number field"
            args = 'x|"amount"' if field else "x|always" if word.endswith("where") else "x"
            language.programs[name, scope] = dict(program=name, scope=scope, takes="x", gives="answer", about="test", says="test {1}", source="test")
            language.steps[name, scope] = [dict(program=name, scope=scope, step="1", name="answer",
                                                word=word, args=args)]
            ns = {}
            exec(cp.to_python(language, name, scope), ns)
            def interpret(x):
                return dl.run(language, name, scope, {"x": x})
            for run, held in ((interpret, dl.Held), (cp.load_python(language, name, scope), dl.Held),
                              (ns["answer"], ns["Held"])):
                for kind in [None, *dl.unsure_kinds()]:
                    with self.subTest(word=word, path=run, kind=kind):
                        original = held("sensor offline", kind)
                        self.assertIs(run({"amount": original} if field else original), original)
                if field:
                    self.assertEqual(run({"amount": 7}), 7)
                    self.assertEqual(run({"amount": "7"}).kind, "cannot judge")
                elif word == "every where":
                    self.assertIs(run([]), True)
                else:
                    self.assertIsInstance(run([]), held)


if __name__ == "__main__":
    unittest.main()
