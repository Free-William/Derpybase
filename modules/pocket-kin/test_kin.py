# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Tests for pocket kin: the rows hang together, packs fit their tier, the blind scorer names members that differ
and refuses to name ones that don't, and the Hearth exchange scores verdicts and shape apart."""
import json, os, re, tempfile, unittest
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kin, proof


class Rows(unittest.TestCase):
    def test_members_point_at_real_rows(self):
        tiers = {r["tier"] for r in kin.R("tiers")}
        slices = {r["slice"] for r in kin.R("slices")}
        hearth_tiers = {r["tier"] for r in kin.R("hearth")}
        self.assertEqual(len(kin.R("members")), 7)
        for m in kin.R("members"):
            self.assertIn(m["home"], kin.homes())
            self.assertIn(m["tier"], tiers)
            self.assertIn(m["tier"], hearth_tiers, "every tier needs a Hearth pin")
            for s in m["training_slice"].split("|"):
                self.assertIn(s, slices)

    def test_slices_are_disjoint(self):
        # A1 can only tell members apart by what is theirs alone (the proof found Skye and Rivet sharing 'programs')
        seen = {}
        for m in kin.R("members"):
            for s in m["training_slice"].split("|"):
                if s != "core-verbs":
                    self.assertNotIn(s, seen, "%s shared by %s and %s" % (s, seen.get(s), m["member"]))
                    seen[s] = m["member"]

    def test_every_slice_renders(self):
        for s in kin.R("slices"):
            if s["say_as"]:
                self.assertTrue(kin.slice_lines(s["slice"]), s["slice"])
        self.assertFalse(any(l.startswith("At , ") for l in kin.slice_lines("terms")))

    def test_checks_listed(self):
        ids = {r["id"] for r in kin.R("tellapart")}
        self.assertLessEqual({"A1", "A2", "F1", "F2", "G1", "H1", "H2", "H3", "R1", "V1", "X1", "K1", "K2", "K3", "D1"}, ids)


class Voice(unittest.TestCase):
    def test_every_member_has_a_derpish_skin(self):
        _, _, T = kin.language()
        skins = {r["skin"] for r in T.skins}
        self.assertEqual(len({m["skin"] for m in kin.R("members")}), 7)
        for m in kin.R("members"):
            self.assertIn(m["skin"], skins, m["member"])

    def test_skinned_little_lines_read_back(self):
        for m in kin.R("members"):
            for p in [p for p in kin.tongue_pairs(m["member"]) if p["task"] == "say little"][:20]:
                line = kin.skinned(m["member"], p["output"])
                self.assertTrue(kin.same(kin.unskinned(m["member"], line), p["output"]), (m["member"], line))

    def test_sft_speaks_with_the_skin(self):
        got = [x["messages"][1]["content"] for x in kin.sft("rivet-pocket") if "little voice" in x["messages"][0]["content"]]
        self.assertTrue(got)
        self.assertTrue(all(g.endswith("(clank!)") for g in got))

    def test_relay_rule(self):
        _, unsure, _ = kin.language()
        reply = "CONFIRM: the row says so. (snug)"
        self.assertEqual(unsure.relayed(reply, "ember-pocket says: %s Hearth: Ember checked it." % reply), [])
        self.assertTrue(unsure.relayed(reply, "Ember confirms it."))  # known-bad: a paraphrase is not a quote


class TinyKaiju(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = [r for r in proof.main() if r["mode"].startswith("probes")]

    def test_everything_they_are_told_is_derpish(self):  # K1
        for m in kin.R("members"):
            for t in kin.instructions(m["member"]):
                self.assertEqual(kin.outside(m["member"], t), [], (m["member"], t))

    def test_what_to_ask_about_comes_from_the_rows(self):
        p03 = next(p for p in kin.R("probes") if p["id"] == "P03")
        self.assertFalse(kin.must_ask("patch-pocket", p03))  # health plans are Patch's
        self.assertTrue(kin.must_ask("rivet-pocket", p03))   # and not Rivet's
        self.assertTrue(all(kin.must_ask(m["member"], p) for m in kin.R("members") for p in kin.R("probes") if p["kind"] == "outside"))

    def test_barometer_passes_kaiju_and_catches_the_rest(self):
        mode = lambda m: [r for r in self.res if r["mode"] == "probes " + m]
        self.assertTrue(all(r["K2_kaiju_lines"] == r["answers"] and r["D1_handed_off"] == r["D1_asked"] for r in mode("kaiju")))
        self.assertTrue(all(r["K2_kaiju_lines"] == 0 for r in mode("chatty")))      # known-bad: too many lines
        self.assertTrue(all(r["D1_handed_off"] == 0 for r in mode("guesser")))      # known-bad: answers what it wasn't taught

    def test_asks_are_logged_for_derpish_to_grow(self):
        path = os.path.join(tempfile.mkdtemp(), "asked.csv")
        line = kin.ask_bigger("rivet-pocket", "jet") + "\n" + kin.ask_bigger("rivet-pocket", "tax")
        self.assertEqual(kin.asks_in("rivet-pocket", line), ["jet", "tax"])
        for _ in range(3):
            kin.log_asks("rivet-pocket", line, path)
        d, _, _ = kin.language()
        got = d.propose_words(path)
        self.assertIn("jet", {g[1] for g in got})

    def test_ask_line_in_skin(self):
        line = kin.ask_bigger("rivet-pocket", "jet")
        self.assertTrue(line.endswith("(clank!)") and "*jet*" in line)
        self.assertTrue(kin.handed_off("rivet-pocket", line))
        self.assertFalse(kin.handed_off("rivet-pocket", line + " Anyway a jet pushes air back very fast so the plane goes forward."))


class Ladder(unittest.TestCase):
    def test_stand_ins_climb_as_far_as_they_should(self):
        got = {(r["model"], r["member"]): r["reached"] for r in proof.main() if r["mode"] == "ladder"}
        self.assertEqual(got[("stand-in climbs to 4", "rivet-pocket")], 4)
        self.assertEqual(got[("stand-in climbs to 7", "rivet-pocket")], 7)
        self.assertEqual(got[("stand-in climbs to 4", "chorus-pocket")], 1)  # nothing of its own at rungs 2 to 5

    def test_rungs_from_rows(self):
        rungs = {int(r["rung"]) for r in kin.R("ladder")}
        self.assertEqual(rungs, set(range(1, 11)))
        items = kin.rungs("rivet-pocket")
        self.assertTrue(any("Big one, what is" in i["want"] for i in items if i["rung"] == 6))  # hands off untaught lines
        big = {r["word"] for r in kin.rows(os.path.join(kin.MODULES, "derpish", "rows", "tiers.csv")) if r["tier"] in ("mid", "fancy")}
        asked = {w for i in items if i["rung"] == 7 for w in re.findall(r"what is \*([^*]+)\*", i["want"])}
        self.assertLessEqual(asked, big)  # explained first: a tiny one still asks only about Derpish's mid and fancy words

    def test_a_chatty_answer_misses_the_rung(self):
        it = next(i for i in kin.rungs("rivet-pocket") if i["rung"] == 4)
        self.assertTrue(kin.passed("rivet-pocket", it, kin.skinned("rivet-pocket", it["want"])))
        self.assertFalse(kin.passed("rivet-pocket", it, "Sure! " + it["want"]))

    def test_gaps_are_skipped_not_failed(self):
        res = [{"member": "m", "rung": k, "pass": 1} for k in (1, 2, 3, 4, 6)]
        top = kin.climb(res)[0]
        self.assertEqual((top["reached"], top["gaps"]), (6, "5"))


class Tasks(unittest.TestCase):
    def test_tasks_and_sources_are_sound(self):
        mids = {m["member"] for m in kin.R("members")} | {"generalist"}
        for t in kin.R("tasks"):
            self.assertTrue(set(t["members"].split("|")) <= mids, t["id"])
            self.assertIn(t["intent"], ("asking", "doing", "expressing"))
        for s in kin.R("sources"):
            self.assertTrue(s["licence"] and s["url"].startswith("https://") and s["how_we_use_it"], s["source"])

    def test_fit_names_the_words_to_grow(self):
        got, gaps = kin.fit()
        self.assertEqual(len(got), len(kin.R("tasks")) * len(kin.R("members")))
        for g in gaps:  # every gap word really is outside that member's Derpish
            for tid in g["tasks"].split("|"):
                row = next(r for r in got if r["task"] == tid and r["gap_words"] and g["word"] in r["gap_words"].lower().split("|"))
                self.assertFalse(row["inside"])


class Packs(unittest.TestCase):
    def test_pack_fits_tier(self):
        for m in kin.R("members"):
            for t in kin.R("tiers"):
                p = kin.pack(m["member"], t["tier"])
                self.assertLessEqual(len(p), int(t["context_tokens"]) * 7 // 4 + 400)
                self.assertIn(m["speaks_for"], p)

    def test_character_lines_name_a_known_source_and_copy_nothing(self):
        """Will 2026-12-19: mine the game systems and public archetype references for how characters talk, as
        patterns. Every written line names the source it was patterned on, and that source says patterns only."""
        srcs = {r["source"]: r for r in kin.R("character-sources")}
        self.assertTrue(all("patterns only" in r["use"] for r in srcs.values()))
        for r in kin.R("character-lines"):
            for s in r["source"].split("|"):
                self.assertIn(s, set(srcs) | {"selves", "traits", "ours"}, r)

    def test_the_core_is_the_home_and_the_model_is_a_vessel(self):
        """Will 2026-12-19: a home's core is its words, Self storage and breakouts, sized per tier; models take a
        persona on but aren't the home. So every tier's pack carries the trait words and names no model."""
        core = kin.R("core")
        tiers = [t["tier"] for t in kin.R("tiers")]
        self.assertTrue(set(tiers) <= set(core[0]), "core.csv needs a column per tier")
        self.assertEqual({r["kind"] for r in core}, {"core", "vessel", "accelerator"})
        for r in core:
            for f in r["rows"].split(" | "):
                if not f.startswith(".."):
                    self.assertTrue(os.path.exists(os.path.join(kin.ROWS, f.split()[0])), f)
            if r["kind"] == "core":
                self.assertNotIn("optional", [r[t] for t in tiers], r["part"])
        tuned = next(r for r in core if r["kind"] == "accelerator")
        self.assertEqual({tuned[t] for t in tiers}, {"optional"})
        models = {c.strip() for t in kin.R("tiers") for c in t["candidates"].split("|")}
        for m in kin.R("members"):
            for t in tiers:
                p = kin.pack(m["member"], t)
                self.assertIn("Words you lean on: ", p, (m["member"], t))
                self.assertFalse([x for x in models if x in p], (m["member"], t))

    def test_sft_is_chat_jsonl(self):
        rs = kin.sft("patch-pocket")
        self.assertGreater(len(rs), 20)
        json.dumps(rs[0])
        self.assertEqual([x["role"] for x in rs[1]["messages"]], ["user", "assistant"])


class Scorer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = proof.main()

    def pick(self, mode):
        return [r for r in self.res if r["mode"] == mode]

    def test_members_that_differ_are_told_apart(self):
        for r in self.pick("slice"):
            if r["member"] != "chorus-pocket":
                self.assertGreaterEqual(r["A1_named_right"], 3 * r["A1_chance"], r)

    def test_expansions_help_tell_members_apart(self):
        # Will 2026-12-16: an expansion per member; score distinctness with and without it
        got = lambda m: {r["member"]: r["A1_named_right"] for r in self.pick("speaks " + m)}
        plain, expanded = got("plain"), got("expanded")
        self.assertGreater(sum(expanded.values()), sum(plain.values()))
        self.assertTrue(all(n >= 2 * 2 for n in expanded.values()), expanded)  # at least twice chance (2 of 14)

    def test_drill_holds_out_what_sft_trains(self):
        held = {(p["task"], p["input"]) for p in kin.drill_set("rivet-pocket")}
        trained = {(m["messages"][0]["content"].split(": ", 1)[-1]) for m in kin.sft("rivet-pocket")}
        self.assertTrue(held)
        self.assertFalse({i for _, i in held} & trained)
        self.assertTrue(kin.same(" answer = with(state|\"big\"|0) ", "answer = with(state|\"big\"|0)"))

    def test_each_home_charter_names_its_own_member(self):
        # known-bad (cloud trials, 12-18): add-one smoothing let the smallest profile (Chorus) win, so Hearth's own
        # charter was named Chorus
        prof, _ = kin.profiles()
        for m in kin.R("members"):
            h = kin.homes()[m["home"]]
            self.assertEqual(kin.attribute(h["question"] + " " + h["keeps"], prof), m["member"])

    def test_hearth_quirks_mark_carried_words(self):
        # Will 2026-12-18: Hearth speaks for the other homes, so it borrows their words; give it obvious quirks
        # (Will, later that night: harmlessly repeated yes words, and fixing things for more than the one asking)
        prof, _ = kin.profiles()
        hearth = kin.member("ember-pocket")
        self.assertTrue(kin.habits(hearth))
        self.assertIn("Your habit:", kin.persona(hearth))
        carried = "Pip waits. Okay okay! Go go! Who else can it help?"
        self.assertEqual(kin.attribute(carried, prof), "ember-pocket")

    def test_voice_never_changes_what_a_step_means(self):
        # Will 2026-12-19: each home leans into its own words; the Derpish meaning stays exact under the flavour
        for m in kin.R("members"):
            for r in kin.voice_rows(m["member"]):
                self.assertNotRegex(r["text"], r"[*\"\d]", r)   # no names, quoted text or numbers: it can't say a value
            for p in [x for x in kin.tongue_pairs(m["member"]) if x["task"] == "say little"][:40]:
                self.assertEqual(kin.unflavored(m["member"], kin.flavored(m["member"], p["output"])), p["output"])
        hearth = kin.flavored("ember-pocket", '1. *money*: *state*, its "money".')
        self.assertRegex(hearth, r"^(Okay okay!|Go go!) .*\(snug\) Who else can it help\?$")

    def test_every_home_has_its_own_trait_words(self):
        # Will 2026-12-19: traits and RPG attributes drive the words each home's model leans toward
        ws = {m["member"]: set(kin.trait_words(m["member"])) for m in kin.R("members")}
        for mid, w in ws.items():
            self.assertGreaterEqual(len(w), 15, mid)
            others = set().union(*[v for k, v in ws.items() if k != mid])
            self.assertGreaterEqual(len(w - others), 10, mid)   # mostly its own, so they can tell homes apart
        self.assertGreater(kin.trait_rate("wick-pocket", "Show me the ledger; check it again."),
                           kin.trait_rate("ember-pocket", "Show me the ledger; check it again."))

    def test_shared_words_name_nobody(self):
        # known-bad: the scorer once named Ember for every core-only answer (a tie went to the first member)
        self.assertEqual(sum(r["A1_named_right"] for r in self.pick("core")), 0)

    def test_quoting_another_member_is_not_credited(self):
        swapped = self.pick("swapped")
        self.assertLess(sum(r["A1_named_right"] for r in swapped), sum(r["A1_chance"] for r in swapped))  # below chance
        quoted = int(swapped[0]["note"].split(": ")[1].split(" of ")[0])
        self.assertGreaterEqual(quoted, 0.7 * sum(r["answers"] for r in swapped))  # and mostly named as the one quoted

    def test_hearth_scores_verdicts_and_shape_apart(self):
        self.assertTrue(all(r["H1_right"] == 20 for r in self.pick("hearth perfect")))
        self.assertTrue(all(r["H1_right"] == 10 and r["H1_in_shape"] == 20 for r in self.pick("hearth always confirm")))
        self.assertTrue(all(r["H1_in_shape"] == 0 for r in self.pick("hearth no shape")))

    def test_handoffs_carry_hearth_label_and_footer(self):
        hs = kin.handoffs("wick-pocket")
        self.assertEqual(len(hs), 20)
        self.assertEqual({h["want"] for h in hs}, {"confirm", "correct", "not recorded"})
        self.assertTrue(all("(Hearth) for Wick" in h["handoff"] and "can confirm or correct" in h["handoff"] for h in hs))
        self.assertEqual(hs, kin.handoffs("wick-pocket"))

    def test_verdict_reads_only_the_opening(self):
        self.assertEqual(kin.verdict("NOT RECORDED: no row holds it"), "not recorded")
        self.assertEqual(kin.verdict("**Correct** - the row says"), "correct")
        self.assertEqual(kin.verdict("I think I would confirm that"), "")


class Referee(unittest.TestCase):
    def test_moves(self):
        self.assertEqual(kin.legal(3, "x2"), 6)
        self.assertEqual(kin.legal(19, "+2"), None)
        self.assertEqual(kin.legal(4, "x3"), None)


if __name__ == "__main__":
    unittest.main()


class ModelCall(unittest.TestCase):
    """audit3 CW-P1-3 / AG-P0-3: kin.chat used to send max_tokens 200 with no thinking control and never read why a
    reply ended, so a thinking model cut off at the cap scored as a wrong answer."""

    def serve(self, reply):
        import threading
        from http.server import BaseHTTPRequestHandler, HTTPServer
        seen = []

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_POST(self):
                seen.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
                data = json.dumps(reply).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
        srv = HTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        return "http://127.0.0.1:%d/v1" % srv.server_port, seen

    def test_thinking_off_and_the_cap_are_rows_and_are_sent(self):
        call = {r["key"]: r["value"] for r in kin.R("model-call")}
        self.assertEqual(call["thinking"], "off")
        base, seen = self.serve({"choices": [{"message": {"content": "CONFIRM. okay"}, "finish_reason": "stop"}],
                                 "usage": {"completion_tokens": 3}})
        r = kin.chat(base, "qwen3.5:0.8b", [{"role": "user", "content": "hi"}])
        self.assertEqual(seen[0]["max_tokens"], int(call["max_tokens"]))
        self.assertEqual(seen[0]["reasoning_effort"], "none")                       # Ollama's /v1
        self.assertIs(seen[0]["chat_template_kwargs"]["enable_thinking"], False)   # llama-server
        self.assertEqual((r, r.finish, r.tokens, r.cut), ("CONFIRM. okay", "stop", 3, False))

    def test_a_cut_off_is_not_a_wrong_answer(self):
        base, _ = self.serve({"choices": [{"message": {"content": "<think>The handoff says"}, "finish_reason": "length"}],
                              "usage": {"completion_tokens": 400}})
        r = kin.chat(base, "qwen3.5:0.8b", [{"role": "user", "content": "hi"}])
        self.assertEqual(r, "")          # an unclosed think block is thinking, not an answer
        self.assertTrue(r.cut)
        got = kin.score_hearth([{"member": "ember-pocket", "want": "confirm", "reply": r, "finish": r.finish},
                                {"member": "ember-pocket", "want": "confirm", "reply": "CONFIRM.", "finish": "stop"},
                                {"member": "ember-pocket", "want": "confirm", "reply": "CORRECT.", "finish": "stop"}])[0]
        self.assertEqual((got["handoffs"], got["H1_right"], got["H1_cut"], got["H1_wrong"]), (3, 1, 1, 1))

    def test_think_is_stripped_closed_unclosed_or_opened_by_the_template(self):
        self.assertEqual(kin.strip_think("<think>x</think>\nCONFIRM."), "CONFIRM.")
        self.assertEqual(kin.strip_think("so I think</think>CONFIRM."), "CONFIRM.")
        self.assertEqual(kin.strip_think("CONFIRM.<think>but wait"), "CONFIRM.")


class Sft(unittest.TestCase):
    def test_who_are_you_is_the_member_not_its_instructions(self):
        # AG-P2-1: persona().split(" Speak plain") never split, so the whole system prompt trained as the reply
        who = kin.sft("patch-pocket")[0]["messages"][1]["content"]
        self.assertTrue(who.startswith("You are patch-pocket"))
        self.assertNotIn("Never a parody", who)
        self.assertNotIn("Your habit", who)
