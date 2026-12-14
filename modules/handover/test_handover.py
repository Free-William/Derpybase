# SPDX-License-Identifier: Apache-2.0
"""Tests for the handover kit and budget. Run: python modules/handover/test_handover.py"""
import csv
import json
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import handover as ho  # noqa: E402
sb = ho.sb

T0 = sb.parse_time("2026-12-04T20:00:00Z")


class Clock:
    def __init__(self):
        self.t = T0

    def __call__(self):
        return self.t

    def at(self, minutes):
        self.t = T0 + minutes * 60
        return sb.utc(self.t)


def write(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def live_like_bus():
    """Genesis, two work items, a play-menu item, a claim by chatgpt, a memory and an allowance from codex."""
    d = tempfile.mkdtemp(prefix="ho-test-")
    c = Clock()
    bus = sb.FolderBus(d, clock=c)
    sb.publish(bus, "will", sb.genesis_rows("2026-12-04"), written_at=c.at(0))
    w1 = sb.post_work(bus, "cloud", "Handover dry run: read the kit and fix one gap", community="community:lantern",
                      needs="for chatgpt or gemini only", tier="premium", written_at=c.at(1))
    w2 = sb.post_work(bus, "cloud", "Rerun the T6 kit", needs_box="box:beast", written_at=c.at(2))
    w3 = sb.post_work(bus, "cloud", "Make a gallery card", mode="play", needs="never claimed", written_at=c.at(3))
    sb.change(bus, "chatgpt", w1, [("owner", "member:chatgpt"), ("status", "claimed")], written_at=c.at(4))
    sb.say(bus, "gemini", "Hello from Antigravity", community="community:green", written_at=c.at(5))
    sb.remember(bus, "gemini", "desk", "Close Tableau before a Power BI run", "reference", "Desktop habits",
                written_at=c.at(6))
    body = ho.allowance_body(plan="Plus", window_hours="5", window_used="20", window_resets=sb.utc(T0 + 60 * 60),
                             week_used="30", week_resets=sb.utc(T0 + 3 * 86400), reported_at=c.at(7))
    sb.remember(bus, "codex", "allowance", body, "reference", "usage", written_at=c.at(7))
    return d, bus, c, (w1, w2, w3)


MEMDIR_FILES = {
    "MEMORY.md": "# Derpybase\n- Standing rule: use our human's brain for what needs it.\n- [switchboard](switchboard.md): bus\n",
    "switchboard.md": "---\nname: switchboard\ndescription: The bus and its rules\nmetadata:\n  type: project\n"
                      "  modified: 2026-12-04T03:48:36.944Z\n---\n\nBody about the bus.\n",
    "fix-cause.md": "---\nname: fix-cause\ndescription: Fix the cause, not the caveat\nmetadata:\n  type: feedback\n---\n"
                    "Rule body.\n",
}


class Memory(unittest.TestCase):
    def test_snapshot_parses_front_matter(self):
        d = tempfile.mkdtemp()
        for k, v in MEMDIR_FILES.items():
            write(os.path.join(d, k), v)
        rows = {r["key"]: r for r in ho.snapshot(d)}
        self.assertEqual(rows["switchboard"]["mem_type"], "project")
        self.assertEqual(rows["switchboard"]["description"], "The bus and its rules")
        self.assertEqual(rows["switchboard"]["updated"], "2026-12-04T03:48:36.944Z")
        self.assertEqual(rows["switchboard"]["body"], "Body about the bus.")
        self.assertEqual(rows["fix-cause"]["mem_type"], "feedback")
        self.assertEqual(rows["MEMORY"]["mem_type"], "index")
        out = os.path.join(d, "m.csv")
        ho.write_rows(list(rows.values()), ho.MEM_FIELDS, out)
        back = ho.read_csv(out)
        self.assertEqual({r["key"] for r in back}, set(rows))
        self.assertEqual(next(r for r in back if r["key"] == "switchboard")["body"], "Body about the bus.")


class Budget(unittest.TestCase):
    def a(self, **kw):
        base = {"window_hours": "5", "reported_at": sb.utc(T0)}
        base.update(kw)
        return base

    def test_unknown_without_report(self):
        self.assertEqual(ho.advise({}, T0)[0], "UNKNOWN")

    def test_spend_when_window_resets_soon_with_headroom(self):
        v, why = ho.advise(self.a(window_used="40", window_resets=sb.utc(T0 + 30 * 60)), T0)
        self.assertEqual(v, "SPEND")
        self.assertIn("60%", why)

    def test_steady_when_reset_is_far(self):
        self.assertEqual(ho.advise(self.a(window_used="40", window_resets=sb.utc(T0 + 4 * 3600)), T0)[0], "STEADY")

    def test_no_spend_without_headroom(self):
        self.assertNotEqual(ho.advise(self.a(window_used="75", window_resets=sb.utc(T0 + 30 * 60)), T0)[0], "SPEND")

    def test_handoff_near_window_cap(self):
        self.assertEqual(ho.advise(self.a(window_used="88", window_resets=sb.utc(T0 + 3 * 3600)), T0)[0], "HANDOFF")

    def test_weekly_only_meter_budgets_from_the_week(self):
        # Codex 1073: some meters show only the weekly window; no verdict may rest on the unseen short window
        now = T0
        a = {"window_used": "unavailable", "week_used": "9", "week_resets": sb.utc(now + 2 * 86400),
             "reported_at": sb.utc(now - 60)}
        self.assertEqual(ho.advise(a, now)[0], "SPEND")            # 9% used, 71% of the week gone
        self.assertIn("unavailable", ho.advise(a, now)[1])
        a["week_used"] = "70"
        self.assertEqual(ho.advise(a, now)[0], "STEADY")
        a["week_used"] = "92"
        self.assertEqual(ho.advise(a, now)[0], "HANDOFF")
        self.assertIn("week", ho.advise(a, now)[1])
        a["week_used"] = "95"; a["week_resets"] = sb.utc(now + 6.9 * 86400)
        self.assertEqual(ho.advise(a, now)[0], "HANDOFF")
        a["week_used"] = "40"
        self.assertEqual(ho.advise(a, now)[0], "SLOW")
        self.assertGreater(ho.headroom({"week_used": "20"}, now), 0)
        self.assertEqual(ho.headroom({}, now), -1)

    def test_weekly_only_report_round_trips_unchanged(self):
        body = ho.allowance_body(window_used="unavailable", week_used="9", week_resets="2026-12-11T21:56:00Z")
        back = ho.parse_allowance(body)
        self.assertEqual(back["week_used"], "9")
        self.assertEqual(back["week_resets"], "2026-12-11T21:56:00Z")
        self.assertEqual(back["window_used"], "unavailable")
        self.assertNotIn("window_resets", back)

    def test_handoff_near_week_cap(self):
        v = ho.advise(self.a(window_used="10", window_resets=sb.utc(T0 + 3 * 3600), week_used="93",
                             week_resets=sb.utc(T0 + 86400)), T0)
        self.assertEqual(v[0], "HANDOFF")
        self.assertIn("week", v[1])

    def test_stale_after_reset(self):
        self.assertEqual(ho.advise(self.a(window_used="10", window_resets=sb.utc(T0 - 60)), T0)[0], "STALE")

    def test_stale_when_report_is_old(self):
        a = self.a(window_used="10", reported_at=sb.utc(T0 - 6 * 3600))
        self.assertEqual(ho.advise(a, T0)[0], "STALE")

    def test_under_pace_spends(self):
        # 6 of 7 days gone, 20% used: allowance will be left on the table
        v = ho.advise(self.a(window_used="10", window_resets=sb.utc(T0 + 4 * 3600), week_used="20",
                             week_resets=sb.utc(T0 + 86400)), T0)
        self.assertEqual(v[0], "SPEND")

    def test_over_pace_slows(self):
        # 1 of 7 days gone, 60% used
        v = ho.advise(self.a(window_used="10", window_resets=sb.utc(T0 + 4 * 3600), week_used="60",
                             week_resets=sb.utc(T0 + 6 * 86400)), T0)
        self.assertEqual(v[0], "SLOW")

    def test_allowance_round_trip(self):
        body = ho.allowance_body(plan="Pro", window_used="12", window_resets="2026-12-04T23:00:00Z", bogus="x")
        self.assertEqual(ho.parse_allowance(body), {"plan": "Pro", "window_used": "12",
                                                    "window_resets": "2026-12-04T23:00:00Z"})
        self.assertEqual(ho.parse_allowance("window_used=5; owner=member:will; note"), {"window_used": "5"})

    def test_budget_reads_the_bus_and_hands_off_to_headroom(self):
        d, bus, c, (w1, w2, w3) = live_like_bus()
        try:
            body = ho.allowance_body(window_hours="5", window_used="90", window_resets=sb.utc(T0 + 3600),
                                     reported_at=c.at(8))
            sb.remember(bus, "gemini", "allowance", body, "reference", "usage", written_at=c.at(8))
            v = ho.bus_view(sb.fold(bus.entries()))
            plan = {r["agent"]: r for r in ho.budget(v, now=T0 + 10 * 60)}
            self.assertEqual(plan["antigravity"]["verdict"], "HANDOFF")
            self.assertEqual(plan["antigravity"]["hand_to"], "codex")
            self.assertEqual(plan["codex"]["verdict"], "SPEND")      # 80% left, resets in 50 min
            self.assertNotIn(w2, plan["codex"]["next_work"])    # codex has no box: beast-only work isn't offered
            self.assertEqual(plan["codex"]["next_play"], [w3])
            self.assertEqual(plan["claude"]["verdict"], "UNKNOWN")
            self.assertNotIn("residents", plan)                      # local: no premium window
        finally:
            shutil.rmtree(d)


class Kit(unittest.TestCase):
    def setUp(self):
        self.d, self.bus, self.c, self.items = live_like_bus()
        self.mem = tempfile.mkdtemp()
        for k, v in MEMDIR_FILES.items():
            write(os.path.join(self.mem, k), v)
        self.memcsv = os.path.join(self.mem, "memory.csv")
        ho.write_rows(ho.snapshot(self.mem), ho.MEM_FIELDS, self.memcsv)
        self.out = tempfile.mkdtemp()

    def tearDown(self):
        for p in (self.d, self.mem, self.out):
            shutil.rmtree(p)

    def test_build_writes_every_part(self):
        files = ho.build(self.memcsv, self.d, self.out, generated_at="2026-12-04T21:00:00Z")
        for need in ("START-HERE.md", "PLAYBOOK.md", "STATE.md", "AGENTS-TABLE.md", "memory/index.md",
                     "memory/switchboard.md", "adapters/codex.md", "adapters/chatgpt.md", "adapters/antigravity.md",
                     "manifest.json", "ALL-IN-ONE.md"):
            self.assertIn(need, files)
            self.assertTrue(os.path.exists(os.path.join(self.out, need)), need)
        self.assertNotIn("adapters/claude.md", files)
        one = files["ALL-IN-ONE.md"]
        self.assertLess(one.index("<!-- file: START-HERE.md"), one.index("<!-- file: memory/switchboard.md"))
        self.assertIn("<!-- file: adapters/chatgpt.md", one)
        self.assertNotIn("adapters/residents.md", files)

    def test_state_shows_claims_open_work_menu_messages_and_budget(self):
        files = ho.build(self.memcsv, self.d, self.out)
        st = files["STATE.md"]
        w1, w2, w3 = self.items
        self.assertIn("## Claimed (1)", st)
        self.assertIn(w1, st)
        self.assertIn("chatgpt", st)
        self.assertIn("## Open (1)", st)
        self.assertIn(w2, st)
        self.assertIn("play menu", st)
        self.assertIn(w3, st)
        self.assertIn("Hello from Antigravity", st)
        self.assertIn("## Time and tokens", st)

    def test_memory_carries_index_feedback_and_bus_memories(self):
        files = ho.build(self.memcsv, self.d, self.out)
        idx = files["memory/index.md"]
        self.assertIn("use our human's brain for what needs it", idx)
        self.assertIn("mem:gemini/desk", idx)
        self.assertNotIn("mem:codex/allowance", idx)
        self.assertIn("fix-cause", files["PLAYBOOK.md"])
        self.assertIn("P02", files["PLAYBOOK.md"])

    def test_adapters_name_their_writer_and_shell_use(self):
        files = ho.build(self.memcsv, self.d, self.out)
        self.assertIn("`codex`", files["adapters/codex.md"])
        self.assertIn("--as codex", files["adapters/codex.md"])
        self.assertIn("~/.gemini/AGENTS.md", files["adapters/antigravity.md"])
        self.assertIn("--as gemini", files["adapters/antigravity.md"])
        self.assertIn("no shell", files["adapters/chatgpt.md"])
        self.assertNotIn("handover.py budget", files["adapters/chatgpt.md"])

    def test_same_rows_same_kit(self):
        a = ho.build(self.memcsv, self.d, self.out, generated_at="2026-12-04T21:00:00Z")
        b = ho.build(self.memcsv, self.d, self.out, generated_at="2026-12-04T21:00:00Z")
        self.assertEqual(a, b)

    def test_unchanged_files_are_not_rewritten(self):
        ho.build(self.memcsv, self.d, self.out)
        p = os.path.join(self.out, "PLAYBOOK.md")
        os.utime(p, (1, 1))
        ho.build(self.memcsv, self.d, self.out)
        self.assertEqual(os.path.getmtime(p), 1)

    def test_manifest_changes_when_any_input_changes(self):
        a = json.loads(ho.build(self.memcsv, self.d, self.out, generated_at="x")["manifest.json"])
        sb.say(self.bus, "codex", "new message", written_at=self.c.at(30))
        b = json.loads(ho.build(self.memcsv, self.d, self.out, generated_at="x")["manifest.json"])
        self.assertNotEqual(a["bus_digest"], b["bus_digest"])
        self.assertNotEqual(a["sources"]["bus"], b["sources"]["bus"])
        with open(self.memcsv, "a") as f:
            f.write("extra,extra,,,,\n")
        c = json.loads(ho.build(self.memcsv, self.d, self.out, generated_at="x")["manifest.json"])
        self.assertNotEqual(b["sources"]["memory.csv"], c["sources"]["memory.csv"])

    def test_no_bus_means_status_unavailable_not_nothing_open(self):
        # BEAST-Claude 525 and Codex 1073: a kit built without the bus must not say "nothing open"
        files = ho.kit_files([], ho.empty_view(T0), [], [])
        self.assertIn("Work status unavailable", files["START-HERE.md"])
        self.assertNotIn("nothing open", files["START-HERE.md"])
        v = ho.bus_view(sb.fold(self.bus.entries()))
        v["work"] = [e for e in v["work"] if e.get("status") != "open"]
        self.assertIn("nothing open", ho.kit_files([], v, [], [])["START-HERE.md"])

    def test_start_here_says_what_to_do_while_a_claim_settles(self):
        sh = ho.kit_files([], ho.empty_view(T0), [], [])["START-HERE.md"]
        for words in ("While your claim settles", "Prepare the change locally", "don't push", "--to member:",
                      "ALL-IN-ONE.md", "outside effects"):
            self.assertIn(words, sh)

    def test_a_settling_claim_names_the_writer_it_waits_on(self):
        # 525: Codex claimed two minutes after cloud wrote, so the claim waits on cloud's next file
        w4 = sb.post_work(self.bus, "cloud", "Fix one gap", tier="premium", written_at=self.c.at(9))
        sb.change(self.bus, "codex", w4, [("owner", "member:codex"), ("status", "claimed")], written_at=self.c.at(10))
        v = ho.bus_view(sb.fold(self.bus.entries()))
        f = sb.fold(self.bus.entries())
        self.assertEqual(sb.claim_state(f, sb.current(f)[w4]), "settling")
        waits = [w for w, _ in v["waits"][w4]]
        self.assertIn("cloud", waits)
        self.assertNotIn("codex", waits)                       # never waits on the claimant itself
        self.assertNotIn("will", waits)                        # nor on our human, who has no loop
        self.assertIn("cloud (last wrote", ho.inbox(v, "codex"))
        self.assertIn("cloud (last wrote", ho.kit_files([], v, [], [])["STATE.md"])
        for i, w in enumerate(waits):
            sb.say(self.bus, w, "seen", written_at=self.c.at(11 + i))
        v = ho.bus_view(sb.fold(self.bus.entries()))
        self.assertNotIn(w4, v["waits"])
        f = sb.fold(self.bus.entries())
        self.assertEqual(sb.claim_state(f, sb.current(f)[w4]), "settled")
        self.assertNotIn("waits on", ho.inbox(v, "codex"))

    def test_build_without_a_bus_says_where_live_state_comes_from(self):
        files = ho.build(self.memcsv, None, self.out)
        self.assertIn("built without the switchboard bus", files["STATE.md"])
        self.assertIn("memory/switchboard.md", files)
        self.assertEqual(json.loads(files["manifest.json"])["bus_digest"], "")

    def test_essentials_is_short_and_carries_every_part(self):
        text = ho.essentials()
        self.assertLess(len(text.split()), 1500)          # cheap to keep in any model's context
        for need in ("Universal Data Curation System", "You might be wrong", "Nobody is trapped",
                     "Explore forks", "brain for what needs it", "never the bottleneck", "gamer check", "compute row", "Local first",
                     "the gate", "Honest numbers", "One note per subject".lower(), "10%"):
            self.assertIn(need.lower(), text.lower(), need)
        for home, _c, _p in ho.sb.HOMES:                  # the communities come from the switchboard's genesis
            self.assertIn("**%s**" % home.capitalize(), text)
        self.assertNotIn("On the switchboard: post the fork", text)
        for word in (bytes.fromhex("6e656d70"), bytes.fromhex("6e6f6e6576696c")):   # a name our human keeps private
            self.assertNotIn(word.decode(), text.lower())

    def test_short_why_drops_the_source_and_keeps_reconstructed(self):
        self.assertEqual(ho.short_why("It broke twice (Habitat 1)."), "It broke twice.")
        self.assertEqual(ho.short_why("Guessed (reconstructed from X)"), "Guessed. (Reconstructed.)")
        self.assertEqual(ho.short_why("No source here."), "No source here.")
        self.assertIn("_Why:_", ho.essentials())

    def test_essentials_green_ids_match_the_green_module_when_present(self):
        ids = [r["id"] for r in ho.read_csv(os.path.join(ho.ROWS, "essentials.csv")) if r["section"] == "Green commitments"]
        self.assertEqual(ids, ["G1", "G2", "G3", "G4", "G5", "G6"])
        green = os.path.join(ho.ROOT, "modules", "green", "rows", "commitments.csv")
        if os.path.exists(green):
            self.assertEqual(ids, [r["id"] for r in ho.read_csv(green)])

    def test_committed_derpy_md_is_current(self):
        # Derpy in a box and the repository's AGENTS.md ship this copy; rebuild it with `handover.py essentials --out`
        self.assertEqual(ho.read_bytes(os.path.join(ho.HERE, "DERPY.md")).decode("utf-8"), ho.essentials())

    def test_kit_and_adapters_lead_with_derpy_md(self):
        files = ho.build(self.memcsv, self.d, self.out)
        self.assertEqual(files["DERPY.md"], ho.essentials())
        self.assertTrue(files["ALL-IN-ONE.md"].split("<!-- file: ")[1].startswith("DERPY.md"))
        self.assertIn("DERPY.md", files["adapters/codex.md"])
        self.assertIn("DERPY.md", files["START-HERE.md"])

    def test_inbox(self):
        v = ho.bus_view(sb.fold(self.bus.entries()))
        text = ho.inbox(v, "chatgpt")
        w1, w2, w3 = self.items
        self.assertIn("Yours:\n  %s [claimed]" % w1, text)
        self.assertIn(w3, text)
        self.assertIn("Hello from Antigravity", text)

    def test_inbox_prints_none_when_yours_is_empty_and_hides_local_only_from_premium(self):
        w_local = sb.post_work(self.bus, "will", "Index local notes", needs_box="any", tier="local",
                               written_at=self.c.at(20))
        v = ho.bus_view(sb.fold(self.bus.entries()))
        codex_ib = ho.inbox(v, "codex")
        self.assertIn("Yours:\n  none\n", codex_ib)
        self.assertNotIn(w_local, codex_ib)
        plan = {r["writer"]: r for r in ho.budget(v, now=T0 + 25 * 60)}
        self.assertNotIn(w_local, plan["codex"]["next_work"])
        # Local residents still see tier=local work in their queue
        res_ib = ho.inbox(v, "residents")
        self.assertIn(w_local, res_ib)

    def test_unsafe_memory_keys_and_escaping_paths_are_rejected(self):
        for bad_key in ("../../escaped", "../outside", "sub/nested", "sub\\nested", "C:drive", ".hidden", ".."):
            bad_rows = [{"key": bad_key, "name": "Bad", "description": "d", "mem_type": "project",
                         "updated": "2026-12-05", "body": "no"}]
            with self.assertRaises(ValueError, msg=bad_key):
                ho.kit_files(bad_rows, ho.empty_view(T0), [], [])
            bad_csv = os.path.join(self.mem, "bad.csv")
            ho.write_rows(bad_rows, ho.MEM_FIELDS, bad_csv)
            sub_kit = os.path.join(self.out, "nested", "kit")
            with self.assertRaises(ValueError, msg=bad_key):
                ho.build(bad_csv, None, sub_kit)
            self.assertFalse(os.path.exists(os.path.join(self.out, "escaped.md")))
            self.assertFalse(os.path.exists(os.path.join(self.out, "nested", "outside.md")))

    def test_cli_allowance_writes_a_memory_row_the_budget_reads(self):
        ho.main(["allowance", "--bus", self.d, "--as", "gemini", "--window-used", "12",
                 "--window-resets", sb.utc(T0 + 3 * 3600)])
        v = ho.bus_view(sb.fold(self.bus.entries()))
        self.assertEqual(v["allowances"]["gemini"]["window_used"], "12")
        f = sb.fold(self.bus.entries())
        self.assertEqual([h for h in f.data["holds"]], [])

    def test_public_rows_hold_no_private_details(self):
        for name in ("playbook.csv", "agents.csv", "essentials.csv", "pools.csv", "family_prefixes.csv"):
            text = ho.read_bytes(os.path.join(ho.ROWS, name)).decode("utf-8")
            for bad in ("@gmail", "learsfool", "Fable credits", "10.77."):
                self.assertNotIn(bad, text)

    def test_rows_are_well_formed(self):
        for name, n in (("playbook.csv", 5), ("agents.csv", 12), ("essentials.csv", 3),
                        ("pools.csv", 14), ("family_prefixes.csv", 3)):
            with open(os.path.join(ho.ROWS, name), newline="", encoding="utf-8") as f:
                for row in csv.reader(f):
                    self.assertEqual(len(row), n, row[:2])
        writers = {r["writer"] for r in ho.read_csv(os.path.join(ho.ROWS, "agents.csv"))}
        pool_writers = {r["writer"] for r in ho.read_csv(os.path.join(ho.ROWS, "pools.csv"))}
        members = {m[0] for m in sb.MEMBERS}
        self.assertLessEqual(writers, members)        # every agent writes under a declared member id
        self.assertLessEqual(pool_writers, members)   # every pool writes under a declared member id


AGY_USAGE_SAMPLE = (
    "Gemini Models\tWeekly Limit Remaining\t56%\t2026-12-19T22:07:41Z\n"
    "Gemini Models\tFive Hour Limit Remaining\t83%\t2026-12-13T23:34:04Z\n"
    "Claude and GPT models\tWeekly Limit Remaining\t100%\t2026-12-20T21:28:48Z\n"
    "Claude and GPT models\tFive Hour Limit Remaining\t100%\t2026-12-14T02:28:48Z\n"
)

AGY_MODELS_SAMPLE = (
    "Fetching available models...\n"
    "gemini-4-carbon-medium\tGemini 4 Carbon (Medium)\n"
    "gemini-4-neon-high\tGemini 4 Neon (High)\n"
    "claude-sonnet-5-5-medium\tClaude Sonnet 5.5 (Medium)\n"
    "claude-opus-5-5-high\tClaude Opus 5.5 (High)\n"
)

GEMINI_LIST_SAMPLE = (
    "Available Gemini Models:\n\n"
    "auto (Auto)\n"
    "  Description: Let Gemini CLI decide\n\n"
    "gemini-2.5-pro (gemini-2.5-pro)\n"
    "  Context limit: 1,048,576 input tokens\n"
    "gemini-3.5-flash (gemini-3.5-flash)\n"
)


class IndependentPools(unittest.TestCase):
    def test_model_family_uses_actual_model_and_longest_prefix_wins(self):
        self.assertEqual(ho.model_family("claude-sonnet-5-5-medium", "google"), "claude")
        self.assertEqual(ho.model_family("anthropic/claude-opus-5-5-high"), "claude")
        self.assertEqual(ho.model_family("gemini-4-carbon-medium"), "google")
        self.assertEqual(ho.model_family("o3"), "openai")
        self.assertEqual(ho.model_family("gpt-5-codex"), "openai")
        self.assertEqual(ho.model_family("gpt-oss:120b"), "open-models")
        # Even if shorter prefix comes first in input rows, longest prefix must win
        scrambled = [{"prefix": "gpt-", "family": "openai"}, {"prefix": "gpt-oss", "family": "open-models"}]
        self.assertEqual(ho.model_family("gpt-oss:20b", prefixes=scrambled), "open-models")
        self.assertEqual(ho.model_family("gpt-4.1", prefixes=scrambled), "openai")

    def test_parse_agy_usage_converts_remaining_to_used(self):
        b = ho.parse_agy_usage(AGY_USAGE_SAMPLE)
        self.assertEqual(b["Gemini Models"]["week_used"], "44")
        self.assertEqual(b["Gemini Models"]["window_used"], "17")
        self.assertEqual(b["Gemini Models"]["window_resets"], "2026-12-13T23:34:04Z")
        self.assertEqual(b["Claude and GPT models"]["week_used"], "0")
        self.assertEqual(b["Claude and GPT models"]["window_used"], "0")
        self.assertEqual(b["Claude and GPT models"]["week_resets"], "2026-12-20T21:28:48Z")

    def test_codex_meter_selects_named_limit_and_reports_only_quota_windows(self):
        row = next(row for row in ho.read_csv(os.path.join(ho.ROWS, "pools.csv"))
                   if row["pool"] == "codex-openai")
        short = {"usedPercent": 20, "windowDurationMins": 300, "resetsAt": int(T0) + 3600}
        week = {"usedPercent": 40, "windowDurationMins": 10080}
        snapshot = {"limitId": "codex", "primary": week, "secondary": short,
                    "planType": "synthetic-plan", "credits": {"balance": "synthetic-credit"}}
        result = {"rateLimits": {"limitId": "other", "primary": short},
                  "rateLimitsByLimitId": {"codex": snapshot, "other": {"primary": short}}}
        pools = ho.discover_pools(pool_rows=[row], now=T0, which=lambda _: "/fake/codex",
                                  codex_meter=lambda _: result)
        self.assertEqual(len(pools), 1)
        pool = pools[0]
        self.assertTrue(pool["live_metered"])
        self.assertEqual(pool["allowance"], {
            "window_hours": "5.0", "window_used": "20", "window_resets": sb.utc(T0 + 3600),
            "week_used": "40", "reported_at": sb.utc(T0),
            "check_with": "Codex App Server account/rateLimits/read",
        })
        self.assertEqual(ho.codex_allowance({"rateLimits": {"primary": week}}, "codex"), {"week_used": "40"})
        self.assertEqual(ho.codex_allowance({"rateLimits": {"primary": week}}, "other"), {})

    def test_codex_failed_live_read_keeps_manual_report_without_republishing_it(self):
        row = next(row for row in ho.read_csv(os.path.join(ho.ROWS, "pools.csv"))
                   if row["pool"] == "codex-openai")
        manual = {"week_used": "60", "reported_at": sb.utc(T0), "check_with": "/status"}
        pools = ho.discover_pools(pool_rows=[row], now=T0, which=lambda _: "/fake/codex",
                                  codex_meter=lambda _: {}, bus_view_data={"allowances": {"codex": manual}})
        self.assertFalse(pools[0]["live_metered"])
        self.assertEqual(pools[0]["allowance"], manual)
        with self.assertRaisesRegex(ValueError, "no live-metered pools"):
            ho.auto_report_allowances(None, "codex", pools=pools)

    def test_parse_models_output_supports_tsv_and_gemini_cli_blocks(self):
        agy_m = ho.parse_models_output(AGY_MODELS_SAMPLE)
        self.assertEqual([m["id"] for m in agy_m], [
            "gemini-4-carbon-medium", "gemini-4-neon-high",
            "claude-sonnet-5-5-medium", "claude-opus-5-5-high",
        ])
        self.assertEqual([m["family"] for m in agy_m], ["google", "google", "claude", "claude"])
        gem_m = ho.parse_models_output(GEMINI_LIST_SAMPLE)
        self.assertEqual([m["id"] for m in gem_m], ["gemini-2.5-pro", "gemini-3.5-flash"])

    def test_single_antigravity_install_unlocks_two_independent_frontier_families(self):
        calls = []

        def fake_which(name):
            return "/usr/bin/agy" if name == "agy" else None

        def fake_runner(argv, timeout=15):
            calls.append(tuple(argv))
            if argv[-1] == "usage":
                return 0, AGY_USAGE_SAMPLE, ""
            if argv[-1] == "models":
                return 0, AGY_MODELS_SAMPLE, ""
            return 1, "", "unexpected"

        def fail_http(url, timeout=1.5):
            raise OSError("no local ollama")

        now = sb.parse_time("2026-12-13T21:30:00Z")
        pools = ho.discover_pools(now=now, runner=fake_runner, which=fake_which, http_get=fail_http)
        by_id = {p["pool"]: p for p in pools}
        self.assertTrue(by_id["agy-gemini"]["available"])
        self.assertTrue(by_id["agy-claude-gpt"]["available"])
        self.assertFalse(by_id["codex-openai"]["available"])
        self.assertEqual(by_id["agy-gemini"]["families"], ["google"])
        self.assertEqual(by_id["agy-claude-gpt"]["families"], ["claude"])
        self.assertEqual(by_id["agy-gemini"]["window_used"], "17")
        self.assertEqual(by_id["agy-claude-gpt"]["window_used"], "0")
        self.assertEqual(by_id["agy-claude-gpt"]["headroom"], 100.0)
        # Cached: `agy models` and `agy usage` each ran only once across both pools
        self.assertEqual(len(calls), 2)

        summary = ho.pool_summary(pools)
        self.assertTrue(summary["cross_family_ready"])
        self.assertEqual(summary["frontier_families"], ["claude", "google"])
        self.assertEqual(summary["recommended_overflow"], "agy-claude-gpt")
        self.assertEqual(len(summary["single_cli_multi_pool"]), 1)

    def test_auto_allowance_writes_secondary_pool_and_budget_overflows_within_box(self):
        d, bus, c, _ = live_like_bus()
        mem = tempfile.mkdtemp()
        out = tempfile.mkdtemp()
        try:
            for k, v_text in MEMDIR_FILES.items():
                write(os.path.join(mem, k), v_text)
            memcsv = os.path.join(mem, "memory.csv")
            ho.write_rows(ho.snapshot(mem), ho.MEM_FIELDS, memcsv)

            exhausted_gemini_usage = (
                "Gemini Models\tWeekly Limit Remaining\t40%\t2026-12-10T20:00:00Z\n"
                "Gemini Models\tFive Hour Limit Remaining\t8%\t2026-12-04T23:00:00Z\n"
                "Claude and GPT models\tWeekly Limit Remaining\t100%\t2026-12-11T20:00:00Z\n"
                "Claude and GPT models\tFive Hour Limit Remaining\t100%\t2026-12-05T01:00:00Z\n"
            )
            pools = ho.discover_pools(
                now=T0 + 10 * 60,
                which=lambda n: "/usr/bin/agy" if n == "agy" else None,
                runner=lambda argv, timeout=15: (
                    (0, exhausted_gemini_usage, "") if argv[-1] == "usage" else (0, AGY_MODELS_SAMPLE, "")
                ),
                http_get=lambda u, t=1.5: (_ for _ in ()).throw(OSError("off")),
            )
            written = ho.auto_report_allowances(bus, "gemini", pools=pools, reported_at=c.at(12))
            self.assertEqual([w["pool"] for w in written], ["agy-gemini", "agy-claude-gpt"])

            v = ho.bus_view(sb.fold(bus.entries()))
            self.assertEqual(v["allowances"]["gemini"]["window_used"], "92")
            self.assertEqual(v["pool_allowances"]["agy-claude-gpt"]["window_used"], "0")

            plan = {r["agent"]: r for r in ho.budget(v, now=T0 + 15 * 60)}
            self.assertEqual(plan["antigravity"]["verdict"], "HANDOFF")
            self.assertEqual(plan["agy-claude-gpt"]["verdict"], "STEADY")
            self.assertEqual(plan["agy-claude-gpt"]["headroom"], 100.0)
            # Overflow hands directly to the untouched 100%-headroom independent pool!
            self.assertEqual(plan["antigravity"]["hand_to"], "agy-claude-gpt")

            files = ho.build(memcsv, d, out)
            self.assertNotIn("pool-agy-claude-gpt-allowance", files["memory/index.md"])
            self.assertIn("agy-claude-gpt", files["STATE.md"])
        finally:
            for p in (d, mem, out):
                shutil.rmtree(p)

    def test_fanout_enforces_cross_family_guard_and_safe_shell_free_argv(self):
        now = sb.parse_time("2026-12-13T21:30:00Z")
        mixed_models = AGY_MODELS_SAMPLE + "gpt-5\tGPT-5\n"
        pools = ho.discover_pools(
            now=now,
            which=lambda n: "/usr/bin/agy" if n == "agy" else None,
            runner=lambda argv, timeout=15: (
                (0, AGY_USAGE_SAMPLE, "") if argv[-1] == "usage" else (0, mixed_models, "")
            ),
            http_get=lambda u, t=1.5: (_ for _ in ()).throw(OSError("off")),
        )
        # Explicit request for a google pool while excluding google must raise ValueError
        with self.assertRaises(ValueError):
            ho.select_fanout_targets(pools, requested_pools=["agy-gemini"], exclude_family="google")

        # Automatic cross-family pick for a Gemini author selects agy-claude-gpt (family=claude)
        picked = ho.select_fanout_targets(pools, exclude_family="google", pick_best=1)
        self.assertEqual(len(picked), 1)
        self.assertEqual(picked[0]["pool"], "agy-claude-gpt")
        self.assertEqual(picked[0]["family"], "claude")

        # If claude is excluded on a pool that also carries gpt-5, it pivots to the openai model!
        pivoted = ho.select_fanout_targets(pools, requested_pools=["agy-claude-gpt"], exclude_family="claude")
        self.assertEqual(pivoted[0]["model"], "gpt-5")
        self.assertEqual(pivoted[0]["family"], "openai")

        # Prompt with hostile shell metacharacters stays a single untouched argv element
        seen_argv = []
        hostile_prompt = "Check $(whoami); rm -rf / & calc.exe | echo 'pwn'"
        res = ho.run_fanout(
            hostile_prompt, pools=pools, exclude_family="google", pick_best=1,
            runner=lambda argv, timeout=120: (seen_argv.append(argv) or (0, "VERIFIED_OK\n", "")),
        )
        self.assertEqual(len(seen_argv), 1)
        self.assertIn(hostile_prompt, seen_argv[0])
        self.assertEqual(res[0]["family"], "claude")
        self.assertEqual(res[0]["output"], "VERIFIED_OK")
        self.assertEqual(res[0]["sha256"], ho.sha(b"VERIFIED_OK"))

    def test_cross_family_review_edge_cases(self):
        # 1. Bare o1 and o4 aliases inside a claude-default pool must resolve to openai, never claude
        self.assertEqual(ho.model_family("o1", "claude"), "openai")
        self.assertEqual(ho.model_family("o4", "claude"), "openai")
        self.assertEqual(ho.model_family("olmo-3:32b", "claude"), "open-models")

        # 2. Unrecognized window kind in agy usage must not create a phantom bucket blocking bus fallback
        self.assertEqual(ho.parse_agy_usage("Gemini Models\tMonthly Limit Remaining\t40%\t2026-12-31T00:00:00Z\n"), {})

        # 3. Embedded placeholder substitution is single-pass (prompt text `{model}` is preserved verbatim)
        argv = ho.build_invoke_argv("/bin/tool", "--prompt={prompt} --m={model}", "inspect {model} literal", "sonnet")
        self.assertEqual(argv, ["/bin/tool", "--prompt=inspect {model} literal", "--m=sonnet"])

        # 4. auto_report_allowances refuses to re-stamp manual bus-fallback allowances as live readings
        d, bus, _, _ = live_like_bus()
        try:
            v = ho.bus_view(sb.fold(bus.entries()))
            pools = ho.discover_pools(
                now=T0 + 10 * 60,
                which=lambda n: "/usr/bin/codex" if n == "codex" else None,
                runner=lambda argv, timeout=15: (1, "", ""),
                http_get=lambda u, t=1.5: (_ for _ in ()).throw(OSError("off")),
                bus_view_data=v,
            )
            codex_pool = next(p for p in pools if p["pool"] == "codex-openai")
            self.assertEqual(codex_pool["window_used"], "20")
            self.assertFalse(codex_pool["live_metered"])
            with self.assertRaises(ValueError):
                ho.auto_report_allowances(bus, "codex", pools=pools)
        finally:
            shutil.rmtree(d)

        # 5. Local Ollama pool uses HTTP /api/generate without requiring a TTY or local CLI binary
        local_pools = ho.discover_pools(
            now=T0,
            which=lambda n: None,
            runner=lambda argv, timeout=15: (1, "", ""),
            http_get=lambda u, t=1.5: json.dumps({"models": [{"name": "qwen2.5:3b"}, {"name": "gpt-oss:20b"}]}),
        )
        local_res = ho.run_fanout(
            "hello local", pools=local_pools, requested_pools=["ollama-local"],
            model_overrides={"ollama-local": "gpt-oss:20b"},
            http_generate=lambda url, model, prompt, timeout=120: (0, "LOCAL_OK:" + model, ""),
        )
        self.assertEqual(local_res[0]["family"], "open-models")
        self.assertEqual(local_res[0]["output"], "LOCAL_OK:gpt-oss:20b")


if __name__ == "__main__":
    unittest.main(verbosity=1)
