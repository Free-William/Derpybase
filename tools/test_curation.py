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
    def test_open_has_no_result(self):
        for status in ("open", "none_fit", "reopened"):
            store = asks.load_store()
            store["decisions"][0].update(status=status, chosen_rule_id="unknown",
                                         contact_list="fake", contact_count="99")
            with self.subTest(status=status), self.assertRaises(asks.HoldError):
                asks.validate_store(store)

    def test_stream(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "stream"
            p.write_text("\n".join(json.dumps(dict(id=k, reply=i), indent=2)
                                   for i,k in enumerate("aba")))
            self.assertEqual(trials.read_replies(p), {"a":0, "b":1})

    def test_creator_required(self):
        b = creators.Book()
        for page in ("https://example.org/song", "dataset:m21-bach"):
            self.assertTrue(creators.gate_track(b, dict(b.tracks[0], creator="unknown", page=page)))

    def test_urls(self):
        b = creators.Book()
        for u in ("https://", "https://x/a b", "https://x\nother", "https://?x"):
            with self.subTest(url=u):
                self.assertTrue(library.gate_https(None, dict(url=u)))
                self.assertTrue(creators.gate(b, dict(b.creators[0], homepage=u)))
                self.assertTrue(creators.gate_obs(b, dict(b.obs[0], source=u)))

    def test_js_regex(self):
        src = 'const q = /"/; function real(){ const r = /}/;\n' + 'x++;\n'*60 + 'return x;}'
        self.assertIn("returnx;", dict(check.js_functions(src)).get("real",""))
        path = ROOT / "semantic-layer/ux/app.html"
        self.assertIn("flyChip", dict(check.js_functions(check.js_source(str(path),path.read_text()))))

    def test_missing_and_negative(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as root, patch.object(check.subprocess, "run") as run:
            run.return_value.stdout = b"deleted.csv\0"
            self.assertEqual(check.tracked(root), [])
        with patch.object(check,"rows",return_value=[dict(check="F",key="x",count="-1",reason="x")]):
            with self.assertRaises(ValueError):
                check.load_baseline(".")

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
