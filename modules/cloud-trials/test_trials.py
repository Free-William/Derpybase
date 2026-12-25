# SPDX-License-Identifier: Apache-2.0
"""Tests for cloud trials: packets build from the suites' own cases, scoring uses their own scorers, known-bad
replies are caught, and the recorded rounds still score the same from their stored replies."""
import csv
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import trials as T  # noqa: E402


def perfect(cs):
    out = {}
    for c in cs:
        w = c["want"]
        if w["measure"] == "refuse":
            out[c["id"]] = {"title": "x", "tiles": [], "refusals": ["not in the layer"]}
            continue
        t = {"title": "x", "rows": [w["by"].split("|")[0]] if w["by"] else [], "vals": [w["measure"].split("|")[0]], "viz": "bars"}
        if w["top"]:
            t["topN"] = int(w["top"].split("|")[0])
        out[c["id"]] = {"title": "x", "tiles": [t], "refusals": []}
    return out


class Trials(unittest.TestCase):
    def test_rows_agree(self):
        suites = {r["suite"] for r in T.rows("suites.csv")}
        self.assertTrue({"savant-tiles", "savant-explain", "derpish-pip", "groovy-talk"} <= suites)
        agents = {r["agent"] for r in T.rows("agents.csv")}
        for r in T.rows("results.csv"):
            self.assertIn(r["agent"], agents, r)
            self.assertIn(r["suite"], suites, r)
            self.assertLessEqual(int(r["right"]), int(r["of"]))

    def test_packet_has_every_item_once(self):
        cs = T.tiles_cases("meanings")
        self.assertEqual(len(cs), 88)
        text = T.packet_text("savant-tiles", "meanings", cs)
        for c in cs:
            self.assertEqual(text.count("**%s**:" % c["id"]), 1, c["id"])
        self.assertIn("fresh chat", text)
        self.assertEqual(text.count("Fields ("), len({c["group"] for c in cs}))   # one field list per layer

    def test_bare_hides_meanings(self):
        bare = T.packet_text("savant-tiles", "bare", T.tiles_cases("bare"))
        self.assertNotIn("Every booking including canceled ones", bare)
        self.assertIn("Every booking including canceled ones", T.packet_text("savant-tiles", "meanings", T.tiles_cases("meanings")))

    def test_perfect_and_bad_replies(self):
        cs = T.tiles_cases("meanings")
        sets, _ = T.score("savant-tiles", "meanings", perfect(cs))
        self.assertEqual(sum(s["right"] for s in sets.values()), 88)
        bad = perfect(cs)
        first = cs[0]["id"]
        bad[first] = {"title": "x", "tiles": [{"title": "x", "rows": [], "vals": ["made_up_measure"], "viz": "bars"}]}
        bad[cs[1]["id"]] = "Sure! Here's a chart of that."
        del bad[cs[2]["id"]]
        sets, items = T.score("savant-tiles", "meanings", bad)
        self.assertEqual(sum(s["right"] for s in sets.values()), 85)
        why = {i["id"]: i["why"] for i in items}
        self.assertTrue(why[first].startswith("field not in the list"))
        self.assertEqual(why[cs[2]["id"]], "no reply")
        self.assertEqual(sum(s["invented"] for s in sets.values()), 1)

    def test_pip_input_identity(self):
        for file, channel, expected in [
            ("cat-on-keyboard.png", {"channel": "snare", "kind": "drum"}, [1, 1]),
            ({}, {"channel": "kick", "kind": "drum"}, [0, 0]),
            ({"file": "dog.txt"}, {"kind": "drum"}, [0, 0]),
            ("dog.txt", {"channel": "snare", "kind": "synth"}, [0, 0]),
        ]:
            with self.subTest(file=file, channel=channel):
                _, items = T.score("derpish-pip", "", {
                    "case1-up": "what *folder for* says for *file*\n" + json.dumps({"file": file}),
                    "case2-up": "what *goes to* says for *channel*\n" + json.dumps({"channel": channel}),
                })
                up = {i["id"]: i["ok"] for i in items if i["set"] == "up"}
                self.assertEqual([up["case1"], up["case2"]], expected)

    def test_explain_catches_invented_number(self):
        c = T.explain_cases()[0]
        sets, _ = T.score("savant-explain", "", {c["id"]: "This is proposed with 97 percent confidence by 12 stewards."})
        self.assertEqual(sets["sample_proposals"]["right"], 0)

    def test_read_replies_tolerates_chat_habits(self):
        with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False) as f:
            f.write('Here you go!\n```json\n{"id": "a", "reply": "one"},\n\n{"id": "a", "reply": "two"}\n{"id": "b", "reply": {"tiles": []}}\nnot json {\n```\n')
        got = T.read_replies(f.name)
        os.unlink(f.name)
        self.assertEqual(got, {"a": "one", "b": {"tiles": []}})

    def test_c51_rescore_preserves_original_and_counts_once(self):
        rows = [r for r in T.rows("results.csv") if
                (r["round"], r["agent"], r["suite"]) == ("R1", "codex", "savant-explain")]
        self.assertEqual([r["right"] for r in rows[:2]], ["30", "29"])
        self.assertEqual(T.current_results(rows[:2]), [rows[1]])
        self.assertIn("| R1 | codex | savant-explain |  | 29/30 |", T.table())

    def test_w09_rescore_preserves_original_and_counts_once(self):
        rows = [r for r in T.rows("results.csv") if
                (r["round"], r["agent"], r["suite"]) == ("R1", "opus", "savant-explain")]
        self.assertEqual([r["right"] for r in rows[:2]], ["26", "25"])
        self.assertEqual(T.current_results(rows[:2]), [rows[1]])
        self.assertIn("| R1 | opus | savant-explain |  | 25/30 |", T.table())

    def test_recorded_rounds_rescore(self):
        """Every stored reply file of a packet suite scores to the totals recorded in results.csv."""
        rec = {}
        for r in T.current_results(T.rows("results.csv")):
            if r["suite"] in ("savant-tiles", "savant-explain", "derpish-pip"):
                k = (r["round"], r["agent"], r["suite"], r["level"])
                rec[k] = rec.get(k, 0) + int(r["right"])
        self.assertTrue(rec)
        for (rnd, agent, suite, level), right in rec.items():
            p = os.path.join(HERE, "runs", rnd, "replies", "%s-%s.jsonl" % (agent, T.tag(suite, level)))
            sets, _ = T.score(suite, level, T.read_replies(p))
            self.assertEqual(sum(s["right"] for s in sets.values()), right, p)


if __name__ == "__main__":
    unittest.main()
