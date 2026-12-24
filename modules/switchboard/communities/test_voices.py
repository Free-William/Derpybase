# SPDX-License-Identifier: Apache-2.0
"""Tests for the community voices (voices.py, rows/voices.csv, rows/voice-duties.csv).
Run from anywhere: python modules/switchboard/communities/test_voices.py"""
import copy
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import voices as V  # noqa: E402

D = V.load()
NOW = 1_765_200_000   # 2025-12-08T13:20Z; message times below are near it
T = "2025-12-08T13:00:00Z"


def rules(d):
    return {f[0] + " " + f[1] for f in V.check(d)}


def edit(fn):
    d = copy.deepcopy(D)
    fn(d)
    return d


def msg(i, body, when=T):
    return (when, "msg:cloud/%d" % i, body)


class Rows(unittest.TestCase):
    def test_rows_pass(self):
        self.assertEqual(V.check(D), [])

    def test_every_community_has_one_voice_from_home(self):
        self.assertIn("C13 orchard", rules(edit(lambda d: d.update(
            voices=[v for v in d["voices"] if v["community"] != "orchard"]))))
        self.assertIn("C13 hearth", rules(edit(lambda d: d["voices"].__setitem__(1, dict(d["voices"][1],
                                                                                          speaker="florian")))))
        self.assertIn("C13 kite", rules(edit(lambda d: [v.update(speaker="tansy") for v in d["voices"]
                                                        if v["community"] == "kite"])))

    def test_a_voice_has_a_big_rung_and_its_own_everyday_model(self):
        self.assertIn("C13 lantern", rules(edit(lambda d: [v.update(min_gb="64") for v in d["voices"]
                                                           if v["community"] == "lantern" and v["min_gb"] == "96"])))
        self.assertIn("C13 workshop", rules(edit(lambda d: [v.update(model="llama3.2:1b") for v in d["voices"]
                                                            if v["community"] == "workshop" and v["min_gb"] == "0"])))
        self.assertIn("C13 workshop", rules(edit(lambda d: [v.update(min_gb="8") for v in d["voices"]
                                                            if v["community"] == "workshop" and v["min_gb"] == "0"])))

    def test_rungs_say_why_ship_and_skye_sees(self):
        self.assertIn("C13 kite/gemma4:26b", rules(edit(lambda d: [v.update(why=" ") for v in d["voices"]
                                                                  if v["model"] == "gemma4:26b"])))
        self.assertIn("C13 kite/gemma4:26b", rules(edit(lambda d: [v.update(lane="play") for v in d["voices"]
                                                                  if v["model"] == "gemma4:26b"])))
        self.assertIn("C13 kite", rules(edit(lambda d: [v.update(sees="no") for v in d["voices"]
                                                        if v["model"] == "gemma4:26b"])))

    def test_a_voices_words_ship_only_under_a_licence_that_lets_them(self):
        import communities as cm
        d = cm.load()
        self.assertEqual(cm.check(d), [])
        for v in d["voices"]:
            if v["model"] == "deepseek-r1:70b":
                v["licence"] = "CC-BY-NC-4.0"
        self.assertIn(("C13", "orchard/deepseek-r1:70b"), [f[:2] for f in cm.check(d)])

    def test_three_makers_among_the_big_rungs(self):
        self.assertIn("C13 voices", rules(edit(lambda d: [v.update(maker="OpenAI") for v in d["voices"]
                                                          if v["min_gb"] == "96"])))

    def test_duties_are_capped_listenable_and_everyone_has_a_part(self):
        self.assertIn("C14 jobs-weigh", rules(edit(lambda d: [u.update(max_per_day="0") for u in d["duties"]
                                                              if u["id"] == "jobs-weigh"])))
        self.assertIn("C14 jobs-weigh", rules(edit(lambda d: [u.update(ask="Weigh it.") for u in d["duties"]
                                                              if u["id"] == "jobs-weigh"])))
        self.assertIn("C14 jobs-weigh", rules(edit(lambda d: [u.update(match="(") for u in d["duties"]
                                                              if u["id"] == "jobs-weigh"])))
        self.assertIn("C14 jobs-weigh", rules(edit(lambda d: [u.update(where="email") for u in d["duties"]
                                                              if u["id"] == "jobs-weigh"])))
        self.assertIn("C14 orchard", rules(edit(lambda d: d.update(
            duties=[u for u in d["duties"] if u["id"] != "jobs-weigh"]))))
        self.assertIn("C14 addressed", rules(edit(lambda d: d["duties"].append(dict(d["duties"][0])))))


class Placement(unittest.TestCase):
    def test_a_pull_leaves_room_on_the_disk(self):
        want, need, room = V.pull_ok(D, 128, set(), 400)
        self.assertEqual(len(want), 5)
        self.assertGreater(need, 200)
        self.assertTrue(room)
        self.assertFalse(V.pull_ok(D, 128, set(), need + V.KEEP_FREE_GB - 1)[2])
        self.assertEqual(V.pull_ok(D, 30, {"mistral-small:24b"}, 0)[0][0], "gemma4:26b")   # BEAST, 12-08: 30 GB
        self.assertGreater(V.free_gb(HERE), 0)

    def test_a_big_rung_fits_its_computer(self):
        self.assertIn("C13 workshop/gpt-oss:120b", rules(edit(lambda d: [v.update(size_gb="90") for v in d["voices"]
                                                                       if v["model"] == "gpt-oss:120b"])))
        self.assertIn("C13 workshop/gpt-oss:120b", rules(edit(lambda d: [v.update(size_gb="") for v in d["voices"]
                                                                       if v["model"] == "gpt-oss:120b"])))

    def test_the_biggest_rung_that_fits_and_is_installed(self):
        r = V.speakers(D)["workshop"]["rungs"]
        self.assertEqual(V.pick(r, 128)["model"], "gpt-oss:120b")
        self.assertEqual(V.pick(r, 64)["model"], "gpt-oss:20b")
        self.assertEqual(V.pick(r, 128, {"gpt-oss:20b"})["model"], "gpt-oss:20b")
        self.assertIsNone(V.pick(r, 128, set()))
        self.assertEqual(sorted(V.to_pull(D, 128, {"gpt-oss:120b"})), sorted(set(V.to_pull(D, 128, set())) - {"gpt-oss:120b"}))

    def test_the_strongest_computer_with_ollama(self):
        reps = {"derpy": {"ram_gb": "64", "ollama": "yes"}, "beast": {"ram_gb": "128", "ollama": "yes"},
                "laptop": {"ram_gb": "256", "ollama": "no"}}
        self.assertEqual(V.host(reps), "beast")
        self.assertEqual(V.host(reps, "derpy"), "derpy")
        self.assertEqual(V.host(reps, "nowhere"), "beast")
        self.assertIsNone(V.host({"laptop": reps["laptop"]}))
        self.assertEqual(V.parse_report(V.report_body(128, {"a", "b"})), {"ram_gb": "128", "ollama": "yes",
                                                                          "models": "2"})

    def test_no_models_or_a_quiet_computer_places_nothing(self):   # 12-09: zero models on DERPY, stale reports
        now = 1_800_000_000
        fresh = V.dt.datetime.fromtimestamp(now - 600, V.dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        old = V.dt.datetime.fromtimestamp(now - (V.STALE_H + 1) * 3600, V.dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        reps = {"derpy": {"ram_gb": "120", "ollama": "yes", "models": "0", "heard": fresh},
                "beast": {"ram_gb": "30", "ollama": "yes", "models": "65", "heard": fresh}}
        self.assertEqual(V.host(reps, now=now), "beast")
        reps["derpy"]["models"] = "65"
        self.assertEqual(V.host(reps, now=now), "derpy")
        reps["derpy"]["heard"] = old
        self.assertTrue(V.stale(reps["derpy"], now))
        self.assertEqual(V.host(reps, now=now), "beast")
        reps["beast"]["heard"] = old
        self.assertIsNone(V.host(reps, now=now))
        self.assertEqual(V.host(reps, "derpy", now=now), "derpy")          # our human's choice still stands
        self.assertIn("state=warming", V.report_body(120, None, "warming"))

    def test_ollama_states(self):
        import http.server
        import socket
        import threading
        import time as _t

        class H(http.server.BaseHTTPRequestHandler):
            mode = "ready"

            def do_GET(self):
                if H.mode == "warming":
                    self.send_error(503)
                    return
                if H.mode == "wrong":
                    self.send_error(404)
                    return
                if H.mode == "slow":
                    _t.sleep(1.5)
                body = json.dumps({"models": [{"name": "gpt-oss:20b"}] if H.mode in ("ready", "slow") else []})
                self.send_response(200)
                self.end_headers()
                self.wfile.write(body.encode())

            def log_message(self, *a):
                pass

        srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        base = "http://127.0.0.1:%d" % srv.server_address[1]
        try:
            self.assertEqual(V.ollama_probe(base)[:2], ("ready", {"gpt-oss:20b"}))
            H.mode = "empty"
            self.assertEqual(V.ollama_probe(base)[:2], ("no-models", set()))
            H.mode = "warming"
            self.assertEqual(V.ollama_probe(base)[:2], ("warming", None))
            H.mode = "wrong"                                               # a wrong route isn't "starting up"
            self.assertEqual(V.ollama_probe(base)[:2], ("unreachable", None))
            H.mode = "slow"
            self.assertEqual(V.ollama_probe(base, timeout=0.5)[:2], ("warming", None))
        finally:
            srv.shutdown()
            srv.server_close()
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
        s.close()                                                          # nothing listens there now
        self.assertEqual(V.ollama_probe("http://127.0.0.1:%d" % port)[:2], ("stopped", None))
        self.assertIsNone(V.ollama_models("http://127.0.0.1:%d" % port))

    def test_where_ollama_starts_at_sign_in(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(V.at_sign_in(tmp, registry=[]), [])
            folder = os.path.join(tmp, "Microsoft", "Windows", "Start Menu", "Programs", "Startup")
            os.makedirs(folder)
            for f in ("Ollama.lnk", "desktop.ini"):
                open(os.path.join(folder, f), "w").close()
            self.assertEqual(V.at_sign_in(tmp, registry=[], approved={}), ["Startup\\Ollama.lnk (target unchecked)"])
            there = lambda p: p == "C:\\Ollama\\ollama app.exe"                           # noqa: E731
            run = [("OllamaServe", '"C:\\Ollama\\ollama app.exe" --hide'), ("X", "y.exe")]
            both = V.at_sign_in(tmp, registry=run, approved={}, exists=there)
            self.assertEqual(both, ["Startup\\Ollama.lnk (target unchecked)", "Run\\OllamaServe"])
            self.assertEqual(len(V.starts_at_sign_in(both)), 2)                           # twice: the status says so
            # review of PR 189: a name alone isn't a working entry
            off = V.at_sign_in(tmp, registry=run, approved={"Ollama.lnk": b"\x03" + b"\0" * 11}, exists=there)
            self.assertEqual(off[0], "Startup\\Ollama.lnk (disabled)")
            gone = V.at_sign_in(tmp, registry=[("Ollama", "C:\\gone\\ollama.exe serve")], approved={},
                                exists=lambda p: False)
            self.assertEqual(gone[-1], "Run\\Ollama (target missing)")
            self.assertEqual(V.starts_at_sign_in(off[:1] + gone[-1:]), [])
            self.assertEqual(V._run_target("C:\\Program Files\\Ollama\\ollama.exe serve"),
                             "C:\\Program Files\\Ollama\\ollama.exe")

    def test_two_clocks_pause_and_a_pinned_computer_that_waits(self):   # review of PR 189
        now = 1_800_000_000
        ago = lambda h: V.dt.datetime.fromtimestamp(now - h * 3600, V.dt.timezone.utc).strftime(  # noqa: E731
            "%Y-%m-%dT%H:%M:%SZ")
        r = {"ram_gb": "120", "ollama": "yes", "models": "65", "state": "ready", "heard": ago(0.1), "seen": ago(2)}
        self.assertTrue(V.usable(r, now))
        self.assertEqual(V.waiting(r, now), "")
        old = dict(r, seen=ago(V.SEEN_H + 1))              # a fresh beat doesn't make an old Ollama check current
        self.assertFalse(V.usable(old, now))
        self.assertIn("unknown since", V.waiting(old, now))
        paused = dict(r, state="paused")
        self.assertFalse(V.usable(paused, now))
        self.assertIn("paused", V.waiting(paused, now))
        beast = dict(r, ram_gb="30")
        for bad in (paused, old, dict(r, models="0", state="no-models"),
                    dict(r, ollama="no", models="0", state="warming"), dict(r, ollama="no", state="stopped")):
            self.assertEqual(V.host({"derpy": bad, "beast": beast}, now=now), "beast")
            self.assertEqual(V.host({"derpy": bad, "beast": beast}, "derpy", now=now), "derpy")  # the pin stands
            self.assertTrue(V.waiting(bad, now))                                                 # ...and waits
        self.assertEqual(V.waiting(dict(r, ollama="no", state="warming"), now), "Ollama starting up")


class WhenTheySpeak(unittest.TestCase):
    def due(self, msgs, state=None):
        st = {} if state is None else state
        return [(j["community"], j["duty"]) for j in V.due(D, msgs, st, NOW)], st

    def test_spoken_to_by_name(self):
        for text in ("claude on beast: To Rivet: break this", "Rivet, have a look", "ask barnaby about it",
                     "codex on derpy: @workshop please"):
            got, _ = self.due([msg(1, text)])
            self.assertIn(("workshop", "addressed"), got, text)
        got, _ = self.due([msg(1, "the rivets are loose")])
        self.assertNotIn(("workshop", "addressed"), got)

    def test_a_part_in_the_work(self):
        got, _ = self.due([msg(1, "cloud: review PR 174 please")])
        self.assertIn(("workshop", "review-break"), got)
        self.assertIn(("kite", "review-feel"), got)
        got, _ = self.due([msg(2, "Jobs tonight: 1. evidence 2. LoRA 3. reviews")])
        self.assertIn(("orchard", "jobs-weigh"), got)
        got, _ = self.due([msg(5, "claude on beast: taking job 3. Starting now")])
        self.assertNotIn(("orchard", "jobs-weigh"), got)     # one job named isn't a list (12-08: Agatha chattered)
        got, _ = self.due([msg(3, "claude on beast: result: 42/42 on branch evidence-12-08")])
        self.assertIn(("lantern", "result-receipt"), got)
        got, _ = self.due([msg(4, "codex on beast: needs Will: sign in")])
        self.assertIn(("hearth", "stuck-cheer"), got)
        got, _ = self.due([msg(6, "codex on beast: I'm stuck on the Tableau sign-in")])
        self.assertIn(("hearth", "stuck-cheer"), got)
        for t in ("claude on derpy: it isn't stuck, nothing waits on a person", "not blocked any more",
                  "the word 'stuck' in the docs", "claude on derpy: Tansy, I'm not the one stuck here",
                  "claude on derpy: Ember's note says the job is stuck, but it isn't"):
            got, _ = self.due([msg(7, t)])
            self.assertNotIn(("hearth", "stuck-cheer"), got, t)     # 12-09: negations, quotes, replies to Ember

    def test_a_voice_never_answers_a_voice(self):
        got, _ = self.due([msg(1, "Barnaby for Rivet on beast: To Ember: review PR 9 needs a test")])
        self.assertEqual([g for g in got if g[1] not in ("daily-status", "weekly-connection")], [])

    def test_once_each_and_capped(self):
        st = {}
        got, st = self.due([msg(1, "review PR 1")], st)
        self.assertIn(("workshop", "review-break"), got)
        got, st = self.due([msg(1, "review PR 1")], st)
        self.assertNotIn(("workshop", "review-break"), got)         # seen
        cap = int(next(u for u in D["duties"] if u["id"] == "review-break")["max_per_day"])
        for i in range(cap):
            V.done(D, {"community": "workshop", "duty": "review-break"}, st, NOW)
        got, st = self.due([msg(9, "review PR 9")], st)
        self.assertNotIn(("workshop", "review-break"), got)         # the day's cap

    def test_daily_and_weekly_run_once(self):
        st = {}
        got, st = self.due([], st)
        self.assertEqual(len([g for g in got if g[1] == "daily-status"]), 5)
        for c in V.VOICED:
            V.done(D, {"community": c, "duty": "daily-status"}, st, NOW)
            V.done(D, {"community": c, "duty": "weekly-connection"}, st, NOW)
        got, st = self.due([], st)
        self.assertEqual(got, [])
        nxt = [(j["community"], j["duty"]) for j in V.due(D, [], st, NOW + 86400)]
        self.assertEqual(sorted(nxt), sorted((c, "daily-status") for c in V.VOICED))   # a new day, not a new week

    def test_first_look_treats_old_news_as_history(self):
        hits = [j for j in V.due(D, [msg(1, "review PR 1", "2025-12-07T01:00:00Z"), msg(2, "review PR 2")], {}, NOW)
                if j["duty"] == "review-break"]
        self.assertEqual([m[1] for m in hits[0]["msgs"]], ["msg:cloud/2"])


class WhatTheySay(unittest.TestCase):
    def test_the_prompt_comes_from_rows(self):
        j = {"community": "kite", "duty": "review-feel", "msgs": [msg(1, "review PR 3")], "where": "bus"}
        m = V.messages(D, j, V.pick(V.speakers(D)["kite"]["rungs"], 128), "beast")
        sys_, user = m[0]["content"], m[1]["content"]
        self.assertIn("Delphine", sys_)
        self.assertIn("Skye", sys_)
        self.assertIn("gemma4:31b-it-q8_0", sys_)
        self.assertIn("NOTHING", sys_)
        self.assertTrue(any(s["title"] in sys_ for s in D["self"] if s["community"] == "kite"))
        self.assertIn("review PR 3", user)
        self.assertIn("reduced-motion", user)

    def test_a_voice_is_never_taken_for_a_review(self):
        self.assertEqual(V.clean("review PR 184: a hash regression", D["rules"]), "View on PR 184: a hash regression")
        self.assertEqual(V.clean("We should review PR flow", D["rules"]), "We should review PR flow")
        # 12-12: Ember's daily status ended a real line with "NOTHING" (mistral-small:24b on DERPY)
        self.assertEqual(V.clean("- Snapshot not yet staged. NOTHING  \n", D["rules"]), "- Snapshot not yet staged.")
        self.assertEqual(V.clean("A NOTHING-proof plan", D["rules"]), "A NOTHING-proof plan")
        self.assertIn("C14 voice-rules", rules(edit(lambda d: d.update(rules=[r for r in d["rules"]
                                                                              if r["id"] != "not-a-review"]))))
        self.assertIn("C14 not-a-review", rules(edit(lambda d: [r.update(match="(") for r in d["rules"]
                                                                if r["id"] == "not-a-review"])))

    def test_a_status_sees_the_link_and_the_house_rules(self):
        news = [msg(1, "claude on beast: result: 42/42 on branch evidence-12-08")]
        j = next(j for j in V.due(D, news, {}, NOW) if j["duty"] == "daily-status" and j["community"] == "hearth")
        self.assertEqual([m[1] for m in j["context"]], ["msg:cloud/1"])
        m = V.messages(D, j, V.pick(V.speakers(D)["hearth"]["rungs"], 128))
        self.assertIn("42/42", m[1]["content"])
        self.assertIn("Never invent people", m[0]["content"])
        self.assertIn("receipt", m[0]["content"])
        self.assertIn("Hettie Lark", m[0]["content"])        # the people it may name
        self.assertIn("never make one up", m[0]["content"])

    def test_nothing_says_nothing_and_thinking_is_dropped(self):
        self.assertEqual(V.clean("NOTHING."), "")
        self.assertEqual(V.clean("<think>hmm</think>\nShip it."), "Ship it.")

    def test_run_posts_writes_and_survives_a_failing_voice(self):
        said, files = [], {}
        jobs = V.due(D, [msg(1, "review PR 5"), msg(2, "To Ember: hello")], {}, NOW)

        def ask(model, msgs):
            if model == "gemma4:31b-it-q8_0":
                raise OSError("model not loaded")
            return "NOTHING" if "connection" in msgs[1]["content"] else "Said by " + model

        st = {}
        out = V.run(D, jobs, st, NOW, 128, None, lambda t, w, c: said.append((w, c, t)),
                    lambda p, t: files.__setitem__(p, t), ask=ask, log=lambda *_: None)
        self.assertIn(("Tansy for Ember", "hearth", "Said by llama3.3:70b"), said)
        self.assertIn(("Barnaby for Rivet", "workshop", "Said by gpt-oss:120b"), said)
        self.assertIn(("Delphine for Skye", "kite", "Said by gemma4:26b"), said)   # its big rung failed: next one down
        self.assertIn("status-wick.md", files)
        said2 = []
        V.run(D, [j for j in jobs if j["community"] == "kite"], {}, NOW, 128, None,
              lambda t, w, c: said2.append(c), lambda p, t: None,
              ask=lambda m, msgs: (_ for _ in ()).throw(OSError("down")), log=lambda *_: None)
        self.assertEqual(said2, [])                 # every rung failed: silence, and no crash
        self.assertFalse(any(p.startswith("Discussions/") for p in files))   # NOTHING writes nothing
        self.assertTrue(any(x[0] == "kite" for x in out))

    def status_prompt(self):
        news = [msg(53, "claude on derpy  result: Ember's qwen3.5:122b-a10b did NOT answer: HTTP 500; the fallback "
                        "caught both on mistral-small:24b. Codex saw a cudaMalloc. Rivet, Skye, Wick and Bramble "
                        "had nothing due.")]
        j = next(j for j in V.due(D, news, {}, NOW) if j["duty"] == "daily-status" and j["community"] == "hearth")
        return j, V.messages(D, j, V.pick(V.speakers(D)["hearth"]["rungs"], 128))

    def test_the_12_08_stranger_is_caught(self):
        known = V.known_text(D, self.status_prompt()[1])
        self.assertEqual(V.strangers("Hettie noticed Alice has been quiet since yesterday, and there is no Alice.",
                                     known), ["Alice"])
        self.assertEqual(V.strangers("I speak for the Green.", "The Green's rubric"), [])
        self.assertEqual(V.strangers("“Welcome to the orchard.”", ""), [])
        self.assertEqual(V.strangers("“Alice said hello.”", ""), ["Alice"])
        self.assertEqual(V.strangers("Alice has been quiet. Ember is watching.", known), ["Alice"])
        self.assertEqual(V.strangers("Marjorie's note was lost.", known), ["Marjorie"])
        self.assertEqual(V.strangers("Alice reviewed the queue.", known), ["Alice"])      # 12-08 codex: missed
        self.assertEqual(V.strangers("Done. Alice will check it.", known), ["Alice"])
        self.assertEqual(V.strangers("We checked Power BI with Alice Smith.", known), ["Alice", "Smith"])

    def test_products_and_nobodies_pass_the_names_guard(self):
        known = V.known_text(D, self.status_prompt()[1])
        for t in ["We checked Power BI and Tableau.", "SQL Server answered.", "Nothing changed.",
                  "Everyone agreed on the fallback.", "Power BI opened slowly."]:
            self.assertEqual(V.strangers(t, known), [], t)

    def test_honest_statuses_pass_the_names_guard(self):
        known = V.known_text(D, self.status_prompt()[1])
        ok = ["Ember noticed qwen3.5:122b-a10b failed with HTTP 500; the fallback caught both on mistral-small:24b.",
              "Watching: Codex saw a cudaMalloc. Today Hettie would like the next run checked.",
              "Nothing new for Ember. Rivet, Skye, Wick and Bramble had nothing due (msg:cloud/53).",
              "Status for Monday, December 8: not recorded.",
              "- **Noticed**: the fallback works.\n- **Watching**: Ember's big rung.",
              "See team/Discussions/Notes.md and @Alice-bot on gemma3:Tiny."]
        for t in ok:
            self.assertEqual(V.strangers(t, known), [], t)
        others = [r["name"].split()[0] for r in D["roster"] if r["community"] != "hearth"][:3]
        self.assertTrue(others)
        self.assertEqual(V.strangers("%s has been quiet." % " and ".join(others), known), [])   # roster names pass
        for t in ("Florian Bumblesby should consider a sandbox.", "Assign it to Ignatius Wobble."):   # 12-08, real
            self.assertEqual(V.strangers(t, known), [], t)

    def test_a_stranger_gets_one_rewrite_then_is_held(self):
        j, m = self.status_prompt()

        def guard(answers):
            asked, logs = [], []

            def ask(model, msgs):
                asked.append(msgs)
                return answers[len(asked) - 1]
            return V.guarded(ask, "mistral-small:24b", m, D, logs.append, "hearth/daily-status"), asked, logs
        out, asked, _ = guard(["Ember noticed the fallback caught both runs."])
        self.assertEqual((out, len(asked)), ("Ember noticed the fallback caught both runs.", 1))
        out, asked, logs = guard(["Hettie noticed Alice has been quiet.", "Ember noticed the fallback."])
        self.assertEqual((out, len(asked)), ("Ember noticed the fallback.", 2))
        self.assertIn("You named Alice", asked[1][-1]["content"])
        self.assertIn("Alice", logs[0])
        out, asked, logs = guard(["Alice is quiet.", "Alice is still quiet."])
        self.assertEqual((out, len(asked)), ("", 2))
        self.assertIn("held", logs[-1])

    def test_run_holds_a_status_that_keeps_inventing_people(self):
        j, _m = self.status_prompt()
        said, files = [], {}
        V.run(D, [j], {}, NOW, 128, None, lambda t, w, c: said.append(t), lambda p, t: files.__setitem__(p, t),
              ask=lambda model, msgs: "Hettie noticed Alice has been quiet.", log=lambda *_: None)
        self.assertEqual((said, files), ([], {}))
        V.run(D, [j], {}, NOW, 128, None, lambda t, w, c: said.append(t), lambda p, t: files.__setitem__(p, t),
              ask=lambda model, msgs: "Hettie noticed the fallback caught both runs.", log=lambda *_: None)
        self.assertIn("Hettie noticed the fallback", "".join(files.values()))

    def test_our_humans_rows_let_a_computer_speak_for_the_five(self):
        rows = V.batch_rows(["box-beast"])
        self.assertEqual(rows[0][:2], ("member:box-beast", "guilds"))
        self.assertEqual(rows[0][2].count("community:"), 5)


class FactualGrounding(unittest.TestCase):
    def test_grounding_rows_are_checked_by_c14(self):
        self.assertIn("C14 voice-grounding", rules(edit(lambda d: d.update(
            grounding=[g for g in d["grounding"] if g["category"] != "commit_sha"]))))
        self.assertIn("C14 commit-sha", rules(edit(lambda d: [g.update(match="(") for g in d["grounding"]
                                                              if g["id"] == "commit-sha"])))
        self.assertIn("C14 commit-sha", rules(edit(lambda d: [g.update(scrub="no-placeholder") for g in d["grounding"]
                                                              if g["id"] == "commit-sha"])))
        self.assertIn("C14 commit-sha", rules(edit(lambda d: d["grounding"].append(dict(d["grounding"][0])))))

    def test_prompt_packs_verified_anchors_from_messages(self):
        news = [msg(1, "codex on beast: result: B18 PR 262 commit 48840d4f payments $70 to $120 in "
                       "testing/diagnosis-slots/README.md (18/18)")]
        j = next(j for j in V.due(D, news, {}, NOW) if j["duty"] == "result-receipt")
        m = V.messages(D, j, V.pick(V.speakers(D)["lantern"]["rungs"], 128), "derpy")
        user = m[1]["content"]
        self.assertIn("Verified anchors in these messages", user)
        for anchor in ("48840d4f", "PR 262", "B18", "testing/diagnosis-slots/README.md", "$70", "18/18",
                       "codex on beast"):
            self.assertIn(anchor, user)

    def test_auditor_catches_all_six_ungrounded_fact_categories(self):
        news = [msg(1, "codex on beast: review PR 184 commit 48840d4f payments $70 (18/18) in rows/log.csv")]
        j = next(j for j in V.due(D, news, {}, NOW) if j["duty"] == "review-break")
        m = V.messages(D, j, V.pick(V.speakers(D)["workshop"]["rungs"], 128), "derpy")
        known = V.known_text(D, m)
        ok = V.audit_grounding("Barnaby Fizzwick and Scribbles O\u2019Toole note PR 184 commit 48840d4f ($70, 18/18) "
                               "in rows/log.csv from codex on beast.", known, D, "workshop")
        self.assertEqual(ok["ungrounded"], [])
        self.assertGreaterEqual(len(ok["grounded"]), 5)
        bad = ("I (Codex) checked commit deadbeef9 on PR 999 in modules/forks/forks.py:78 ($950, 65 mutants, row 12) "
               "from claude on laptop, and we will post the fix in Discussions/2026-12-13-plan.md by Sun 6 PM ET.")
        rep = V.audit_grounding(bad, known, D, "workshop")
        cats = {c for c, _t, _g, _s in rep["ungrounded"]}
        self.assertEqual(cats, {"commit_sha", "pr_issue", "file_path", "metric_money", "future_promise",
                                "speaker_attribution"})

    def test_gate_rewrites_once_or_holds_and_u9_receipt_tags_inline(self):
        news = [msg(1, "codex on beast: review PR 184 commit 48840d4f")]
        j = next(j for j in V.due(D, news, {}, NOW) if j["duty"] == "review-break")
        m = V.messages(D, j, V.pick(V.speakers(D)["workshop"]["rungs"], 128), "derpy")
        calls = []
        answers = ["Check modules/forks/forks.py:78 on PR 999 (system prompt).",
                   "Barnaby Fizzwick suggests duplicate-ID fuzzing on PR 184 (48840d4f) (system prompt)."]
        out = V.guarded(lambda _mod, ms: (calls.append(ms), answers[len(calls) - 1])[1],
                        "gpt-oss:120b", m, D, log=lambda *_: None, tag="workshop/review-break")
        self.assertEqual(len(calls), 2)
        self.assertEqual(out, "Barnaby Fizzwick suggests duplicate-ID fuzzing on PR 184 (48840d4f).")
        # Persistent ungrounded claim is held
        held = V.guarded(lambda _mod, _ms: "Check modules/forks/forks.py:78 on PR 999.",
                         "gpt-oss:120b", m, D, log=lambda *_: None, tag="workshop/review-break")
        self.assertEqual(held, "")
        # U9 receipt mode: single LLM call, inline [held-unverified: ...] + [grounded: N facts, held: M]
        u9_calls = []
        u9 = V.guarded(lambda _mod, _ms: (u9_calls.append(1),
                       "PR 184 (48840d4f) breaks at modules/forks/forks.py:78.")[1],
                       "gpt-oss:120b", m, D, log=lambda *_: None, tag="workshop/review-break",
                       receipt_mode="receipt")
        self.assertEqual(len(u9_calls), 1)
        self.assertIn("[held-unverified: path:modules/forks/forks.py:78]", u9)
        self.assertIn("[grounded: 2 facts, held: 1]", u9)

    def test_real_100_line_corpus_and_edge_cases_drop_invented_facts_over_85_pct(self):
        import csv
        with open(os.path.join(HERE, "rows", "voice-grounding-corpus.csv"), newline="", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        real = [r for r in rows if r["kind"] == "real"]
        self.assertEqual(len(real), 100)
        for subset in (real, rows):
            rep = V.audit_corpus(D, subset)
            self.assertGreater(rep["incumbent"]["claims"], 10)
            self.assertGreaterEqual(rep["challenger_gate"]["reduction_pct"], 85.0)
            self.assertEqual(rep["challenger_gate"]["claims"], 0)
            self.assertEqual(rep["challenger_receipt"]["claims"], 0)


if __name__ == "__main__":
    unittest.main()
