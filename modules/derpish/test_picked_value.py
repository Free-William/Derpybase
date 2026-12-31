"""Only definite matches are excluded. Checked actions separate undecidable marks."""
import unittest

import compile as compiler
import derpish as dl


class PickedValue(unittest.TestCase):
    def test_partition(self):
        for pick in (0, 1):
            lang = dl.Language(packs=["studio-suite"])
            lang.context["studio/suite", "picked field"]["value"] = "x"
            lang.context["studio/suite", "picked value"].update(kind="number", value=str(pick))
            self.assertEqual([errors for _, ok, errors in dl.check(lang) if not ok], [])
            rows = [dict(id=i, x=x) for i, x in enumerate(
                [pick, bool(pick), 1-pick, dl.Held("source"), float(pick), str(pick)])]
            for action in ("keep only", "leave out", "checked keep only", "checked leave out"):
                key = action, "studio/suite/answers"
                ns = {}
                exec(compiler.to_python(lang, *key), ns)
                batch = rows.copy()
                expected = [0, 4] if action.endswith("keep only") else [2, 5]
                if action.startswith("checked"):
                    batch.insert(2, {"id": 6})
                elif action == "leave out":
                    expected = [1, 2, 3, 5]
                for run in (lambda r: dl.run(lang, *key, {"rows": r}),
                            compiler.load_python(lang, *key), ns["answer"]):
                    if run is ns["answer"]:
                        batch = [dict(r, x=ns["Held"]("source")) if r["id"] == 3 else r for r in batch]
                    got = run(batch)
                    if action == "keep only":
                        # row 3's test is held, so plain keep only holds the whole answer (gap Q10, 12-31); the
                        # checked forms set that row aside first and still answer
                        self.assertIsInstance(got, (dl.Held, ns["Held"]))
                        continue
                    if isinstance(got, dict):
                        self.assertEqual([r["id"] for r in got["unresolved"]], [1, 6, 3])
                        got = got["kept"]
                    self.assertEqual([r["id"] for r in got], expected)
