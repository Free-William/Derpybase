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
        rows = C.load([{"item": "modules/savant", "why": "test"}])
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

    def test_every_context_package_has_its_parts(self):
        for name in os.listdir(C.CONTEXTS):
            for part in ("package.csv", "detect.csv", "samples.csv", "references.csv"):
                self.assertTrue(os.path.exists(os.path.join(C.CONTEXTS, name, part)), "%s lacks %s" % (name, part))
            info = C.package(name)
            if info.get("derpish"):
                self.assertTrue(os.path.isdir(os.path.join(C.PACKS, info["derpish"])), "%s binds a missing pack" % name)
            if info.get("variant_of"):
                self.assertIn(info["variant_of"], os.listdir(C.CONTEXTS))

    def test_references_fill_known_slots(self):
        known = {r["slot"] for r in C.read(os.path.join(C.SLOTS, "slots.csv"))}
        for name in os.listdir(C.CONTEXTS):
            for r in C.read(os.path.join(C.CONTEXTS, name, "references.csv")):
                if r["why"] != "gap":  # a bare gap row names no source, so it fills no slot
                    self.assertIn(r["slot"], known, "%s uses an unknown slot %r" % (name, r["slot"]))
        for r in C.read(os.path.join(C.SLOTS, "shared-references.csv")):
            self.assertIn(r["slot"], known)

    def test_slots_inherit_shared_and_flag_gaps(self):
        rows = C.slots("video-editing")
        self.assertIn(("project", "shared"), {(r["slot"], r["state"]) for r in rows})
        self.assertNotIn("privacy", {r["slot"] for r in rows}, "a package without the people tag gets no privacy fill")
        gaps = [r for r in rows if r["state"] == "gap"]
        self.assertTrue(gaps and all(r["search"] and r["status"] == "proposed" for r in gaps))

    def test_role_bonus_ignores_package_order(self):
        a = {"x": [{"kind": "cue", "text": "oven", "instead": "", "roles": "pm", "status": "proposed"}],
             "y": [{"kind": "not", "text": "fridge", "instead": "x", "roles": "", "status": "proposed"}]}
        b = dict(reversed(list(a.items())))
        scores = lambda d: sorted((v, p) for v, p, _w in C.detect("fridge", "pm", d))
        self.assertEqual(scores(a), scores(b))
        self.assertEqual(scores(a), [(1.0, "x")])

    def test_one_lone_word_is_not_enough(self):
        dets = {"a": [{"kind": "cue", "text": "feed", "instead": "", "roles": "", "origin": "", "status": "proposed"},
                      {"kind": "cue", "text": "claims", "instead": "", "roles": "", "origin": "", "status": "proposed"}]}
        self.assertEqual(C.detect_pick("should I feed my sourdough starter", None, dets), set())
        self.assertEqual(C.detect_pick("feed the claims file", None, dets), {"a"})

    def test_hyphenated_cue_is_a_phrase(self):
        self.assertFalse(C._hit("roll the dice", C.tokens("roll the dice"), "b-roll"))
        self.assertTrue(C._hit("cut the b-roll", C.tokens("cut the b-roll"), "b-roll"))

    def test_core_holds_no_field_words(self):
        src = open(os.path.join(HERE, "context.py")).read().lower()
        cues = {r["text"] for rows in C.detectors().values() for r in rows if len(r["text"]) > 6 and " " in r["text"]}
        self.assertFalse([c for c in cues if c in src], "field phrases belong in the packages, not the router")

    def test_not_cue_moves_the_pick(self):
        dets = {"a": [{"kind": "cue", "text": "fridge", "instead": "", "roles": "", "status": "proposed"}],
                "b": [{"kind": "cue", "text": "fridge", "instead": "", "roles": "", "status": "proposed"},
                      {"kind": "not", "text": "recipe", "instead": "a", "roles": "", "status": "proposed"}]}
        ranked = C.detect("fridge recipe", dets=dets)
        self.assertEqual(ranked[0][1], "a")

    def test_clash_check_tells_agreement_from_clash(self):
        defs = clash.definitions()
        shared = {k: v for k, v in defs.items() if len(v) > 1}
        kinds = {len(set(v.values())) > 1 for v in shared.values()}
        self.assertEqual(kinds, {True, False}, "both clashes and agreements exist, so the check is not a rubber stamp")


if __name__ == "__main__":
    unittest.main()
