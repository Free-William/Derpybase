"""Tests for ask_anyway.py: views come from rows, every check catches a planted bad row, and routing/briefs/drop hold. Stdlib only."""
import csv
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ask_anyway as a  # noqa: E402


class Planted(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        for f in os.listdir(a.ROWS):
            shutil.copy(os.path.join(a.ROWS, f), self.tmp)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def edit(self, name, rid, col, value):
        path = os.path.join(self.tmp, name + ".csv")
        with open(path, encoding="utf-8", newline="") as fh:
            rows = list(csv.DictReader(fh))
        head = list(rows[0].keys())
        hit = [r for r in rows if r[head[0]] == rid]
        self.assertTrue(hit, "no row %s in %s" % (rid, name))
        for r in hit:
            r[col] = value
        with open(path, "w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=head, lineterminator="\n")
            w.writeheader()
            w.writerows(rows)

    def drop_row(self, name, rid):
        path = os.path.join(self.tmp, name + ".csv")
        with open(path, encoding="utf-8", newline="") as fh:
            rows = list(csv.DictReader(fh))
        head = list(rows[0].keys())
        kept = [r for r in rows if r[head[0]] != rid]
        self.assertLess(len(kept), len(rows))
        with open(path, "w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=head, lineterminator="\n")
            w.writeheader()
            w.writerows(kept)

    def fails(self, cid):
        return [m for c, m in a.check(self.tmp) if c == cid]

    def test_clean_rows_pass(self):
        self.assertEqual(a.check(self.tmp), [])

    def test_aa1_duplicate_id(self):
        self.edit("asks", "A02", "id", "A01")
        self.assertTrue(self.fails("AA1"))

    def test_aa1_empty_table(self):
        path = os.path.join(self.tmp, "signals.csv")
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(",".join(a.COLUMNS["signals"]) + "\n")
        self.assertTrue(self.fails("AA1"))

    def test_aa2_unknown_kind(self):
        self.edit("asks", "A01", "kinds", "K1 K99")
        self.assertTrue(self.fails("AA2"))

    def test_aa2_unknown_eval_kind(self):
        self.edit("eval_asks", "H01", "kinds", "K99")
        self.assertTrue(self.fails("AA2"))

    def test_aa2_unknown_lever(self):
        self.edit("kinds", "K1", "levers", "L2, L42")
        self.assertTrue(self.fails("AA2"))

    def test_aa2_unknown_outcome(self):
        self.edit("asks", "A01", "outcome", "won")
        self.assertTrue(self.fails("AA2"))

    def test_aa2_unknown_signal_kind(self):
        self.edit("signals", "S01", "kind", "K99")
        self.assertTrue(self.fails("AA2"))

    def test_aa3_bad_date(self):
        self.edit("asks", "A01", "date", "2026-02-30")
        self.assertTrue(self.fails("AA3"))

    def test_aa3_bad_ref(self):
        self.edit("asks", "A01", "refs", "PR 5, issue 9")
        self.assertTrue(self.fails("AA3"))

    def test_aa4_kept_without_ref(self):
        self.edit("asks", "A02", "refs", "")
        self.assertTrue(self.fails("AA4"))

    def test_aa4_eval_kept_without_ref(self):
        self.edit("eval_asks", "H01", "refs", "")
        self.assertTrue(self.fails("AA4"))

    def test_aa5_names_who(self):
        self.edit("asks", "A03", "ask", "Claude suggested checking every page against games.")
        self.assertTrue(self.fails("AA5"))

    def test_aa5_screen_rows_too(self):
        self.edit("levers", "L7", "what_the_agent_does", "Anyone looking to hire drops an idea.")
        self.assertTrue(self.fails("AA5"))

    def test_aa5_screens_outcomes_and_probes(self):
        self.edit("outcomes", "kept", "means", "Will approved this row.")
        self.assertTrue(self.fails("AA5"))
        self.edit("outcomes", "kept", "means", "It became work that landed.")
        self.edit("probes", "K1", "smallest_try", "Ask Codex to build a toy.")
        self.assertTrue(self.fails("AA5"))

    def test_aa7_bad_regex_and_weight(self):
        self.edit("signals", "S01", "pattern", "[unclosed")
        self.assertTrue(self.fails("AA7"))
        self.edit("signals", "S01", "pattern", r"\bsilly\b")
        self.edit("signals", "S01", "weight", "0")
        self.assertTrue(self.fails("AA7"))

    def test_aa7_missing_probe_for_kind(self):
        self.drop_row("probes", "K7")
        self.assertTrue(self.fails("AA7"))

    def test_aa7_missing_signal_for_kind(self):
        self.drop_row("signals", "S13")
        self.assertTrue(self.fails("AA7"))

    def test_aa8_replay_gate_catches_routing_collapse(self):
        # Replace every signal pattern with an unmatchable token so routing collapses below 0.80
        path = os.path.join(self.tmp, "signals.csv")
        with open(path, encoding="utf-8", newline="") as fh:
            rows = list(csv.DictReader(fh))
        head = list(rows[0].keys())
        for r in rows:
            r["pattern"] = "zzzz_never_matches_zzzz"
        with open(path, "w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=head, lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
        self.assertTrue(self.fails("AA8"))

    def test_aa8_catches_broken_leak_guard(self):
        bad = a.check(self.tmp, screen=lambda _texts: [])
        self.assertTrue([m for c, m in bad if c == "AA8" and "leak guard" in m])

    def test_views_are_fresh(self):
        for path, text in a.build().items():
            with open(path, encoding="utf-8") as fh:
                self.assertEqual(fh.read(), text, "%s is stale: run ask_anyway.py build" % path)

    def test_ledger_counts_match_rows(self):
        d = a.load(self.tmp)
        text = a.page(d)
        self.assertIn("**%d asks**" % len(d["asks"]), text)
        for r in d["asks"]:
            self.assertIn(r["ask"].replace("|", "\\|"), text)

    def test_brief_quotes_the_words(self):
        text = a.brief("what if the dashboard could hum")
        self.assertIn('"what if the dashboard could hum"', text)
        self.assertEqual(text.count("**"), 2 * len(a.load()["brief"]))
        self.assertEqual(a.score_brief(text)["total"], 5)

    def test_brief_modes_and_invalid_mode(self):
        d = a.load(self.tmp)
        w = "what if our own rules bias us too much?"
        act = a.brief(w, d=d, mode="actionable")
        inv = a.brief(w, d=d, mode="invert")
        blk = a.brief(w, d=d, mode="blank")
        self.assertEqual(a.score_brief(act)["total"], 5)
        self.assertEqual(a.score_brief(inv)["total"], 5)
        self.assertEqual(a.score_brief(blk)["total"], 0)
        self.assertLess(a.score_brief(inv)["words"], a.score_brief(act)["words"])
        self.assertIn("Null-First Inversion", inv)
        self.assertEqual(inv.count("**"), 2 * len(d["invert_brief"]))
        with self.assertRaises(ValueError):
            a.brief(w, d=d, mode="bogus")

    def test_route_fallback_and_exclude_self(self):
        d = a.load(self.tmp)
        fb = a.route("zzz blurb", d=d)
        self.assertTrue(fb["fallback"])
        self.assertEqual(fb["kind_ids"], ["K2"])
        self.assertIn("L9", fb["lever_ids"])
        # Self-exclusion prevents A06 from returning itself as precedent
        r_a06 = [r for r in d["asks"] if r["id"] == "A06"][0]
        info = a.route(r_a06["ask"], d=d, exclude_id="A06")
        self.assertNotIn("A06", [p["id"] for p in info["precedents"]])
        self.assertTrue(info["precedents"])

    def test_drop_refuses_names_and_accepts_clean_hunch(self):
        d = a.load(self.tmp)
        bad_ok, bad_res = a.drop("Will thought the dashboard could hum", date="2026-12-22", d=d)
        self.assertFalse(bad_ok)
        self.assertIn("REFUSED by AA5", bad_res["message"])
        self.assertTrue(bad_res["hits"])

        ok, res = a.drop("what if the dashboard could hum", date="2026-12-22", d=d)
        self.assertTrue(ok)
        self.assertEqual(res["row"]["id"], "A21")
        self.assertEqual(res["row"]["date"], "2026-12-22")
        self.assertEqual(res["row"]["outcome"], "open")
        self.assertIn("K1", res["row"]["kinds"])
        self.assertEqual(a.score_brief(res["brief"])["total"], 5)

    def test_replay_numbers_and_p62_transfer(self):
        d = a.load(self.tmp)
        rep = a.replay(d=d)
        self.assertEqual(rep["modes"]["blank"]["mean_score"], 0.0)
        self.assertEqual(rep["modes"]["actionable"]["mean_score"], 5.0)
        self.assertEqual(rep["modes"]["invert"]["mean_score"], 5.0)
        self.assertGreaterEqual(rep["sets"]["held_out"]["top2_rate"], 0.80)
        self.assertEqual(rep["leak_guard"]["drop_refused"], rep["leak_guard"]["n"])
        self.assertEqual(rep["leak_guard"]["brief_flagged"], rep["leak_guard"]["n"])
        self.assertEqual(rep["leak_guard"]["blank_caught"], 0)

        # P62 cross-field transfer: hospital near-miss whisper works with zero domain code
        wh = "The hospital shift handoff card looks fine, yet a near-miss happened twice."
        ok, res = a.drop(wh, date="2026-12-22", d=d, mode="invert")
        self.assertTrue(ok)
        self.assertTrue(set(res["route"]["kind_ids"]) & {"K3", "K6"})
        self.assertEqual(a.score_brief(res["brief"])["total"], 5)


if __name__ == "__main__":
    unittest.main()
