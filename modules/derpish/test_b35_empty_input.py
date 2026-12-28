"""Whole collections travel differently from individual held elements."""
import csv
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compile as compiler
import derpish as d
from testkit import norm_held

ROOT = Path(__file__).parent


class EmptyInput(unittest.TestCase):
    def test_collection_slots(self):
        lang = d.Language()
        runner = d.Run(lang, "")
        hold = d.Held("upstream", "cannot judge")
        for word, row in lang.words.items():
            slots = row["takes"].split("|")
            for i, slot in enumerate(slots):
                if slot not in ("list", "groups"):
                    continue
                with self.subTest(word=word, slot=i):
                    args = [[] for _ in slots]
                    args[i] = hold
                    self.assertIs(runner.op(row["op"], args, slots), hold)
                    args[i] = d.Held(None, "missing")
                    result = runner.op(row["op"], args, slots)
                    self.assertEqual((result.note, result.kind), ("held, no reason given", "missing"))
                    args[i] = None
                    self.assertEqual(runner.op(row["op"], args, slots).kind, "missing")
        self.assertEqual(norm_held(runner.op("count", [[hold]], ["list"])), norm_held(hold))

    def test_replay(self):
        with (ROOT / "rows/empty-input.csv").open() as f:
            cases = list(csv.DictReader(f))
        self.assertEqual(len(cases), 18)
        for case in cases:
            folder = ROOT / "packs" / case["pack"]
            task = case["task"]
            with (folder / "programs.csv").open() as f:
                row = next(r for r in csv.DictReader(f) if r["program"] == task)
            scope = row["scope"]
            lang = d.Language(packs=[str(folder)])
            ns = {}
            exec(compiler.to_python(lang, task, scope), ns)
            loaded = compiler.load_python(lang, task, scope)
            hold = d.Held("source unavailable", "missing")
            for value in ({"list": [], "record": {}, "text": ""}[case["shape"]], None, hold):
                with self.subTest(task=task, value=value):
                    if row.get("approval") == "proposed":
                        self.assertIsInstance(d.run(lang, task, scope, {row["takes"]: value}), d.Waits)
                    result = d.run(lang, task, scope, {row["takes"]: value}, data="sandbox")
                    for actual in (result, loaded(value), ns["answer"](value)):
                        self.assertEqual(norm_held(actual), norm_held(result))
                        # Multi-output programs retain their declared record shape.
                        outputs = actual.values() if "|" in row["gives"] else [actual]
                        for output in outputs:
                            if value is hold:
                                self.assertEqual(norm_held(output), norm_held(hold))
                            if value is None and case["shape"] == "list":
                                self.assertEqual(output.kind, "missing")


if __name__ == "__main__":
    unittest.main()
