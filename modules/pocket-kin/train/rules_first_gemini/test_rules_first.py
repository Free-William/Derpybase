# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Unit tests for rules_first_gemini: frozen vocabulary check, CSV integrity, deterministic translation, and pathways."""
import csv
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TRAIN_DIR = os.path.dirname(HERE)
MODS_DIR = os.path.dirname(os.path.dirname(TRAIN_DIR))
sys.path.insert(0, TRAIN_DIR)
sys.path.insert(0, HERE)

import rules_first as RF  # noqa: E402
import translator as TR  # noqa: E402


class RulesFirstTests(unittest.TestCase):
    def test_phrases_csv_schema_and_frozen_words(self):
        words_csv = os.path.join(MODS_DIR, "derpish", "rows", "words.csv")
        with open(words_csv, encoding="utf-8") as wf:
            frozen = {r["word"] for r in csv.DictReader(wf)}
        ids = set()
        with open(RF.PHRASES_CSV, newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        self.assertGreater(len(rows), 50)
        for r in rows:
            self.assertNotIn(None, r, f"Extra unquoted comma in row {r}")
            for col in ("id", "scope", "tier", "pattern", "emit", "note"):
                self.assertTrue((r[col] or "").strip(), f"Empty {col} in {r}")
            self.assertNotIn(r["id"], ids, f"Duplicate rule id {r['id']}")
            ids.add(r["id"])
            if r["scope"] != "lead":
                for chunk in r["emit"].split(";"):
                    w = chunk.split(":", 1)[0]
                    self.assertIn(w, frozen, f"Rule {r['id']} emits non-frozen word {w!r}")

    def test_strict_covers_operators_and_refuses_unknown_natural(self):
        rules = RF.load_rules(tier="strict")
        ask = "Use the library fair review notes. Keep entries matching 'is open'. Remove duplicates in first occurrence order. Count the remaining entries."
        res = RF.translate_ask(ask, rules, verify_pip=True)
        self.assertTrue(res["covered"])
        self.assertEqual([s["word"] for s in res["steps"]], ["keep", "without repeats", "count"])
        pw = RF.to_pathway(ask, res["lines"])
        self.assertIsNotNone(pw)
        self.assertTrue(all(TR.check_pathway(pw, pw).values()))

        nat = "Summarize this incident note for the team in at most two sentences. Inputs: T01-note.txt."
        self.assertFalse(RF.translate_ask(nat, rules, verify_pip=True)["covered"])

    def test_pair_and_multi_step_rules(self):
        rules = RF.load_rules(tier="strict")
        r1 = RF.translate_ask("Use the garden club budget. Subtract garden club spending. Calculate the remaining budget.", rules)
        self.assertTrue(r1["covered"])
        self.assertEqual(r1["steps"][0]["word"], "minus")

        r2 = RF.translate_ask("Use the garden club feedback. Count comments by sentiment.", rules)
        self.assertTrue(r2["covered"])
        self.assertEqual([s["word"] for s in r2["steps"]], ["group", "count each"])
        pw2 = RF.to_pathway("Use the garden club feedback. Count comments by sentiment.", r2["lines"])
        self.assertTrue(all(TR.check_pathway(pw2, pw2).values()))


if __name__ == "__main__":
    unittest.main()
