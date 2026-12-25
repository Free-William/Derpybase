"""Compiled and standalone programs follow the checked interpreter."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import compile as cp
import derpish as dl


def paths(steps):
    language = dl.Language()
    name, scope = "check eager", "tables"
    language.programs[name, scope] = dict(program=name, scope=scope, takes="x", gives="answer", about="test", says="test {1}", source="test")
    language.steps[name, scope] = [
        dict(program=name, scope=scope, step=str(i), name=key, word=word, args=args)
        for i, (key, word, args) in enumerate(steps, 1)]
    ns = {}
    exec(cp.to_python(language, name, scope), ns)
    return (lambda x: dl.run(language, name, scope, {"x": x}),
            cp.load_python(language, name, scope), ns["answer"])


class CompilerParity(unittest.TestCase):
    def test_always_evaluates_its_argument(self):
        # A valid kind produces a hold that always accepts. An invalid kind
        # must still raise, even when the compiler could discard the result.
        steps = [("value", "unsure as", 'x|"sensor"'), ("answer", "always", "value")]
        for run in paths(steps):
            with self.subTest(path=run):
                self.assertIs(run(next(iter(dl.unsure_kinds()))), True)
                with self.assertRaisesRegex(ValueError, "not a kind of unsure"):
                    run("unknown kind")

    def test_unsure_as_checks_the_kind(self):
        for run in paths([("answer", "unsure as", 'x|"sensor"')]):
            with self.subTest(path=run):
                for kind in dl.unsure_kinds():
                    value = run(kind)
                    self.assertEqual((value.kind, value.note), (kind, "sensor"))
                with self.assertRaisesRegex(ValueError, "not a kind of unsure"):
                    run("unknown kind")


if __name__ == "__main__":
    unittest.main()
