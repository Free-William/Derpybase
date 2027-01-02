# SPDX-License-Identifier: Apache-2.0
"""Fail-first regression suite for C11 (PR 194 Hearth speaks for a home that can't):
- C11-F01: Full Self/Craft grounding + row-derived contrastive sibling boundaries + honest one-cloud Hearth framing
- C11-F02: Unvoiced homes addressed by home ID ('To mend:', '@green:', 'The Green:') wake Hearth
- C11-F03: Fail-closed home validation in system_lines/messages/label/footer/trial (no fake charters or path traversal)
- C11-F04: Bus truncation preserves mandatory Hearth attribution footer
- C11-F05: Mojibake-resilient blinding, plural/possessive/The-Green/own-view/cross-skin scrubbing + leak audit
- C11-F06: Hardened C15 schema checks (home_name uniqueness, safe IDs, format placeholders, one-cloud route, tell-apart blind)
- C11-F07: Automated tell-apart scorer (bar-voice, bar-craft, kappa, confusion pairs) and bar-echo overlap detector
- C11-F09: U6 declarative rows/packet-rules.csv validated and driving packet assembly
"""
import copy
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
MODS = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [HERE, os.path.join(MODS, "cloud-trials")]

import interpret as I  # noqa: E402
import voices as V  # noqa: E402
import homes as H  # noqa: E402

NOW = 1_765_200_000
T = "2025-12-08T13:00:00Z"


def edit(base, fn):
    d = copy.deepcopy(base)
    fn(d)
    return d


class C11PacketAndRows(unittest.TestCase):
    def setUp(self):
        self.d = V.load()

    def test_f01_packet_preserves_self_descriptions_and_craft_refusals(self):
        p = I.packet(self.d, "workshop")
        self.assertIn("What a test pass is checked against", p)
        self.assertIn("A check that nothing fails", p)
        self.assertIn("Every check has a known-bad input", p)
        # Proposed archetypes must still stay out of ordinary packets
        self.assertNotIn("Guardian", p)

    def test_f01_one_cloud_hearth_does_not_claim_hearth_interprets_hearth(self):
        p = I.packet(self.d, "hearth")
        self.assertIn("speaking for Ember (Hearth)", p)
        self.assertNotIn("interpreting through Hearth", p)
        self.assertNotIn("Ember has no speaker of its own", p)
        self.assertIn("from its rows", p)
        self.assertIn("Ember can confirm or correct", p)

    def test_f01_contrastive_profile_fences_nearest_siblings_from_same_rows(self):
        prof = I.contrastive_profile(self.d, "mend")
        self.assertTrue(len(prof["distinctive_terms"]) >= 4)
        self.assertTrue(len(prof["neighbors"]) >= 2)
        p = I.packet(self.d, "mend")
        self.assertIn("Distinctive craft terms", p)
        self.assertIn("Leave these neighboring homes' lead questions to them", p)
        # Isolated mode omits contrastive fences for clean A/B comparison
        p_iso = I.packet(self.d, "mend", mode="isolated")
        self.assertNotIn("Leave these neighboring homes' lead questions to them", p_iso)

    def test_f09_packet_rules_rows_loaded_and_checked(self):
        self.assertIn("packet_rules", self.d)
        self.assertTrue(len(self.d["packet_rules"]) >= 8)
        bad = edit(self.d, lambda d: d["packet_rules"].append(
            {"id": "contrast-neighbors", "kind": "contrast", "value": "not-a-number", "note": "bad"}))
        probs = I.check(bad)
        self.assertTrue(any("packet-rules" in f[1] or "contrast-neighbors" in f[1] for f in probs))


class C11RoutingAndFailClosed(unittest.TestCase):
    def setUp(self):
        self.d = V.load()

    def test_f02_unvoiced_addressed_by_home_id_and_the_green(self):
        for body, want in (
            ("To mend: does meaning survive after joining?", "mend"),
            ("@green: where do our voices differ?", "green"),
            ("The Green: summarize the minority view.", "green"),
            ("mend: check reversible transforms.", "mend"),
        ):
            jobs = V.due(self.d, [(T, "msg:cloud/1", body)], {}, NOW)
            self.assertIn((want, "addressed"), [(j["community"], j["duty"]) for j in jobs], body)

    def test_f03_unknown_or_traversal_home_fails_closed(self):
        for bad in ("ghost", "", "../escape", "mend/extra"):
            with self.assertRaises(ValueError, msg=bad):
                I.system_lines(self.d, bad, "Tansy", "here")
            with self.assertRaises(ValueError, msg=bad):
                I.label(self.d, bad, "Tansy")
            with self.assertRaises(ValueError, msg=bad):
                I.footer(self.d, bad)
            with self.assertRaises(ValueError, msg=bad):
                I.messages(self.d, {"community": bad, "duty": "addressed", "msgs": []}, {"model": "m"})
        injected = edit(self.d, lambda d: d["homes"].append(
            {"home": "../pwn", "home_name": "Pwn", "question": "Q?", "keeps": "K", "source": "s"}))
        with self.assertRaises(ValueError):
            I.require_home(injected, "../pwn")

    def test_f03_trial_handles_more_than_ten_homes_and_refuses_unsafe_home_id(self):
        big = edit(self.d, lambda d: d["homes"].extend([
            {"home": f"extra{i}", "home_name": f"Extra{i}", "question": f"Q{i}?", "keeps": f"K{i}", "source": "s"}
            for i in range(5)
        ]))
        with tempfile.TemporaryDirectory() as tmp:
            key = I.trial(big, tmp, seed=2)
            self.assertEqual(len(key), len(big["homes"]))
            self.assertEqual(sorted(key.values()), sorted(h["home"] for h in big["homes"]))
        unsafe = edit(self.d, lambda d: d["homes"].append(
            {"home": "../pwn", "home_name": "Pwn", "question": "Q?", "keeps": "K", "source": "s"}))
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                I.trial(unsafe, tmp, seed=1)

    def test_f04_long_interpreted_bus_post_preserves_attribution_footer(self):
        long_reply = "A" * 3200
        said = []
        jobs = [{"community": "mend", "duty": "addressed", "msgs": [(T, "msg:cloud/9", "To Patch: hi")], "where": "bus"}]
        V.run(self.d, jobs, {}, NOW, 128, None, lambda text, who, c: said.append((who, c, text)),
              lambda p, t: None, ask=lambda m, x: long_reply, log=lambda *_: None)
        self.assertEqual(len(said), 1)
        _who, _c, text = said[0]
        self.assertLessEqual(len(text), 3000)
        self.assertTrue(text.endswith(I.footer(self.d, "mend")))


class C11BlindingAndC15(unittest.TestCase):
    def setUp(self):
        self.d = V.load()

    def test_f05_blinding_strips_mojibake_curly_bold_plurals_the_green_own_view_and_cross_skins(self):
        samples = [
            ("hearth", "Keep handoffs clear [Ember\u00e2\u20ac\u2122s charter].\nHearth's own view: ask who depends on it."),
            ("mend", "Track context. Interpreted by Hearth from Patch\u2019s rows. Patch can confirm or correct this."),
            ("kite", "Check contrast. **Interpreted by Hearth from Skye's rows.** Skye can confirm or correct this."),
            ("mend", "Tansy (Hearth) for Patch: Patches and Choruses and Hearths must stay distinct."),
            ("green", "The Green's rubric says every voice is captioned."),
            ("orchard", "Test another hypothesis (clank!) and ask how many-many in the batch before locking in."),
        ]
        for home, raw in samples:
            got = H.blind(home, raw, self.d)
            leaks = I.audit_blind(self.d, [{"id": home, "text": got}])
            self.assertEqual(leaks, [], f"home={home} leaked={leaks} got={got!r}")
            self.assertNotIn("clank", got.lower())
            self.assertNotIn("many-many", got.lower())
            self.assertNotIn("the [name]", got.lower())
            self.assertNotIn("own view", got.lower())

    def test_f05_real_archived_h1_chatgpt_replies_zero_leaks(self):
        h1_path = os.path.join(MODS, "cloud-trials", "runs", "H1", "chatgpt", "replies", "chatgpt-homes-self.jsonl")
        if not os.path.isfile(h1_path):
            self.skipTest("archived H1 chatgpt replies not present")
        rep = H.T.read_replies(h1_path)
        items = [{"id": k, "text": H.blind(k.split(":")[0], v, self.d)} for k, v in sorted(rep.items())]
        leaks = I.audit_blind(self.d, items)
        self.assertEqual(leaks, [], f"found {len(leaks)} leaks, first 3: {leaks[:3]}")

    def test_f06_c15_catches_duplicate_home_name_bad_format_and_impossible_one_cloud_route(self):
        dup_name = edit(self.d, lambda d: d["homes"][1].update(home_name=d["homes"][0]["home_name"]))
        self.assertTrue(any("home_name" in f[2] or "twice" in f[2] for f in I.check(dup_name)))

        bad_fmt = edit(self.d, lambda d: next(r for r in d["interpreting"] if r["id"] == "for-not-as")
                       .update(text="Carry {home} voice"))
        self.assertTrue(any("for-not-as" in f[1] for f in I.check(bad_fmt)))

        bad_cloud_route = edit(self.d, lambda d: next(
            g for g in d["grid"] if g["home"] == "mend" and g["profile"] == "one-cloud"
        ).update(state="interpreted-seen", route="hearth", host="cloud", model="m", seen_at="2027-01-01", evidence="e"))
        self.assertTrue(any("mend/one-cloud" in f[1] for f in I.check(bad_cloud_route)))

        no_blind_setup = edit(self.d, lambda d: d.update(
            tellapart=[r for r in d["tellapart"] if r["id"] != "blind"]))
        self.assertTrue(any("tell-apart" in f[1] for f in I.check(no_blind_setup)))


class C11TellApartScorerAndEcho(unittest.TestCase):
    def setUp(self):
        self.d = V.load()
        self.homes = I.order(self.d)
        self.key = [{"letter": chr(65 + i), "home": h} for i, h in enumerate(self.homes)]

    def test_f07_score_trial_perfect_and_collapsed_and_near_miss(self):
        perfect = {r["letter"]: r["home"] for r in self.key}
        res = I.score_trial(self.d, self.key, perfect, perfect)
        self.assertTrue(res["bar_voice_pass"])
        self.assertTrue(res["bar_craft_pass"])
        self.assertEqual(res["voice_right"], 7)
        self.assertAlmostEqual(res["voice_kappa"], 1.0, places=4)
        self.assertFalse(res["voice_collapsed"])
        self.assertEqual(res["voice_confusions"], [])

        collapsed = {r["letter"]: "lantern" for r in self.key}
        res_c = I.score_trial(self.d, self.key, collapsed)
        self.assertFalse(res_c["bar_voice_pass"])
        self.assertTrue(res_c["voice_collapsed"])
        self.assertAlmostEqual(res_c["voice_kappa"], 0.0, places=4)

        near = dict(perfect)
        # Swap 4 letters so only 3/7 remain right (<5/7 bar)
        near["A"], near["B"] = near["B"], near["A"]
        near["C"], near["D"] = near["D"], near["C"]
        res_n = I.score_trial(self.d, self.key, near)
        self.assertFalse(res_n["bar_voice_pass"])
        self.assertEqual(res_n["voice_right"], 3)
        self.assertEqual(len(res_n["voice_confusions"]), 4)

    def test_f07_bar_echo_detects_anchor_collision_and_passes_distinct_ideas(self):
        echoing = {
            "hearth": "Turn the spare room into a quiet promise-keeping desk with a weekly check-in board.",
            "kite": "Turn the spare room into a quiet promise-keeping desk with a weekly check-in board.",
            "mend": "Use the room as a schema archive mapping reversible field translations across migrations.",
            "workshop": "Build a fuzz bench with tiny-reader scripts and mutation stress harnesses.",
            "orchard": "Run Friday exploration trees weighing three competing hypotheses with dated odds.",
            "lantern": "Keep a reconciliation counter with hashed raw downloads and dual-query verifiers.",
            "green": "Host a listening circle recording minority views and captioned weekly summaries.",
        }
        res_bad = I.score_trial(self.d, self.key, {r["letter"]: r["home"] for r in self.key}, replies=echoing)
        self.assertFalse(res_bad["bar_echo_pass"])
        self.assertTrue(any({"hearth", "kite"} == {a, b} for a, b, _ in res_bad["echo_pairs"]))

        distinct = dict(echoing)
        distinct["kite"] = "Mount an isometric critique wall with squint-test mockups, palette swatches, and tactile hover demos."
        res_ok = I.score_trial(self.d, self.key, {r["letter"]: r["home"] for r in self.key}, replies=distinct)
        self.assertTrue(res_ok["bar_echo_pass"])
        self.assertEqual(res_ok["echo_pairs"], [])
        self.assertEqual(res_ok["echo_problems"], [])
        self.assertTrue(res_ok["key_valid"])
        self.assertEqual(res_ok["key_problems"], [])

    def test_f07_repeated_two_home_key_cannot_pass_voice_or_craft(self):
        # Codex HOLD #1: repeated 2-home key at 6/6 or 7/7 must fail voice and craft bars
        for n in (6, 7):
            rep_key = [{"letter": chr(65 + i), "home": ("hearth" if i % 2 == 0 else "kite")} for i in range(n)]
            picks = {r["letter"]: r["home"] for r in rep_key}
            res = I.score_trial(self.d, rep_key, picks, picks)
            self.assertFalse(res["bar_voice_pass"], f"n={n}")
            self.assertFalse(res["bar_craft_pass"], f"n={n}")
            self.assertFalse(res["key_valid"], f"n={n}")
            self.assertTrue(any("missing homes" in p for p in res["key_problems"]), res["key_problems"])

    def test_f07_unbalanced_duplicate_id_unknown_and_balanced_multiprompt_keys(self):
        # Empty key fails closed
        res_empty = I.score_trial(self.d, [], {}, {})
        self.assertFalse(res_empty["key_valid"])
        self.assertFalse(res_empty["bar_voice_pass"])
        self.assertFalse(res_empty["bar_craft_pass"])

        # Skewed key (all 7 homes present, but hearth repeated 6x so 6/12 would beat raw >=5)
        skewed = [{"letter": f"k{i}", "home": "hearth"} for i in range(6)] + [
            {"letter": f"o{i}", "home": h} for i, h in enumerate(self.homes) if h != "hearth"
        ]
        skew_picks = {r["letter"]: (r["home"] if r["home"] == "hearth" else "kite") for r in skewed}
        res_skew = I.score_trial(self.d, skewed, skew_picks, skew_picks)
        self.assertFalse(res_skew["key_valid"])
        self.assertTrue(any("unbalanced" in p for p in res_skew["key_problems"]), res_skew["key_problems"])
        self.assertFalse(res_skew["bar_voice_pass"])
        self.assertFalse(res_skew["bar_craft_pass"])

        # Duplicate item id in a 7-home key fails closed
        dup_id = [{"letter": "A" if i < 2 else chr(65 + i), "home": h} for i, h in enumerate(self.homes)]
        res_dup = I.score_trial(self.d, dup_id, {r["letter"]: r["home"] for r in dup_id})
        self.assertFalse(res_dup["key_valid"])
        self.assertTrue(any("duplicate" in p for p in res_dup["key_problems"]), res_dup["key_problems"])
        self.assertFalse(res_dup["bar_voice_pass"])

        # Unknown home in key fails closed
        unk_key = list(self.key) + [{"letter": "Z", "home": "ghost"}]
        res_unk = I.score_trial(self.d, unk_key, {r["letter"]: r["home"] for r in unk_key})
        self.assertFalse(res_unk["key_valid"])
        self.assertTrue(any("unknown home" in p for p in res_unk["key_problems"]), res_unk["key_problems"])
        self.assertFalse(res_unk["bar_voice_pass"])

        # Balanced multi-prompt key (2 per home = 14 items) scales the 5/7 bar to 10/14
        multi = [{"id": f"p1_{h}", "home": h} for h in self.homes] + [
            {"id": f"p2_{h}", "home": h} for h in self.homes
        ]
        # 9/14 (< 10/14) must fail even though 9 >= 5
        picks_9 = {r["id"]: r["home"] for r in multi}
        for bad_id in ("p1_hearth", "p1_kite", "p1_mend", "p1_workshop", "p1_orchard"):
            picks_9[bad_id] = "green"
        res_m9 = I.score_trial(self.d, multi, picks_9)
        self.assertTrue(res_m9["key_valid"])
        self.assertEqual(res_m9["items_per_home"], 2)
        self.assertEqual(res_m9["voice_right"], 9)
        self.assertFalse(res_m9["bar_voice_pass"])

        # 10/14 (>= 10/14) passes
        picks_10 = dict(picks_9)
        picks_10["p1_hearth"] = "hearth"
        res_m10 = I.score_trial(self.d, multi, picks_10)
        self.assertTrue(res_m10["key_valid"])
        self.assertEqual(res_m10["voice_right"], 10)
        self.assertTrue(res_m10["bar_voice_pass"])

    def test_f07_empty_footer_only_and_stub_replies_fail_bar_echo(self):
        # Codex HOLD #2: empty, whitespace, footer-only, None, or stub replies must fail bar-echo
        perfect = {r["letter"]: r["home"] for r in self.key}
        for label, bad_replies in (
            ("all_empty", {h: "" for h in self.homes}),
            ("all_whitespace", {h: "   \n\t  " for h in self.homes}),
            ("all_none", {h: None for h in self.homes}),
            ("footer_only", {h: I.footer(self.d, h) for h in self.homes}),
            ("home_name_only", {h: (I.home_row(self.d, h)["home_name"] + " says yes.") for h in self.homes}),
            ("one_word_stub", {h: "Agreed." for h in self.homes}),
        ):
            res = I.score_trial(self.d, self.key, perfect, perfect, replies=bad_replies)
            self.assertFalse(res["bar_echo_pass"], f"{label} unexpectedly passed: {res}")
            self.assertTrue(len(res["echo_problems"]) >= len(self.homes), f"{label}: {res['echo_problems']}")
        # Direct echo_pairs on empty replies must not report 0.0 distinctness
        self.assertTrue(len(I.echo_pairs(self.d, {h: "" for h in self.homes})) > 0)

        # Even a single empty reply among 6 distinct replies must fail bar-echo
        one_empty = {
            "hearth": "Turn the spare room into a quiet promise-keeping desk with a weekly check-in board.",
            "kite": "Mount an isometric critique wall with squint-test mockups, palette swatches, and tactile hover demos.",
            "mend": "Use the room as a schema archive mapping reversible field translations across migrations.",
            "workshop": "Build a fuzz bench with tiny-reader scripts and mutation stress harnesses.",
            "orchard": "Run Friday exploration trees weighing three competing hypotheses with dated odds.",
            "lantern": "Keep a reconciliation counter with hashed raw downloads and dual-query verifiers.",
            "green": "",
        }
        res_one = I.score_trial(self.d, self.key, perfect, replies=one_empty)
        self.assertFalse(res_one["bar_echo_pass"])
        self.assertTrue(any("green" in p for p in res_one["echo_problems"]), res_one["echo_problems"])

    def test_f07_partial_unknown_or_invalid_key_replies_fail_bar_echo(self):
        perfect = {r["letter"]: r["home"] for r in self.key}
        distinct = {
            "hearth": "Turn the spare room into a quiet promise-keeping desk with a weekly check-in board.",
            "kite": "Mount an isometric critique wall with squint-test mockups, palette swatches, and tactile hover demos.",
            "mend": "Use the room as a schema archive mapping reversible field translations across migrations.",
            "workshop": "Build a fuzz bench with tiny-reader scripts and mutation stress harnesses.",
            "orchard": "Run Friday exploration trees weighing three competing hypotheses with dated odds.",
            "lantern": "Keep a reconciliation counter with hashed raw downloads and dual-query verifiers.",
            "green": "Host a listening circle recording minority views and captioned weekly summaries.",
        }
        # Empty dict or partial replies missing homes fail bar-echo
        res_none = I.score_trial(self.d, self.key, perfect, replies={})
        self.assertFalse(res_none["bar_echo_pass"])
        self.assertTrue(any("missing homes" in p for p in res_none["echo_problems"]))

        partial = {"hearth": distinct["hearth"], "kite": distinct["kite"]}
        res_part = I.score_trial(self.d, self.key, perfect, replies=partial)
        self.assertFalse(res_part["bar_echo_pass"])
        self.assertTrue(any("missing homes" in p for p in res_part["echo_problems"]))

        # Unknown home key in replies fails bar-echo
        with_unknown = dict(distinct, ghost="Build an unrelated phantom cabinet with extra drawers and brass locks.")
        res_unk = I.score_trial(self.d, self.key, perfect, replies=with_unknown)
        self.assertFalse(res_unk["bar_echo_pass"])
        self.assertTrue(any("unknown homes" in p for p in res_unk["echo_problems"]))

        # Invalid repeated 2-home key cannot pass bar-echo even with 7 valid replies
        rep_key = [{"letter": chr(65 + i), "home": ("hearth" if i % 2 == 0 else "kite")} for i in range(6)]
        res_badkey = I.score_trial(self.d, rep_key, {r["letter"]: r["home"] for r in rep_key}, replies=distinct)
        self.assertFalse(res_badkey["bar_echo_pass"])

    def test_f09_packet_rules_bar_bounds_and_fail_closed_min_tokens(self):
        for rid, bad_val in (
            ("bar-echo-min-tokens", "0"),
            ("bar-voice-min", "0"),
            ("bar-voice-min", "99"),
            ("bar-craft-min", "0"),
            ("bar-craft-min", "99"),
        ):
            bad = edit(self.d, lambda d, r=rid, v=bad_val: next(
                x for x in d["packet_rules"] if x["id"] == r
            ).update(value=v))
            probs = I.check(bad)
            self.assertTrue(any(rid in f[1] for f in probs), f"{rid}={bad_val}: {probs}")
        # Even with a zeroed in-memory override, echo_problems clamps min_tokens >= 1 and rejects empty replies
        zeroed = edit(self.d, lambda d: next(
            x for x in d["packet_rules"] if x["id"] == "bar-echo-min-tokens"
        ).update(value="0"))
        self.assertTrue(len(I.echo_problems(zeroed, {h: "" for h in self.homes})) >= len(self.homes))


if __name__ == "__main__":
    unittest.main()
