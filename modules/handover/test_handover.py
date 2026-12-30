# SPDX-License-Identifier: Apache-2.0
"""Tests for the handover kit and budget. Run: python modules/handover/test_handover.py"""
import csv
import json
import os
import re
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import handover as ho  # noqa: E402


def _private_terms():
    """Patterns from the private screen file (DERPY_PRIVATE_SCREEN, columns id,pattern,reason), if this box has one."""
    p = os.environ.get("DERPY_PRIVATE_SCREEN", "")
    if not p or not os.path.exists(p):
        return []
    with open(p, newline="", encoding="utf-8") as f:
        return [re.compile(r["pattern"], re.I) for r in csv.DictReader(f)]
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

    def test_p71_ho02_a_week_that_has_reset_is_stale(self):
        for used in ("95", "50"):   # was HANDOFF at 95%, SPEND at 50% with 100% of the week "gone"
            a = self.a(window_used="10", window_resets=sb.utc(T0 + 4 * 3600), week_used=used,
                       week_resets=sb.utc(T0 - 60))
            self.assertEqual(ho.advise(a, T0)[0], "STALE", used)

    def test_p71_ho02_bad_numbers_never_read_as_steady_or_crash(self):
        for bad in ("nan", "NaN", "inf", "-inf", "-5"):
            self.assertIsNone(ho.pct(bad), bad)
            self.assertEqual(ho.advise(self.a(window_used=bad, window_resets=sb.utc(T0 + 4 * 3600)), T0)[0],
                             "UNKNOWN", bad)
        self.assertEqual(ho.pct("120"), 100.0)
        self.assertEqual(ho.pct("40%"), 40.0)
        for bad in ("abc", "0", "-1", "nan", "inf"):
            v, why = ho.advise(self.a(window_used="40", window_hours=bad, window_resets=sb.utc(T0 + 4 * 3600)), T0)
            self.assertEqual(v, "UNKNOWN", bad)
            self.assertIn("window_hours", why)
        self.assertEqual(ho.advise(self.a(window_used="40", window_hours="",
                                          window_resets=sb.utc(T0 + 4 * 3600)), T0)[0], "STEADY")

    def test_p71_ho02_check_with_cannot_overwrite_the_numbers(self):
        for bad in ("Settings; window_used=0; week_used=0", "line\nwindow_used=0", "cr\rx"):
            with self.assertRaises(ValueError, msg=bad):
                ho.allowance_body(window_used="92", week_used="95", check_with=bad)
        self.assertEqual(ho.parse_allowance("window_used=92; week_used=95; check_with=S; window_used=0; week_used=0"),
                         {"window_used": "92", "week_used": "95", "check_with": "S"})
        body = ho.allowance_body(window_used="92", check_with="Settings > Usage (a=b)")
        self.assertEqual(ho.parse_allowance(body)["check_with"], "Settings > Usage (a=b)")

    def test_p71_ho02_handoff_goes_to_a_spending_agent_before_a_slow_one(self):
        d, bus, c, _items = live_like_bus()
        try:
            # codex: 5% of the window used but the week is far over pace (SLOW), with more raw headroom than antigravity
            codex = ho.allowance_body(window_hours="5", window_used="5", window_resets=sb.utc(T0 + 4 * 3600),
                                      week_used="50", week_resets=sb.utc(T0 + 6 * 86400), reported_at=c.at(8))
            sb.remember(bus, "codex", "allowance", codex, "reference", "usage", written_at=c.at(8))
            gem = ho.allowance_body(window_hours="5", window_used="70", window_resets=sb.utc(T0 + 30 * 60),
                                    reported_at=c.at(8))
            sb.remember(bus, "gemini", "allowance", gem, "reference", "usage", written_at=c.at(8))
            claude = ho.allowance_body(window_hours="5", window_used="90", window_resets=sb.utc(T0 + 3600),
                                       reported_at=c.at(8))
            sb.remember(bus, "cloud", "allowance", claude, "reference", "usage", written_at=c.at(8))   # claude writes as cloud
            v = ho.bus_view(sb.fold(bus.entries()))
            plan = {r["agent"]: r for r in ho.budget(v, now=T0 + 10 * 60)}
            self.assertEqual(plan["codex"]["verdict"], "SLOW")
            self.assertEqual(plan["antigravity"]["verdict"], "SPEND")
            self.assertGreater(plan["codex"]["headroom"], plan["antigravity"]["headroom"])
            self.assertEqual(plan["claude"]["verdict"], "HANDOFF")
            self.assertEqual(plan["claude"]["hand_to"], "antigravity")
        finally:
            shutil.rmtree(d)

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
        import csv as _csv                                # the archetypes come from modules/archetypes rows
        lock = os.path.join(ho.HERE, "..", "archetypes", "rows", "lock.csv")
        with open(lock, newline="", encoding="utf-8") as f:
            for r in _csv.DictReader(f):
                (self.assertIn if r["status"] == "locked" else self.assertNotIn)("**%s**" % r["archetype"].capitalize(), text)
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

    def test_p71_ho01_direct_message_stays_out_of_homeless_and_outsider_inboxes(self):
        sb.say(self.bus, "cloud", "Private note for codex only", to="member:codex", written_at=self.c.at(21))
        v = ho.bus_view(sb.fold(self.bus.entries()))
        self.assertIn("Private note for codex only", ho.inbox(v, "codex"))
        for who in ("outsider-nobody-registered", "chatgpt", "gemini"):
            ib = ho.inbox(v, who)
            self.assertNotIn("Private note for codex only", ib, who)
            self.assertIn("Hello from Antigravity", ib, who)  # the green commons still reaches everyone
        homeless = dict(v["members"].get("member:chatgpt", {}))
        homeless.pop("home", None)
        v["members"]["member:chatgpt"] = homeless
        self.assertNotIn("Private note for codex only", ho.inbox(v, "chatgpt"))

    def test_p71_ho04_reserved_and_colliding_memory_keys_are_rejected(self):
        row = {"name": "n", "description": "d", "mem_type": "project", "updated": "2026-12-05", "body": "b"}
        for bad in ("index", "Index", "INDEX", "CON", "con", "nul.txt", "COM1", "lpt9", "AUX", "PRN", "trail.", "trail "):
            with self.assertRaises(ValueError, msg=bad):
                ho.kit_files([dict(row, key=bad)], ho.empty_view(T0), [], [])
        for ok in ("console", "COM0", "indexer", "conan", "my.notes"):
            ho.kit_files([dict(row, key=ok)], ho.empty_view(T0), [], [])
        with self.assertRaises(ValueError):
            ho.kit_files([dict(row, key="Desk"), dict(row, key="desk")], ho.empty_view(T0), [], [])
        files = ho.kit_files([dict(row, key="MEMORY", body="Standing rule: keep me")], ho.empty_view(T0), [], [])
        self.assertIn("Standing rule: keep me", files["memory/index.md"])

    def test_p71_ho04_bom_and_crlf_inputs_parse_like_plain_ones(self):
        plain = MEMDIR_FILES["switchboard.md"]
        want = ho.parse_memory_file("switchboard.md", plain)
        for text in (chr(0xFEFF) + plain, plain.replace("\n", "\r\n"), chr(0xFEFF) + plain.replace("\n", "\r\n")):
            self.assertEqual(ho.parse_memory_file("switchboard.md", text), want)
        p = os.path.join(self.mem, "bom.csv")
        ho.write_rows([dict(want)], ho.MEM_FIELDS, p)
        with open(p, "rb") as f:
            raw = f.read()
        with open(p, "wb") as f:
            f.write(b"\xef\xbb\xbf" + raw)
        back = ho.read_csv(p)
        self.assertEqual(back[0]["key"], "switchboard")

    def test_p71_ho04_agents_csv_names_the_adapter_the_kit_writes(self):
        files = ho.kit_files([], ho.empty_view(T0), [], ho.read_csv(os.path.join(ho.ROWS, "agents.csv")))
        for r in ho.read_csv(os.path.join(ho.ROWS, "agents.csv")):
            for path in re.findall(r"kit/(adapters/[\w.-]+\.md)", " ".join(r.values())):
                self.assertIn(path, files, r["agent"])

    def test_p71_hown01_keys_windows_cannot_name_a_file_are_refused(self):
        # antigravity HO-WIN-01: these passed check_memory_key and crashed build() with OSError 22 on NTFS
        row = {"name": "n", "description": "d", "mem_type": "project", "updated": "2026-12-05", "body": "b"}
        for c in '<>"|?*' + chr(1) + "\t\n" + chr(31):
            bad = "a" + c + "b"
            with self.assertRaises(ValueError, msg=repr(bad)):
                ho.check_memory_key(bad)
            with self.assertRaises(ValueError, msg=repr(bad)):
                ho.kit_files([dict(row, key=bad)], ho.empty_view(T0), [], [])
        for ok in ("a-b", "a_b", "a b", "a+b", "a(b)", "caf" + chr(0xE9)):
            self.assertEqual(ho.check_memory_key(ok), ok)

    def test_p71_ho03_a_rival_that_wrote_after_the_claim_drops_out_while_others_settle(self):
        # antigravity HO-M01: partly settled. One rival has written since the claim, the rest haven't: the claim
        # still settles, and it waits on the rest only.
        w4 = sb.post_work(self.bus, "cloud", "Fix one gap", tier="premium", written_at=self.c.at(9))
        sb.change(self.bus, "codex", w4, [("owner", "member:codex"), ("status", "claimed")], written_at=self.c.at(10))
        f, e = self.assert_waits_agree(w4)
        before = [w for w, _ in ho.waiting_on(f, e)]
        self.assertGreaterEqual(len(before), 2, before)
        first, rest = before[0], before[1:]
        sb.say(self.bus, first, "seen", written_at=self.c.at(11))
        f, e = self.assert_waits_agree(w4)
        self.assertEqual(sb.claim_state(f, e), "settling")
        self.assertEqual([w for w, _ in ho.waiting_on(f, e)], rest)

    def assert_waits_agree(self, wid):
        f = sb.fold(self.bus.entries())
        e = sb.current(f)[wid]
        self.assertEqual(bool(ho.waiting_on(f, e)), sb.claim_state(f, e) == "settling",
                         (sb.claim_state(f, e), ho.waiting_on(f, e)))
        return f, e

    def test_p71_ho03_box_claim_with_no_rival_waits_on_nobody(self):
        # claim_state settles a claim only its own box could make at once; waiting_on used to name argon anyway
        wid = sb.post_work(self.bus, "will", "on the sandbox", "box:sandbox", written_at=self.c.at(9))
        sb.publish(self.bus, "argon", [], written_at=self.c.at(9.5))    # active elsewhere, nothing after the claim
        sb.change(self.bus, "steward", wid, [("owner", "member:steward"), ("status", "claimed")],
                  written_at=self.c.at(10))
        f, e = self.assert_waits_agree(wid)
        self.assertEqual(e["owner"], "member:steward")
        self.assertEqual(sb.claim_state(f, e), "settled")
        self.assertEqual(ho.waiting_on(f, e), [])
        self.assertNotIn(wid, ho.bus_view(f)["waits"])

    def test_p71_ho03_a_rival_file_in_the_same_second_is_placed_after_the_claim(self):
        w4 = sb.post_work(self.bus, "cloud", "Fix one gap", tier="premium", written_at=self.c.at(9))
        sb.change(self.bus, "codex", w4, [("owner", "member:codex"), ("status", "claimed")], written_at=self.c.at(10))
        sb.say(self.bus, "gemini", "same second, after the claim", written_at=self.c.at(10))
        for w in ("cloud", "chatgpt"):
            sb.say(self.bus, w, "seen", written_at=self.c.at(11))
        f, e = self.assert_waits_agree(w4)
        self.assertEqual(sb.claim_state(f, e), "settled")
        self.assertEqual(ho.waiting_on(f, e), [])

    def test_p71_ho03_a_claim_without_an_owner_time_waits_on_nobody(self):
        f = sb.fold(self.bus.entries())
        for ent in ({"owner": "member:codex"}, {"owner": "member:codex", "_since": {}}, {"_since": {"owner": "x"}}):
            self.assertEqual(sb.claim_state(f, ent), "")
            self.assertEqual(ho.waiting_on(f, ent), [])

    def test_cli_allowance_refuses_a_value_that_would_inject_keys(self):
        with self.assertRaises(SystemExit):
            ho.main(["allowance", "--bus", self.d, "--as", "gemini", "--window-used", "92", "--week-used", "95",
                     "--check-with", "Settings; window_used=0; week_used=0"])
        self.assertNotIn("gemini", ho.bus_view(sb.fold(self.bus.entries()))["allowances"])

    def test_cli_allowance_writes_a_memory_row_the_budget_reads(self):
        ho.main(["allowance", "--bus", self.d, "--as", "gemini", "--window-used", "12",
                 "--window-resets", sb.utc(T0 + 3 * 3600)])
        v = ho.bus_view(sb.fold(self.bus.entries()))
        self.assertEqual(v["allowances"]["gemini"]["window_used"], "12")
        f = sb.fold(self.bus.entries())
        self.assertEqual([h for h in f.data["holds"]], [])

    def test_public_rows_hold_no_private_details(self):
        for name in ("playbook.csv", "agents.csv", "essentials.csv"):
            text = ho.read_bytes(os.path.join(ho.ROWS, name)).decode("utf-8")
            # No email addresses; terms that must never be published come from a private file on team boxes.
            self.assertIsNone(re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", text), name)
            for rx in _private_terms():
                self.assertIsNone(rx.search(text), name)

    def test_rows_are_well_formed(self):
        for name, n in (("playbook.csv", 5), ("agents.csv", 12), ("essentials.csv", 3)):
            with open(os.path.join(ho.ROWS, name), newline="", encoding="utf-8") as f:
                for row in csv.reader(f):
                    self.assertEqual(len(row), n, row[:2])
        writers = {r["writer"] for r in ho.read_csv(os.path.join(ho.ROWS, "agents.csv"))}
        members = {m[0] for m in sb.MEMBERS}
        self.assertLessEqual(writers, members)   # every agent writes under a declared member id


if __name__ == "__main__":
    unittest.main(verbosity=1)
