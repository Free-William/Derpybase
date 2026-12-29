"""Checks for the context-loader fork: the rows say what they claim, and each guard has a bad input it rejects."""
import csv
import hashlib
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import context as C  # noqa: E402
import clash  # noqa: E402


class Context(unittest.TestCase):
    def test_sealed_asks_unchanged(self):
        seal = open(os.path.join(HERE, "trials", "dialect", "seal.txt")).read().split()[0]
        got = hashlib.sha256(open(os.path.join(HERE, "trials", "dialect", "asks.csv"), "rb").read()).hexdigest()
        self.assertEqual(seal, got, "the Dialect asks were sealed before any run; an edit must show")

    def test_test_slice_is_newest_and_unseen(self):
        tr, va, te, allc = C.split()
        self.assertEqual(len(te), int(C.setting("test_cases")))
        self.assertLess(max(c["at"] for c in tr), min(c["at"] for c in te))
        assoc = C.read(os.path.join(HERE, "assoc.csv"))
        self.assertTrue(assoc, "model rows exist")

    def test_spine_never_guessed(self):
        shelf, w = C.load_model("repo")
        for s in ("root", ".github", "modules"):
            self.assertNotIn(s, shelf.names)

    def test_manifest_is_proposed_and_capped(self):
        shelf, w = C.load_model("repo")
        m = C.propose("Derpish compiler and the savant BI plugin bridge", shelf, w)
        self.assertLessEqual(len(m), int(C.setting("cap")))
        self.assertTrue(all(r["status"] == "proposed" and r["origin"] == "savant" for r in m))

    def test_installs_are_held(self):
        rows = C.load([{"item": "modules/bi-plugin", "why": "test"}])
        inst = [r for r in rows if r["action"] == "install"]
        self.assertTrue(inst and all(r["status"] in ("held", "present") for r in inst))
        self.assertFalse(any(r["status"] == "approved" for r in inst), "the loader never approves an install")

    def test_tokens_drop_noise(self):
        self.assertEqual(C.tokens("Fix the BI plugin (#123)"), ["bi", "plugin"])

    def test_revise_flags_premature(self):
        out, premature = C.revise({"a", "b"}, "c", {("c", "d"): 0.5, ("c", "a"): 0.3}, 0.4)
        self.assertEqual(out, {"a", "b", "c", "d"})
        self.assertEqual(premature, {"b"})

    def test_honest_revise_hands_nothing_over(self):
        picks = [{"item": "a", "confidence": "0.9"}, {"item": "b", "confidence": "0.8"}, {"item": "c", "confidence": "0.4"}]
        keep, dropped = C.check_and_revise(picks, {"b", "z"}, {("b", "d"): 0.5}, 0.4, 2)
        self.assertEqual(keep, {"b", "c", "d"})
        self.assertEqual(dropped, {"a"})
        self.assertNotIn("z", keep, "a needed pack Savant never picked is not handed over")

    def test_clash_check_tells_agreement_from_clash(self):
        defs = clash.definitions()
        shared = {k: v for k, v in defs.items() if len(v) > 1}
        kinds = {len(set(v.values())) > 1 for v in shared.values()}
        self.assertEqual(kinds, {True, False}, "both clashes and agreements exist, so the check is not a rubber stamp")


if __name__ == "__main__":
    unittest.main()
