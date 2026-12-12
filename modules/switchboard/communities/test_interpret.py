# SPDX-License-Identifier: Apache-2.0
"""Tests for Hearth interpreting (interpret.py, rows/homes.csv, profiles.csv, interpreting.csv, voice-grid.csv).
Run from anywhere: python modules/switchboard/communities/test_interpret.py"""
import copy
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import interpret as I  # noqa: E402
import voices as V  # noqa: E402

D = V.load()
NOW = 1_765_200_000
T = "2025-12-08T13:00:00Z"


def rules(d):
    return {f[0] + " " + f[1] for f in I.check(d)}


def edit(fn):
    d = copy.deepcopy(D)
    fn(d)
    return d


def msg(i, body, when=T):
    return (when, "msg:cloud/%d" % i, body)


def post(d, jobs, ram=128, installed=None):
    said, files = [], {}
    V.run(d, jobs, {}, NOW, ram, installed, lambda t, w, c: said.append((w, c, t)),
          lambda p, t: files.__setitem__(p, t), ask=lambda m, x: "Its charter asks a fair question; nothing more is recorded.",
          log=lambda *_: None)
    return said, files


class Rows(unittest.TestCase):
    def test_rows_pass(self):
        self.assertEqual(I.check(D), [])

    def test_seven_homes_two_without_a_speaker(self):
        self.assertEqual(len(I.order(D)), 7)
        self.assertEqual({h["home"] for h in I.unvoiced(D)}, {"mend", "green"})

    def test_designs_for_exactly_one_cloud_agent(self):
        self.assertIn("C15 profiles", rules(edit(lambda d: d.update(
            profiles=[p for p in d["profiles"] if p["profile"] != "one-cloud"],
            grid=[g for g in d["grid"] if g["profile"] != "one-cloud"]))))

    def test_every_home_on_every_profile(self):
        self.assertIn("C15 green/small-cpu", rules(edit(lambda d: d.update(
            grid=[g for g in d["grid"] if (g["home"], g["profile"]) != ("green", "small-cpu")]))))

    def test_a_seen_cell_carries_its_receipt(self):
        def f(d):
            c = next(g for g in d["grid"] if g["home"] == "mend" and g["profile"] == "big")
            c.update(state="interpreted-seen", route="hearth")
        self.assertIn("C15 mend/big", rules(edit(f)))

    def test_hearth_never_interprets_itself(self):
        def f(d):
            c = next(g for g in d["grid"] if g["home"] == "hearth" and g["profile"] == "small-cpu")
            c.update(state="interpreted-seen", route="hearth", host="x", model="m", seen_at="t", evidence="e")
        self.assertIn("C15 hearth/small-cpu", rules(edit(f)))

    def test_the_rules_an_interpreter_always_gets(self):
        for need in I.NEEDED_RULES:
            self.assertIn("C15 " + need, rules(edit(lambda d: d.update(
                interpreting=[r for r in d["interpreting"] if r["id"] != need]))))

    def test_the_label_names_hearth(self):
        self.assertIn("C15 label", rules(edit(lambda d: [r.update(text="{voice} for {home_name}")
                                                         for r in d["interpreting"] if r["id"] == "label"])))

    def test_never_writes_another_homes_news(self):
        self.assertIn("C15 status", rules(edit(lambda d: d["interpreting"].append(
            {"id": "status", "kind": "duty", "text": "daily-status"}))))


class Speaking(unittest.TestCase):
    def test_hearth_answers_for_patch_labelled_and_grounded(self):
        jobs = V.due(D, [msg(1, "To Patch: does the date column keep its meaning after the merge?")], {}, NOW)
        self.assertIn(("mend", "addressed"), [(j["community"], j["duty"]) for j in jobs])
        said, _ = post(D, [j for j in jobs if j["community"] == "mend"])
        who, home, text = said[0]
        self.assertEqual((who, home), ("Tansy (Hearth) for Patch", "mend"))
        self.assertIn("Patch can confirm or correct", text)

    def test_the_prompt_is_patchs_rows_and_the_rules(self):
        j = {"community": "mend", "duty": "addressed", "msgs": [msg(1, "Patch, hello")]}
        sysm = I.messages(D, j, {"model": "llama3.3:70b"})[0]["content"]
        self.assertIn("Does meaning survive the journey?", sysm)
        self.assertIn("charter only", sysm)
        self.assertIn("Never invent what Patch", sysm)

    def test_a_home_with_no_model_here_falls_back_to_hearth(self):
        j = {"community": "kite", "duty": "addressed", "msgs": [msg(1, "To Skye: hi")], "where": "bus"}
        said, _ = post(D, [j], ram=32, installed={"mistral-small:24b"})
        self.assertEqual(said[0][0], "Tansy (Hearth) for Skye")

    def test_but_never_writes_its_daily_status(self):
        j = {"community": "kite", "duty": "daily-status", "msgs": [], "where": "status", "context": []}
        said, files = post(D, [dict(j)], ram=32, installed={"mistral-small:24b"})
        self.assertEqual((said, files), ([], {}))

    def test_an_interpreter_is_a_voice_so_no_voice_answers_it(self):
        jobs = V.due(D, [msg(1, "Tansy (Hearth) for Patch on derpy: To Ember: Patch's rows say ...")], {}, NOW)
        self.assertEqual(jobs and [j for j in jobs if j["duty"] == "addressed"], [])

    def test_direct_and_listening_prompts_use_their_own_rules(self):
        silence = next(r["rule"] for r in D["rules"] if r["id"] == "nothing")
        for model in ("gemma3:4b", "gemma3:12b", "llama3.3:70b"):
            for build, home in ((V.messages, "hearth"), (I.messages, "mend")):
                job = {"community": home, "duty": "addressed", "msgs": []}
                direct = build(D, job, {"model": model})[0]["content"]
                self.assertNotIn(silence, direct)
                self.assertIn("explicitly pass", direct)
                self.assertIn("your own suggestion", direct)
                job["duty"] = "stuck-cheer"
                self.assertIn(silence, build(D, job, {"model": model})[0]["content"])
        for home in I.order(D):
            self.assertNotIn(silence, I.packet(D, home))
            self.assertIn("explicitly pass", I.packet(D, home))

    def test_the_cloud_packet_is_model_neutral(self):
        p = I.packet(D, "green")
        self.assertIn("Sign as Your cloud agent (Hearth) for Chorus", p)
        self.assertIn("Chorus can confirm or correct", p)
        self.assertNotIn("local model", p)


class TellApart(unittest.TestCase):
    def test_one_model_for_all_seven(self):
        self.assertIn("C15 tell-apart", rules(edit(lambda d: d.update(
            tellapart=[r for r in d["tellapart"] if r["kind"] != "setup"]))))
        self.assertIn("C15 tell-apart", rules(edit(lambda d: d.update(
            tellapart=[r for r in d["tellapart"] if r["kind"] != "bar"]))))

    def test_trial_kit_keeps_the_key_apart(self):
        import tempfile
        with tempfile.TemporaryDirectory() as t:
            key = I.trial(D, t, seed=1)
            self.assertEqual(sorted(key.values()), sorted(I.order(D)))
            sheet = open(os.path.join(t, "blind-sheet.md"), encoding="utf-8").read()
            for h in I.order(D):
                self.assertNotIn("packet-" + h, sheet)
                self.assertIn("The village has one spare room", open(os.path.join(t, "packet-%s.md" % h),
                                                                      encoding="utf-8").read())


class Archetypes(unittest.TestCase):
    def test_coach_offers_distinct_starting_archetypes(self):
        self.assertTrue(any("repeats the coaching proposal" in f[2] for f in I.check(edit(lambda d: [
            a.update(value="Bard (Grace & Codex)") for a in d["archetypes"]
            if a["home"] == "green" and a["kind"] == "class"]))))

    def test_only_a_member_of_the_home_chooses(self):
        def f(d):
            a = next(a for a in d["archetypes"] if a["home"] == "workshop" and a["kind"] == "class")
            a.update(status="chosen", who="tansy")
        self.assertTrue(any("own members" in x[2] for x in I.check(edit(f))))
        d = edit(lambda d: next(a for a in d["archetypes"] if a["home"] == "workshop" and a["kind"] == "class")
                 .update(status="chosen", who="barnaby"))
        self.assertEqual(I.check(d), [])

    def test_every_home_has_one_in_an_active_system(self):
        self.assertIn("C15 mend/daggerheart", rules(edit(lambda d: d.update(
            archetypes=[a for a in d["archetypes"] if a["home"] != "mend"]))))

    def test_play_needs_a_receipt(self):
        self.assertTrue(any("receipt" in f[2] for f in I.check(edit(lambda d: [
            a.update(source=" ") for a in d["archetypes"] if a["status"] == "observed"]))))

    def test_two_members_can_choose_the_same_class(self):
        def choose(d):
            for row in d["archetypes"]:
                if row["home"] in ("hearth", "workshop") and row["kind"] == "class":
                    row.update(status="chosen", value="Bard", who={"hearth": "tansy", "workshop": "barnaby"}[row["home"]])
        self.assertEqual(I.check(edit(choose)), [])

    def test_play_requires_a_selected_source_for_this_home(self):
        source = "msg:box-derpy/334 (DH01-R01-O)"
        job = {"community": "workshop", "duty": "addressed", "msgs": []}
        self.assertNotIn("Taps the brass bell twice", I.packet(D, "workshop"))
        self.assertNotIn("Taps the brass bell twice", I.messages(D, job, {"model": "fixture"})[0]["content"])
        p = I.packet(D, "workshop", [source])
        self.assertIn("barnaby, Daggerheart, habit: Taps the brass bell twice", p)
        self.assertNotIn("Guardian", p)
        with self.assertRaises(ValueError):
            I.packet(D, "kite", [source])
        with self.assertRaises(ValueError):
            I.packet(D, "workshop", ["homes.csv; Daggerheart SRD class list"])


class Grid(unittest.TestCase):
    def test_gaps_show(self):
        cells = {(h, p): s for h, p, s, _w in I.grid(D)}
        self.assertEqual(cells[("hearth", "big")], "native-seen")
        self.assertEqual(cells[("mend", "big")], "interpretable")
        self.assertEqual(cells[("mend", "small-cpu")], "gap")      # Hearth itself isn't seen on a small computer
        self.assertEqual(cells[("mend", "one-cloud")], "interpretable")


if __name__ == "__main__":
    unittest.main()
