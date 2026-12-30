import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / d) for d in ("modules/definition-asks", "modules/library",
                 "modules/cloud-trials", "modules/dossier", "tools/dup-scan")]
import asks
import library
import creators
import trials
import dossier
import check


class Curation(unittest.TestCase):
    def test_answers(self):
        a = asks.analyze_revision(asks.load_store(), "came-twice-may", 1)
        with self.assertRaises(asks.HoldError):
            asks.resolve_answers(a, {"Ghost": "exclude"})

    def test_header(self):
        state = {"bytes": b"name,age\n"}
        library.op_csv(None, None, state, None)
        self.assertEqual(state["header"], ["name", "age"])

    def test_proposed_links_are_separate(self):
        r = dict(entity="edge:a", attr="from", value="person:me", superseded_at="", approval="proposed")
        self.assertEqual(dossier.proposed({"store": [r]}, "person:me"), [])

    def test_replies(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "answers.json"
            p.write_text(json.dumps([dict(id="a", reply="yes")], indent=2))
            self.assertEqual(trials.read_replies(p), {"a": "yes"})

    def test_rejected_duplicate_preserves_recipes(self):
        lib = library.Lib(fetcher=lambda url: self.fail("duplicate fetched"))
        recipes = list(lib.t["recipes"])
        self.assertEqual(library.propose(lib, lib.ds("mdd"))["status"], "refused")
        self.assertEqual(lib.t["recipes"], recipes)

    def test_observations(self):
        book = creators.Book()
        obs = book.obs[0]
        for change in (dict(value="nan"), dict(observed_at="2026-02-30")):
            self.assertTrue(creators.gate_obs(book, dict(obs, **change)))

    def test_output_names(self):
        for name in ("idea:..", "application:a:b", "application:x/y", "bad"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                dossier.output_id(name, name.partition(":")[0])

    def test_rescore_precedence(self):
        packet = dict(round="R", agent="A", suite="S", level="L", set="X", mode="packet")
        corrected = dict(packet, mode="rescore")
        self.assertEqual(trials.current_results([packet, corrected, packet]), [corrected])

    def test_invalid_saved_decisions(self):
        for change in (dict(answers_json="[]"), dict(chosen_rule_id=""), dict(contact_count="5"),
                       dict(spec_sha256="wrong"), dict(supersedes="missing")):
            store = asks.load_store()
            store["decisions"][0].update(change)
            with self.subTest(change=change), self.assertRaises(asks.HoldError):
                asks.validate_store(store)

    def test_js(self):
        body = 'const x = "}";\n' * 60
        self.assertTrue(check.js_functions("const compute = () => {\n" + body + "}"))


if __name__ == "__main__":
    unittest.main()
