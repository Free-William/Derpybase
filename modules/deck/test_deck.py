"""Tests for the Deck. Every check row gets a planted bad input it must catch (spec 15.1)."""
import contextlib, copy, csv, io, os, shutil, sys, tempfile, unittest, datetime as dt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import deck  # noqa: E402


def ids(results, severity=None):
    return {r["check"] for r in results if severity is None or r["severity"] == severity}


class Clean(unittest.TestCase):
    def setUp(self):
        self.d = deck.load()

    def test_shipped_rows_have_no_errors(self):
        self.assertEqual(ids(deck.run_checks(self.d), "error"), set())

    def test_every_check_kind_has_code(self):
        res = deck.run_checks(self.d)
        self.assertFalse([r for r in res if r["says"] == "no code for this check kind"])

    def test_scores_are_probabilities(self):
        for s in self.d["situations"]:
            for c in self.d["cards"]:
                m = deck.score(self.d, c["card"], s["situation"])["mean"]
                self.assertTrue(0 < m < 1)


class Scores(unittest.TestCase):
    def setUp(self):
        self.d = deck.load()

    def trial(self, card, sit, outcome, origin="observed"):
        self.d["trials"].append({"at": "2026-12-14T00:00:00Z", "card": card, "situation": sit, "with": "",
                                 "outcome": outcome, "measure": "t", "evidence": "pr:1", "setup": "t", "by": "test", "origin": origin})

    def test_help_raises_and_hurt_lowers(self):
        before = deck.score(self.d, "sandbox-first", "choice-costly")["mean"]
        self.trial("sandbox-first", "choice-costly", "helped")
        up = deck.score(self.d, "sandbox-first", "choice-costly")["mean"]
        self.trial("sandbox-first", "choice-costly", "hurt"); self.trial("sandbox-first", "choice-costly", "hurt")
        down = deck.score(self.d, "sandbox-first", "choice-costly")["mean"]
        self.assertGreater(up, before); self.assertLess(down, up)

    def test_claimed_counts_less_than_observed(self):
        a = copy.deepcopy(self.d)
        self.trial("process-log", "long-run", "helped", "claimed")
        claimed = deck.score(self.d, "process-log", "long-run")["mean"]
        self.d = a; self.trial("process-log", "long-run", "helped", "observed")
        observed = deck.score(self.d, "process-log", "long-run")["mean"]
        self.assertLess(claimed, observed)

    def test_evidence_pools_up_the_tree_more_than_across(self):
        # human-scripts was tried in build-ux; build is its parent, naming-vocab is unrelated
        up = deck.score(self.d, "human-scripts", "build")["evidence"]
        across = deck.score(self.d, "human-scripts", "naming-vocab")["evidence"]
        self.assertGreater(up, across)


class Deal(unittest.TestCase):
    def setUp(self):
        self.d = deck.load()

    def test_same_rows_same_hand(self):
        self.assertEqual(deck.deal(self.d, "build-ux"), deck.deal(self.d, "build-ux"))

    def test_pass_is_always_dealt_on_a_play_turn(self):
        h = deck.deal(self.d, "play-turn")
        self.assertIn("play-pass", [x["card"] for x in h["always"]])
        self.assertEqual(deck.deal(self.d, "build-ux")["always"], [])

    def test_joker_is_outside_the_hand(self):
        for s in self.d["situations"]:
            h = deck.deal(self.d, s["situation"])
            self.assertTrue(h["jokers"])
            self.assertNotIn(h["jokers"][0]["card"], [x["card"] for x in h["hand"]])

    def test_joker_fit_is_never_in_the_evidence_hand(self):
        h = deck.deal(self.d, "uncertain-idea")
        self.assertNotIn("context-crossing", [x["card"] for x in h["hand"]])
        self.assertEqual(h["jokers"][0]["card"], "context-crossing")

    def test_new_card_gets_dealt_as_joker(self):
        self.d["cards"].append({"card": "brand-new", "family": "explore", "name": "N", "does": "x", "cost": "low",
                                "home": "h", "joined": "2026-12-14", "status": "active", "source": "s"})
        self.d["fits"].append({"card": "brand-new", "situation": "naming-vocab", "claim": "joker",
                               "origin": "proposed", "why": "w", "source": "s"})
        self.assertEqual(deck.deal(self.d, "naming-vocab")["jokers"][0]["card"], "brand-new")

    def test_evidence_moves_a_card_into_the_hand(self):
        hand = lambda: [x["card"] for x in deck.deal(self.d, "naming-vocab")["hand"]]
        self.assertNotIn("blind-readers", hand())
        for _ in range(4):
            self.d["trials"].append({"at": "2026-12-14T00:00:00Z", "card": "blind-readers", "situation": "naming-vocab",
                                     "with": "", "outcome": "helped", "measure": "m", "evidence": "pr:1", "by": "t", "origin": "observed"})
        self.assertIn("blind-readers", hand())

    def test_played_together_is_reported(self):
        h = deck.deal(self.d, "build-ux")
        self.assertTrue(any(set(t["cards"]) == {"human-scripts", "terrain-walk"} for t in h["together"]))


class GatherData(unittest.TestCase):
    """Nothing is rejected for good, pairs get tried, and evidence knows its setup."""

    def setUp(self):
        self.d = deck.load()

    def card(self, name):
        return next(c for c in self.d["cards"] if c["card"] == name)

    def test_combo_is_a_pair_never_played_together(self):
        for s in self.d["situations"]:
            for c in deck.deal(self.d, s["situation"])["combos"]:
                self.assertFalse(deck.played_together(self.d, *c["cards"]))

    def test_logging_a_combo_retires_it_from_combos(self):
        h = deck.deal(self.d, "next-steps")
        a, b = h["combos"][0]["cards"]
        self.d["trials"].append({"at": "2026-12-14T00:00:00Z", "card": a, "situation": "next-steps", "with": b,
                                 "outcome": "mixed", "measure": "m", "evidence": "pr:1", "setup": "t", "by": "t", "origin": "observed"})
        self.assertNotIn([a, b], [c["cards"] for c in deck.deal(self.d, "next-steps")["combos"]])

    def test_shelved_card_stays_in_the_joker_pool_not_the_hand(self):
        c = self.card("little-alone"); c["status"] = "shelved"; c["revisit_if"] = "a 3B model stops hedging"
        h = deck.deal(self.d, "next-steps")
        self.assertNotIn("little-alone", [x["card"] for x in h["hand"]])
        self.d["set"]["joker_slots"] = 40
        self.assertIn("little-alone", [j["card"] for j in deck.deal(self.d, "next-steps")["jokers"]])

    def test_setup_weights_matching_trials_more(self):
        same = deck.score(self.d, "little-trimmed", "next-steps", setup="qwen")["evidence"]
        other = deck.score(self.d, "little-trimmed", "next-steps", setup="some-future-model")["evidence"]
        self.assertGreater(same, other)


class PlantedBreaks(unittest.TestCase):
    """Each check row, one known-bad input."""

    def setUp(self):
        self.d = deck.load()

    def caught(self, check, **kw):
        self.assertIn(check, ids(deck.run_checks(self.d, **kw)))

    def test_D1_card_without_home(self):
        self.d["cards"][0]["home"] = ""; self.caught("D1")

    def test_D1_unknown_family(self):
        self.d["cards"][0]["family"] = "vibes"; self.caught("D1")

    def test_D2_card_with_no_situation(self):
        card = self.d["cards"][0]["card"]
        self.d["fits"] = [f for f in self.d["fits"] if f["card"] != card]; self.caught("D2")

    def test_D3_single_road(self):
        self.d["fits"] = [f for f in self.d["fits"] if not (f["situation"] == "long-run" and f["card"] != "fresh-threads")]
        self.caught("D3")

    def test_D4_typo_in_trial(self):
        self.d["trials"][0]["card"] = "human-scrpits"; self.caught("D4")

    def test_D4_unknown_with(self):
        self.d["trials"][0]["with"] = "nope"; self.caught("D4")

    def test_D5_trial_without_receipt(self):
        self.d["trials"][0]["evidence"] = "trust me"; self.caught("D5")

    def test_D6_rookie(self):
        self.caught("D6")

    def test_D7_untested_strong_claim(self):
        self.caught("D7", today=dt.date(2027, 6, 1))
        self.assertNotIn("D7", ids(deck.run_checks(self.d, today=dt.date(2026, 12, 14))))

    def test_D8_contradicted_claim(self):
        for _ in range(3):
            self.d["trials"].append({"at": "2026-12-14T00:00:00Z", "card": "usability-floor", "situation": "build-ux",
                                     "with": "", "outcome": "hurt", "measure": "m", "evidence": "pr:1", "by": "t", "origin": "observed"})
        self.caught("D8")

    def test_D9_edited_trial(self):
        base = copy.deepcopy(self.d["trials"])
        self.d["trials"][2]["outcome"] = "hurt"; self.caught("D9", base_trials=base)

    def test_D9_dropped_trial(self):
        base = copy.deepcopy(self.d["trials"])
        del self.d["trials"][0]; self.caught("D9", base_trials=base)

    def test_D9_appending_is_fine(self):
        base = copy.deepcopy(self.d["trials"])
        self.d["trials"].append(dict(base[0]))
        self.assertNotIn("D9", ids(deck.run_checks(self.d, base_trials=base)))

    def test_D10_loop(self):
        for s in self.d["situations"]:
            if s["situation"] == "build":
                s["parent"] = "build-ux"
        self.caught("D10")

    def test_D10_stray_parent(self):
        self.d["situations"][1]["parent"] = "nowhere"; self.caught("D10")

    def test_D11_shelved_without_revisit(self):
        self.d["cards"][0]["status"] = "shelved"; self.caught("D11")

    def test_D11_retired_is_not_a_status(self):
        self.d["cards"][0]["status"] = "retired"; self.caught("D11")

    def test_D12_trial_without_setup(self):
        self.d["trials"][0]["setup"] = ""; self.caught("D12")

    def test_unknown_check_kind_is_reported(self):
        self.d["checks"].append({"id": "D99", "kind": "telepathy", "severity": "error", "says": "", "why": ""})
        self.caught("D99")


class Commands(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.rows = os.path.join(self.tmp, "rows")
        shutil.copytree(deck.ROWS, self.rows)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def run_cmd(self, *argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = deck.main(list(argv), rows=self.rows)
        return code, out.getvalue()

    def count(self, table):
        with open(os.path.join(self.rows, table + ".csv"), newline="") as f:
            return sum(1 for _ in csv.DictReader(f))

    def test_try_appends(self):
        n = self.count("trials")
        self.run_cmd("try", "--card", "sandbox-first", "--situation", "choice-costly", "--outcome", "helped",
                     "--measure", "a VM answered it", "--evidence", "pr:1", "--setup", "claude")
        self.assertEqual(self.count("trials"), n + 1)

    def test_try_refuses_bad_evidence(self):
        n = self.count("trials")
        with self.assertRaises(SystemExit):
            self.run_cmd("try", "--card", "sandbox-first", "--situation", "choice-costly", "--outcome", "helped",
                         "--measure", "m", "--evidence", "vibes", "--setup", "claude")
        self.assertEqual(self.count("trials"), n)

    def test_add_card_then_deal(self):
        self.run_cmd("add-card", "--card", "rubber-duck", "--family", "check", "--name", "Rubber duck",
                     "--does", "explain it out loud to a small model", "--home", "nowhere yet", "--source", "test",
                     "--fits", "correctness:joker")
        code, out = self.run_cmd("deal", "correctness")
        self.assertIn("JOKER Rubber duck", out)

    def test_add_card_refuses_unknown_situation(self):
        n = self.count("cards")
        with self.assertRaises(SystemExit):
            self.run_cmd("add-card", "--card", "x", "--family", "check", "--name", "X", "--does", "d",
                         "--home", "h", "--source", "s", "--fits", "nowhere:strong")
        self.assertEqual(self.count("cards"), n)

    def test_views_are_fresh(self):
        tmpviews = os.path.join(self.tmp, "views")
        deck.build(deck.load(), out=tmpviews)
        for name in ["DECK.md", "scores.csv", "deck.html"]:
            with open(os.path.join(tmpviews, name), encoding="utf-8") as a, open(os.path.join(deck.VIEWS, name), encoding="utf-8") as b:
                self.assertEqual(a.read(), b.read(), f"views/{name} is stale: run deck.py build")


if __name__ == "__main__":
    unittest.main()
