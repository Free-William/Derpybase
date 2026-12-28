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
                for run in (lambda r: dl.run(lang, *key, {"rows": r}, data="sandbox"),
                            compiler.load_python(lang, *key), ns["answer"]):
                    if run is ns["answer"]:
                        batch = [dict(r, x=ns["Held"]("source")) if r["id"] == 3 else r for r in batch]
                    got = run(batch)
                    if isinstance(got, dict):
                        # Ordinary negative (missing field) stays in unresolved; held tests stay in holds with reasons.
                        self.assertEqual([r["id"] for r in got["unresolved"]], [6])
                        self.assertEqual([e["row"]["id"] for e in got["holds"]], [1, 3])
                        self.assertTrue(all(getattr(type(e["reason"]), "_derpish_held_v1", False) for e in got["holds"]))
                        got = got["kept"]
                    self.assertEqual([r["id"] for r in got], expected)
