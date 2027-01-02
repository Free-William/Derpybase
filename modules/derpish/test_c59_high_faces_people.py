# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""C59 regression & invariant tests: High Derpish faces people (HDF-1..7).

Covers row-driven phrasing guards, never-vague pathway ask-backs, open_up/open_steps/raise_steps
fail-closed invariants, tiers.csv <-> opens.csv parity, and spider.py / handoff.py hardening.
"""
import contextlib
import csv
import io
import json
import os
import re
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "findings"))
sys.path.insert(0, os.path.join(HERE, "findings", "handoff"))

import derpish as dl  # noqa: E402
import handoff  # noqa: E402
import spider  # noqa: E402


class TestC59HighFacesPeople(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.T = dl.Language()

    def test_no_infix_phrasing_hijacks_on_queries(self):
        # Data queries with prepositions must not be hijacked by statement/act phrasings.
        traps = [
            "What are the names of all items for sale?",
            "Show all flights after 2020.",
            "Which cars were built before 1980?",
            "What is the maximum price per store?",
            "List all visits between 2024 and 2025.",
            "List members who joined since 2022.",
            "Find logs recorded while the server was down.",
            "Show leases active until December.",
            "Compare this quarter's output to the previous quarter for each plant.",
            "Keep only the most recent status update for each ticket.",
        ]
        for q in traps:
            self.assertEqual(dl.meet(self.T, q), [], f"query was hijacked: {q!r}")

        # Legitimate workflow / expression statements still match cleanly.
        valid = [
            ("hold the price for ten days", "lasting"),
            ("the count according to the vendor sheet", "according to"),
            ("the score is over 70", "more than"),
            ("count it again since I misread the dice", "because"),
            ("ask Priya, then publish", "then"),
            ("apples for red", "lasting"),
        ]
        for stmt, want in valid:
            got = [w for w, _, _ in dl.meet(self.T, stmt)]
            self.assertEqual(got, [want], f"statement failed: {stmt!r} -> {got!r}")

    def test_existential_count_not_count_where(self):
        for q in (
            "How many continents are there?",
            "How many countries are listed?",
            "How many employees are there?",
            "How many courses are available?",
        ):
            self.assertEqual(dl.meet(self.T, q), [], f"bare existential matched: {q!r}")

        for q in (
            "How many airlines are from USA?",
            "How many visitors below age 30 are there?",
            "How many students are older than 20?",
            "How many dogs have an owner in France?",
            "Count visits between 2026-01-01 and 2026-03-31.",
        ):
            got = {w for w, _, _ in dl.meet(self.T, q)}
            self.assertEqual(got, {"count where"}, f"real count where failed: {q!r} -> {got!r}")

    def test_lead_in_stripping_and_natural_phrasings(self):
        cases = [
            ("How many items are in each category?", "count by"),
            ("Find the number of singers for each country.", "count by"),
            ("What is the number of employees from each city?", "count by"),
            ("For each hometown, how many teachers are there?", "count by"),
            ("What is the total amount spent per department?", "add up each"),
            ("Find the average age of all singers.", "average of"),
            ("Return the average attendance across all shows.", "average of"),
            ("Compute the average age of all the dogs.", "average of"),
            ("How many distinct neighborhoods are represented?", "count different"),
            ("How many distinct nationalities are there?", "count different"),
        ]
        for q, want in cases:
            got = {w for w, _, _ in dl.meet(self.T, q)}
            self.assertEqual(got, {want}, f"{q!r} -> {got!r}, want {want!r}")

        # Multi-sentence / semicolon compound queries and noun-phrase hijack must not land.
        self.assertEqual(dl.meet(self.T, "Find the number of staff in each shop; show the shop name too."), [])
        self.assertEqual(dl.meet(self.T, "Which shops are above average? Give me the shop names."), [])
        self.assertEqual(dl.meet(self.T, "What are the different models that are lighter than 3500?"), [])

    def test_all_phrasings_t52_bijective_and_zero_field_leaks(self):
        rows = dl.phrasings(self.T)
        fill = {1: "apples", 2: "red", 3: "5"}
        for r in rows:
            said = re.sub(r"\{(\d)\}", lambda m: fill[int(m.group(1))], r["phrasing"])
            got = {w for w, _, _ in dl.meet(self.T, said)}
            self.assertEqual(got, {r["word"]}, f"phrasing collision: {r['phrasing']!r} -> {got!r}")

        field = {k.lower() for k in dl.pack_index() if " " not in k}
        for r in rows:
            leaks = [w for w in re.findall(r"[a-z]+", r["phrasing"].lower()) if w in field]
            self.assertEqual(leaks, [], f"field word leak in phrasing {r['phrasing']!r}: {leaks}")

        # New guard / vague tables must exist as rows and stay field-word free.
        guards = dl.phrasing_guards(self.T)
        vagues = dl.vague_cues(self.T)
        self.assertTrue(guards, "rows/phrasing-guards.csv must be non-empty")
        self.assertTrue(vagues, "rows/vague-cues.csv must be non-empty")
        for r in vagues:
            self.assertNotIn(r["cue"].lower(), field, f"field word leak in vague cue: {r['cue']!r}")

    def test_pathway_signals_multi_and_average_field_projection(self):
        # Clean single-table average of <field> of <entities> stages `each` + `average of` cleanly.
        p_clean = dl.pathway(self.T, "What is the average earnings of poker players?")
        self.assertEqual(p_clean["unclear"], [])
        self.assertEqual([s["word"] for s in p_clean["high"]], ["each", "average of"])

        # Filtered / grouped / nested-of averages must ask honestly.
        for q in (
            "What is the average age of singers from France?",
            "What is the average age of singers per country?",
            "What is the average edispl of the cars of model volvo?",
            "What is the average age of the visitors whose membership level is not higher than 4?",
            "What is the average and maximum age of singers?",
        ):
            p = dl.pathway(self.T, q)
            self.assertTrue(p["unclear"], f"expected pathway ask-back on {q!r}")

        # Two measures ('and') must not emit a single High step plan, both via slot_block and via pathway has_two.
        p_two = dl.pathway(self.T, "What is the average and maximum age of singers?")
        self.assertEqual(p_two["high"], [])
        self.assertEqual(p_two["plain"], [])
        p_two_fields = dl.pathway(self.T, "What is the average age and height of singers?")
        self.assertTrue(len(p_two_fields["reading"]) == 1)
        self.assertTrue(p_two_fields["unclear"])
        self.assertEqual(p_two_fields["high"], [])
        self.assertEqual(p_two_fields["plain"], [])

        # Multi-signal slot surfaces ALL signals, not just the first.
        p_multi = dl.pathway(self.T, "How many orders from Paris are late in each region?")
        self.assertTrue(len(p_multi["unclear"]) >= 1)
        p_multi2 = dl.pathway(self.T, "How many orders from Paris that arrived before noon are late?")
        self.assertGreaterEqual(len(p_multi2["unclear"]), 2, f"dropped second signal: {p_multi2['unclear']}")

        # Negation / anti-join and nested superlative inside count where must ask.
        for q in (
            "How many dogs have not gone through any treatment?",
            "How many cars have a larger accelerate than the car with the largest horsepower?",
            "How many battles did not lose any ship with tonnage '225'?",
        ):
            p = dl.pathway(self.T, q)
            self.assertTrue(p["unclear"], f"expected pathway ask-back on {q!r}")

        # Range 'between X and Y' inside count where must not misread 'and' as two asks.
        p_band = dl.pathway(self.T, "Count visits between 2026-01-01 and 2026-03-31.")
        self.assertEqual(p_band["unclear"], [])
        self.assertEqual([s["word"] for s in p_band["high"]], ["count where"])

    def test_pathway_never_vague_fail_closed(self):
        vague_cases = [
            ("Which store is the best?", "best"),
            ("Show me recent complaints.", "recent"),
            ("Flag any unusual expenses.", "unusual"),
            ("Count active members by city.", "active"),
            ("Rank our top-performing staff.", "top-performing"),
            ("Give me a quick overview of last year.", "overview"),
        ]
        for q, cue in vague_cases:
            p = dl.pathway(self.T, q)
            self.assertEqual((p["high"], p["plain"]), ([], []), q)
            joined = " ".join(p["unclear"]).lower()
            self.assertIn(cue, joined, f"missing vague cue {cue!r} in unclear for {q!r}: {p['unclear']}")

        # 'most recent' is an exact superlative (newest of), not vague 'recent'.
        p_exact = dl.pathway(self.T, "the most recent order by date")
        self.assertEqual(p_exact["unclear"], [])
        self.assertEqual([s["word"] for s in p_exact["high"]], ["newest of"])

    def test_open_up_core_words_and_gaps(self):
        tiers_map = dl.tiers(self.T)
        core_words = sorted({r["word"] for r in dl.phrasings(self.T) if r["word"] not in tiers_map})
        self.assertGreaterEqual(len(core_words), 30)
        for w in core_words:
            try:
                res = dl.open_up(self.T, w, {1: "a", 2: "b", 3: "c"})
            except KeyError as exc:
                self.fail(f"open_up raised KeyError on core word {w!r}: {exc}")
            self.assertIsInstance(res, str, f"open_up failed on core word {w!r}: {res!r}")
            self.assertTrue(res.strip())

        self.assertIsInstance(dl.open_up(self.T, "share out", {1: "amount", 2: "piles"}), dl.Held)
        with self.assertRaises(KeyError):
            dl.open_up(self.T, "nonexistent word xyz", {1: "a"})

    def test_open_steps_and_raise_steps_fail_closed(self):
        # {1} inside step name ({out}) must not be corrupted by slot expansion.
        opened = dl.open_steps(self.T, [dict(name="{1} total", word="total of", args="amounts")])
        self.assertEqual(opened[-1]["name"], "{1} total")
        self.assertEqual(opened[0]["name"], "{1} total ~1")

        # Missing required args in open_steps must raise ValueError, not IndexError.
        try:
            with self.assertRaises(ValueError):
                dl.open_steps(self.T, [dict(name="out", word="count by", args="only_one")])
        except IndexError as exc:
            self.fail(f"open_steps raised raw IndexError instead of ValueError: {exc}")

        # raise_steps must fail closed (stay plain) when extra args are present (1-row and multi-row).
        st1 = [dict(name="x", word="with", args='a|"by"|b|EXTRA_ARG')]
        self.assertEqual(dl.raise_steps(self.T, st1), st1)

        st2 = [
            dict(name="x ~1", word="keep", args="items|pred|EXTRA_ARG"),
            dict(name="x", word="count", args="x ~1"),
        ]
        self.assertEqual(dl.raise_steps(self.T, st2), st2)

    def test_tiers_and_opens_core_words_parity(self):
        tiers_rows = {r["word"]: r for r in dl._csv("tiers.csv", self.T.rows)}
        opens_map = dl.opens(self.T)
        for word, rows in sorted(opens_map.items()):
            self.assertIn(word, tiers_rows)
            declared = {x.strip() for x in tiers_rows[word]["core words"].split("|") if x.strip()}
            actual = {r["word"] for r in rows}
            # Every step word emitted by opens.csv must be declared in tiers.csv core words,
            # and declared core words must appear either as a step word or as a callable arg (e.g. 'count').
            args_tokens = {tok.strip() for r in rows for tok in r["args"].split("|")}
            self.assertTrue(
                actual <= declared,
                f"tiers.csv missing opens.csv words for {word!r}: actual={sorted(actual)} declared={sorted(declared)}",
            )
            self.assertTrue(
                declared <= (actual | args_tokens),
                f"tiers.csv lists unused core words for {word!r}: declared={sorted(declared)} actual={sorted(actual)}",
            )

    def test_spider_label_and_clean_io(self):
        self.assertEqual(
            spider.label("SELECT count(*) FROM t WHERE a = 1 EXCEPT SELECT count(*) FROM t WHERE b = 2"),
            "none",
        )
        self.assertEqual(
            spider.label("SELECT count(*) FROM t WHERE a = 1 ORDER BY b LIMIT 1"),
            "none",
        )
        self.assertEqual(
            spider.label("SELECT count(*) FROM t WHERE a = 1 HAVING count(*) > 2"),
            "none",
        )
        self.assertEqual(spider.label("SELECT avg(t1.age) FROM singer AS t1"), "average of")
        self.assertEqual(spider.label("SELECT avg(age) FROM singer"), "average of")

        # Clean file closing under -W error.
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "dev.json")
            with open(p, "w", encoding="utf-8") as f:
                json.dump([{"question": "What is the average age?", "query": "SELECT avg(t1.age) FROM singer AS t1"}], f)
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                spider.main(p)
            self.assertIn("average of", buf.getvalue())

    def test_handoff_scorer_uses_meet_and_handles_ambiguity(self):
        with tempfile.TemporaryDirectory() as td:
            # Empty asks CSV must not raise IndexError and must write LF header cleanly.
            empty_in = os.path.join(td, "empty.csv")
            empty_out = os.path.join(td, "empty_out.csv")
            with open(empty_in, "w", encoding="utf-8", newline="") as f:
                f.write("id,ask,expect,author,licence\n")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                tally = handoff.score(empty_in, empty_out)
            self.assertEqual(tally["pathway"], {})
            with open(empty_out, "rb") as f:
                raw = f.read()
            self.assertNotIn(b"\r\n", raw)

            # Multi-parse ambiguity for the same word must score as 'asked' in pathway, not 'wrong'.
            amb_in = os.path.join(td, "amb.csv")
            amb_out = os.path.join(td, "amb_out.csv")
            with open(amb_in, "w", encoding="utf-8", newline="") as f:
                w = csv.writer(f, lineterminator="\n")
                w.writerow(["id", "ask", "expect", "author", "licence"])
                w.writerow([
                    "a1",
                    "What are the number of concerts that occurred in the stadium with the largest capacity ?",
                    "none",
                    "test",
                    "CC0",
                ])
                w.writerow(["a2", "What is the airport name for airport 'AKO'?", "none", "test", "CC0"])
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                tally = handoff.score(amb_in, amb_out)
            self.assertEqual(tally["phrasings"].get("wrong", 0), 1)  # a1 matches count where; a2 is cleanly landed (none)
            self.assertEqual(tally["pathway"].get("wrong", 0), 0)
            self.assertEqual(tally["pathway"].get("asked", 0), 1)
            self.assertEqual(tally["pathway"].get("landed", 0), 1)
            with open(amb_out, "rb") as f:
                raw = f.read()
            self.assertNotIn(b"\r\n", raw)

    def test_spider_dev_benchmark_floor(self):
        spider_csv = os.path.join(HERE, "findings", "handoff", "asks-spider-dev.csv")
        with open(spider_csv, encoding="utf-8", newline="") as f:
            asks = list(csv.DictReader(f))
        ph_hi_landed = ph_hi_wrong = pw_hi_landed = pw_hi_wrong = pw_wrong = pw_non_cd_wrong = 0
        for a in asks:
            m = dl.meet(self.T, a["ask"])
            got = {w for w, _, _ in m}
            v_ph = handoff.verdict(got, a["expect"])
            p = dl.pathway(self.T, a["ask"])
            v_pw = v_ph
            if v_pw in ("landed", "wrong") and p["reading"] and p["unclear"]:
                v_pw = "asked"
            if a["expect"] != "none":
                if v_ph == "landed":
                    ph_hi_landed += 1
                elif v_ph == "wrong":
                    ph_hi_wrong += 1
                if v_pw == "landed":
                    pw_hi_landed += 1
                elif v_pw == "wrong":
                    pw_hi_wrong += 1
            if v_pw == "wrong":
                pw_wrong += 1
                if got != {"count different"}:
                    pw_non_cd_wrong += 1
        self.assertGreaterEqual(ph_hi_landed, 50, f"phrasings High landed {ph_hi_landed}/83 below floor 50")
        self.assertEqual(ph_hi_wrong, 0, f"phrasings High wrong {ph_hi_wrong} > 0")
        self.assertGreaterEqual(pw_hi_landed, 40, f"pathway High landed {pw_hi_landed}/83 below floor 40")
        self.assertEqual(pw_hi_wrong, 0, f"pathway High wrong {pw_hi_wrong} > 0")
        self.assertLessEqual(pw_wrong, 25, f"pathway total wrong {pw_wrong} > 25")
        self.assertLessEqual(pw_non_cd_wrong, 12, f"pathway non-count-different wrong {pw_non_cd_wrong} > 12")


if __name__ == "__main__":
    unittest.main()
