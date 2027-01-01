"""Majordomo route tests. Every fault here is injected (SIMULATED); the real dispatch is the witness on a box."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent.parent / "installer"))
import majordomo as M  # noqa: E402

PAUSED_RISK = "Paused. Check whether the earlier action happened before retrying."
ALL = ["claude", "codex", "antigravity"]


class Clock:
    def __init__(self):
        self.t = 1_800_000_000.0

    def __call__(self):
        return self.t


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.clock = Clock()
        self.md = M.Majordomo(Path(self.tmp.name) / "m.db", box="derpy", clock=self.clock)
        self.n = 0

    def tearDown(self):
        self.md.close()
        self.tmp.cleanup()

    def owner(self, ev, duty="d1", **kw):
        self.n += 1
        return self.md.apply(dict(kw, sender="owner", duty=duty, event=ev, cmd_id="o%d" % self.n), "owner")

    def worker(self, who, ev, duty="d1", ticket=None, cmd_id=None, **kw):
        self.n += 1
        d = self.md.duty(duty)
        return self.md.apply(dict(kw, sender=who, duty=duty, event=ev, cmd_id=cmd_id or "w%d" % self.n,
                                  ticket=str(d["gen"] if ticket is None else ticket)), "worker")

    def lose(self, duty="d1", **kw):
        self.n += 1
        return self.md.apply(dict(sender="monitor:derpy", duty=duty, event="lost", cmd_id="l%d" % self.n,
                                  **(kw or {"reason": "exhausted", "allowance": "claude-weekly"})), "monitor",
                             "SIMULATED")

    def start(self, cls="review"):
        self.owner("appoint", lead="claude", task_class=cls)
        self.worker("claude", "checkpoint", cp="3", next_step="check links")


class Receipts(Base):
    def test_disconnect_and_new_grace(self):
        self.start()
        self.clock.t += 1300
        self.md.tick(ALL)
        self.assertEqual("codex", self.md.duty("d1")["holder"])
        self.worker("codex", "accept")
        self.clock.t += 5
        self.assertEqual([], self.md.tick(ALL))

    def test_freeze(self):
        self.start()
        self.worker("claude", "uncertain")
        self.clock.t += 1500
        self.assertEqual([], self.md.tick(ALL))
        self.owner("reconcile", happened="not_happened", evidence_sha256="a"*64)
        self.assertEqual([], self.md.tick(ALL))
        self.lose()
        self.md.tick(ALL)
        self.owner("pause")
        self.clock.t += 1500
        self.assertEqual([], self.md.tick(ALL))
        self.owner("resume")
        self.assertEqual([], self.md.tick(ALL))

    def test_reset_time_and_return(self):
        self.assertFalse(M._passed("2026-12-29T12:00:00-05:00", 1798549200))
        self.assertFalse(M._passed("2026-12-29T12:00:00", 2e9))
        self.start()
        stamp = "2029-12-29T12:00:00.500Z"
        Path(self.tmp.name, "wake-claude.log").write_text("weekly limit reached, resets at " + stamp + ".", "utf-8")
        self.assertEqual(stamp, M.read_signals(self.tmp.name, ALL, 0)["claude"]["reset"])
        stamp = "2029-12-29T12:00:00Z"
        Path(self.tmp.name, "wake-claude.log").write_text("weekly limit reached, resets at " + stamp, "utf-8")
        self.md.tick(ALL, signals=M.read_signals(self.tmp.name, ALL, 0))
        self.assertIn(stamp, self.md.duty("d1")["exhausted"])
        self.owner("reassign", lead="claude")
        self.assertEqual("{}", self.md.duty("d1")["exhausted"])

    def test_worker_input(self):
        self.start()
        with self.assertRaises(M.Refused) as err:
            self.worker("claude", "progress", cp="oops")
        self.assertEqual("invalid_cp", err.exception.code)
        self.worker("claude", "progress", cp=4, fail_before_commit="yes")
        p = Path(self.tmp.name)
        (p / "00.json").mkdir()
        (p / "wake-claude.log").write_text("quota exceeded\n2026-12-29 wake ok", "utf-8")
        self.assertEqual({}, M.read_signals(p, ALL, 0))
        for n in range(2):
            (p / "01.json").write_text("{}", "utf-8")
            self.assertEqual(1, len(M.read_inbox(self.md, p)))
        self.assertEqual(2, len(list((p / "refused").glob("*.receipt.json"))))

    def test_retry_returns_original_receipt_and_conflict_is_refused(self):
        self.start()
        a = self.worker("claude", "checkpoint", cmd_id="same", cp="4")
        b = self.worker("claude", "checkpoint", cmd_id="same", cp="4")
        self.assertTrue(b["duplicate"] and b["recovered_receipt"])
        self.assertEqual(a["cp"], b["cp"])
        with self.assertRaises(M.Refused) as e:
            self.worker("claude", "checkpoint", cmd_id="same", cp="9")
        self.assertEqual(e.exception.code, "conflict_reuse")
        self.assertEqual(self.md.duty("d1")["cp"], 4)

    def test_injected_fault_rolls_back_everything(self):
        self.md.test_faults = True
        self.start()
        before = self.md.db.execute("select count(*) from notice").fetchone()[0]
        with self.assertRaises(M.Refused):
            self.owner("pause", fail_before_commit="yes")
        self.assertEqual(self.md.duty("d1")["paused"], 0)
        self.assertEqual(self.md.db.execute("select count(*) from notice").fetchone()[0], before)

    def test_roles_are_fenced(self):
        self.start()
        with self.assertRaises(M.Refused) as e:
            self.md.apply(dict(sender="codex", duty="d1", event="pause", cmd_id="x"), "worker")
        self.assertEqual(e.exception.status, 403)


class Recovery(Base):
    def test_lost_offer_expire_fallback_progress_handback(self):
        self.start()
        self.lose()
        r = self.md.tick(ALL)
        d = self.md.duty("d1")
        self.assertEqual((d["state"], d["holder"]), ("offered", "codex"))      # claude's allowance is out
        self.assertIn("thin evidence", r[0]["notice"] + self.md.duty("d1")["last"])
        self.clock.t += 901                                                   # review ack_s is 900
        self.md.tick(ALL)
        self.assertEqual(self.md.duty("d1")["state"], "waiting")
        self.md.tick(ALL)
        d = self.md.duty("d1")
        self.assertEqual(d["holder"], "antigravity")                          # never back to failed codex
        g = d["gen"]
        self.worker("antigravity", "accept")
        lr = self.worker("antigravity", "load")
        self.assertEqual(lr["label"], "")                                     # loaded is not resumed
        with self.assertRaises(M.Refused) as e:                               # delayed write from the old lead
            self.worker("claude", "checkpoint", ticket=g - 3, cp="3")
        self.assertEqual(e.exception.code, "stale_generation")
        with self.assertRaises(M.Refused):                                    # progress must pass the checkpoint
            self.worker("antigravity", "progress", cp="3")
        p = self.worker("antigravity", "progress", cp="4")
        self.assertEqual((p["label"], p["state"]), ("RESUMED", "covering"))
        with self.assertRaises(M.Refused):                                    # cooldown stops bouncing
            self.md.apply(dict(sender="monitor:derpy", duty="d1", event="available", cmd_id="a0"), "monitor")
        self.clock.t += 1201
        self.md.apply(dict(sender="monitor:derpy", duty="d1", event="available", cmd_id="a1"), "monitor")
        with self.assertRaises(M.Refused):
            self.worker("antigravity", "handback")                            # only the lead takes it back
        h = self.worker("claude", "handback")
        d = self.md.duty("d1")
        self.assertEqual((d["state"], d["holder"], d["cp"]), ("active", "claude", 4))
        self.assertIn("Nothing was repeated", h["notice"])

    def test_late_timeout_after_acceptance_is_refused(self):
        self.start()
        self.lose()
        self.md.tick(ALL)
        self.worker("codex", "accept")
        with self.assertRaises(M.Refused):
            self.md.apply(dict(sender="monitor:derpy", duty="d1", event="expired", cmd_id="e",
                               ticket=str(self.md.duty("d1")["gen"])), "monitor")
        self.assertEqual(self.md.duty("d1")["state"], "accepted")

    def test_shared_quota_rules_out_every_route_on_it(self):
        self.start()
        self.lose()
        c, why = self.md.candidates(self.md.duty("d1"), ALL)
        self.assertNotIn("claude", [x["app"] for x in c])
        self.assertTrue(any("claude-weekly exhausted" in w for w in why))

    def test_no_eligible_local_says_so_and_retries_on_reset(self):
        self.start()
        self.lose(reason="exhausted", allowance="claude-weekly", reset="2027-01-01T00:00:00Z")
        self.md.tick(["claude"])
        d = self.md.duty("d1")
        self.assertEqual(d["state"], "stalled")
        self.assertIn("can't continue", d["last"])
        self.clock.t = 1_900_000_000.0                                        # past the recorded reset
        self.md.tick(["claude"])
        self.assertEqual(self.md.duty("d1")["state"], "waiting")
        self.md.tick(["claude"])
        self.assertEqual(self.md.duty("d1")["holder"], "claude")

    def test_unknown_reset_stays_unknown(self):
        self.assertFalse(M._passed("unknown", 2e9))

    def test_manual_pause_beats_recovery(self):
        self.start()
        self.owner("pause")
        self.lose()
        self.md.tick(ALL)
        self.assertEqual(self.md.duty("d1")["state"], "waiting")              # never offered while paused
        self.owner("resume")
        self.md.tick(ALL)
        self.assertEqual(self.md.duty("d1")["state"], "offered")

    def test_new_human_appointment_during_recovery_retires_the_offer(self):
        self.start()
        self.lose()
        self.md.tick(ALL)
        g = self.md.duty("d1")["gen"]
        self.owner("reassign", lead="antigravity")
        with self.assertRaises(M.Refused) as e:
            self.worker("codex", "accept", ticket=g)
        self.assertEqual(e.exception.code, "stale_generation")
        d = self.md.duty("d1")
        self.assertEqual((d["lead"], d["holder"], d["cp"]), ("antigravity", "antigravity", 3))

    def test_disconnect_past_grace_is_lost(self):
        self.start()
        self.clock.t += 600 * 2 + 1                                           # review: 600 s grace, 1 retry
        self.md.tick(ALL)
        self.assertEqual(self.md.duty("d1")["state"], "offered")

    def test_exhaustion_signal_from_wake_log(self):
        self.start()
        Path(self.tmp.name, "wake-claude.log").write_text("Error: weekly limit reached, resets at 10pm", "utf-8")
        sig = M.read_signals(self.tmp.name, ALL, 0)
        self.assertEqual(sig, {"claude": "exhausted"})
        self.md.tick(ALL, signals=sig)
        self.assertEqual(self.md.duty("d1")["holder"], "codex")

    def test_local_only_kind_and_evidence_ranking(self):
        self.owner("appoint", duty="past", lead="antigravity", task_class="witness-chore")
        for i in range(2):
            self.worker("antigravity", "progress", duty="past", cp=str(i + 1))
        self.owner("appoint", lead="claude", task_class="witness-chore")
        self.lose()
        c, _ = self.md.candidates(self.md.duty("d1"), ALL)
        self.assertEqual(c[0]["app"], "antigravity")                          # 2 verified steps beat rank
        self.assertIn("2 verified steps", c[0]["basis"])


class ChallengeExtras(Base):
    """Antigravity's further PR 193 observations."""

    def test_checkpoint_never_goes_backwards_or_moves_while_paused(self):
        self.start()
        with self.assertRaises(M.Refused):
            self.worker("claude", "checkpoint", cp="1")
        self.owner("pause")
        with self.assertRaises(M.Refused):
            self.worker("claude", "checkpoint", cp="5")

    def test_keep_cover_is_not_undone_by_the_next_check(self):
        self.start()
        self.lose(reason="exhausted", allowance="claude-weekly", reset="2027-01-01T00:00:00Z")
        self.md.tick(ALL)
        for ev, kw in (("accept", {}), ("load", {}), ("progress", {"cp": "4"})):
            self.worker("codex", ev, **kw)
        self.clock.t = 1_900_000_000.0
        self.md.tick(ALL)
        self.assertEqual(self.md.duty("d1")["state"], "returning")
        self.worker("codex", "progress", cp="5")                             # the cover finishes its safe step
        self.owner("keep_cover")
        self.clock.t += 5000
        self.worker("codex", "checkpoint", cp="5")                           # still alive, past the cooldown
        self.md.tick(ALL)
        self.assertEqual(self.md.duty("d1")["state"], "covering")


class Notices(Base):
    def test_lost_pause_ack_keeps_the_risk_visible(self):
        self.start()
        self.worker("claude", "begin")
        self.md.apply(dict(sender="monitor:derpy", duty="d1", event="uncertain", cmd_id="u"), "monitor")
        self.owner("pause", cmd_id_hint="p")
        n = self.md.db.execute("select count(*) from notice").fetchone()[0]
        again = self.md.apply(dict(sender="owner", duty="d1", event="pause", cmd_id="o%d" % self.n,
                                   cmd_id_hint="p"), "owner")                # the lost ack, retried
        self.assertTrue(again["duplicate"])
        self.assertEqual(again["notice"], PAUSED_RISK)
        self.assertEqual(self.md.db.execute("select count(*) from notice").fetchone()[0], n)
        with self.assertRaises(M.Refused):
            self.owner("reconcile", happened="happened")                      # evidence required
        r = self.owner("reconcile", happened="happened", cp="4", evidence_sha256="a" * 64)
        self.assertTrue(r["notice"].startswith("Paused. Verified: the earlier action on d1 happened"))
        self.assertTrue(r["notice"].endswith("Pause remains in force."))
        with self.assertRaises(M.Refused):
            self.worker("claude", "progress", cp="5")                         # still paused

    def test_banner_shows_unacknowledged_takeover(self):
        self.start()
        self.lose()
        self.md.tick(ALL)
        self.assertTrue(any("offered" in line for line in self.md.banner()))

    def test_monitor_loss_is_visible(self):
        self.md.tick(ALL)
        self.clock.t += 3600
        self.assertEqual(self.md.supervision_age(), 3600)


class Wiring(Base):
    """connect.py's side: inbox, delivery order, offline outbox, catch-up, the witness's first half."""

    def setUp(self):
        Base.setUp(self)
        import connect
        self.C = connect
        self.sent, self.offline = [], False
        self._say = connect.say

        def fake_say(cfg, home, text, **kw):
            if self.offline:
                raise OSError("link folder unreachable")
            self.sent.append(text)
            return "msg:box-derpy/%d" % len(self.sent)
        connect.say = fake_say
        self._send = connect._send
        connect._send = lambda cfg, home, item, now=None: fake_say(cfg, home, item["text"])
        self.home = Path(self.tmp.name) / "home"
        self.work = Path(self.tmp.name) / "work"
        self.home.mkdir()
        self.work.mkdir()
        self.cfg = {"link_name": "derpy", "wake_apps": ALL}

    def tearDown(self):
        self.C.say = self._say
        self.C._send = self._send
        Base.tearDown(self)

    def test_inbox_refuses_owner_and_applies_worker(self):
        M_, md = self.C.majordomo_open(self.cfg, self.home)
        md.apply(dict(sender="owner", duty="d1", event="appoint", cmd_id="a", lead="codex"), "owner")
        md.close()
        ib = self.work / "majordomo-inbox"
        ib.mkdir()
        (ib / "1.json").write_text(json.dumps({"from": "codex", "duty": "d1", "event": "checkpoint",
                                               "ticket": "1", "cmd_id": "c1", "cp": "2"}), "utf-8-sig")
        (ib / "2.json").write_text(json.dumps({"from": "codex", "role": "owner", "duty": "d1", "event": "pause",
                                               "cmd_id": "p"}), "utf-8")
        self.C.majordomo_tick(self.cfg, self.home, self.work)
        self.assertTrue((ib / "done" / "1.receipt.json").exists())
        self.assertIn("never_come_from_the_inbox", (ib / "refused" / "2.receipt.json").read_text())
        self.assertTrue((self.home / "majordomo-banner.md").exists())

    def test_offline_notices_wait_in_order_then_catch_up(self):
        M_, md = self.C.majordomo_open(self.cfg, self.home)
        md.apply(dict(sender="owner", duty="d1", event="appoint", cmd_id="a", lead="claude"), "owner")
        for i in range(6):
            md.apply(dict(sender="owner", duty="d1", event="pause" if i % 2 == 0 else "resume", cmd_id="p%d" % i),
                     "owner")
        md.close()
        self.offline = True
        r = self.C.majordomo_tick(self.cfg, self.home, self.work)
        self.assertEqual((r["sent"], r["queued"]), (0, 7))
        self.offline = False
        r = self.C.majordomo_tick(self.cfg, self.home, self.work)
        self.assertEqual((r["sent"], r["queued"]), (1, 0))
        self.assertIn("catch-up (7 notices", self.sent[0])

    def test_witness_reports_queued_offer_while_link_is_offline(self):
        self.offline = True
        out = self.C.majordomo_witness(self.cfg, self.home, self.work)
        self.assertIn("queued", out)
        M_, md = self.C.majordomo_open(self.cfg, self.home)
        try:
            w = json.loads(md.db.execute("select v from meta where k='witness'").fetchone()["v"])
            step6 = next(row for row in w["log"] if row["step"] == 6)
            self.assertIn("queued", step6["shown"])
            self.assertFalse(self.sent)
            self.offline = False
            self.C.majordomo_deliver(self.cfg, self.home, self.work, md, M_)
            self.assertEqual(sum("@antigravity you're offered" in s for s in self.sent), 1)
            self.assertEqual(md.outbox(), [])
        finally:
            md.close()

    def test_witness_first_half_posts_a_real_offer(self):
        out = self.C.majordomo_witness(self.cfg, self.home, self.work)
        self.assertIn("offered to antigravity after codex was lost", out)
        self.assertIn("Delivery receipt: link msg:box-derpy/", out)
        offers = [s for s in self.sent if "@antigravity you're offered" in s]
        self.assertEqual(len(offers), 1)
        self.assertFalse(any("@codex you're offered" in s for s in self.sent))
        self.assertIn("waiting for antigravity", self.C.majordomo_witness(self.cfg, self.home, self.work, check=True))
        M_, md = self.C.majordomo_open(self.cfg, self.home)
        w = json.loads(md.db.execute("select v from meta where k='witness'").fetchone()["v"])
        duty = w["duty"]
        g = md.duty(duty)["gen"]
        for ev, extra in (("accept", {}), ("load", {}), ("progress", {"cp": "2"})):
            md.apply(dict(sender="antigravity", duty=duty, event=ev, cmd_id=ev, ticket=str(g), **extra), "worker")
        md.close()
        report = self.C.majordomo_witness(self.cfg, self.home, self.work, check=True, now=2e9)
        self.assertIn("| 10 | LIVE-HOST | active | active |", report)
        self.assertIn("| 7 | LIVE-HOST | rejected |", report)
        self.assertTrue(list((self.work / "team-out" / "Discussions").glob("*majordomo-witness-derpy.md")))


class Challenge(Base):
    """Failing challenge tests against PR 193 (majordomo-route): stale-holder fencing & misleading notices."""

    def setUp(self):
        Base.setUp(self)
        import connect
        self.C = connect
        self.sent = []
        self._say = connect.say

        def fake_say(cfg, home, text, **kw):
            self.sent.append(text)
            return "msg:box-derpy/%d" % len(self.sent)
        connect.say = fake_say
        self._send = connect._send
        connect._send = lambda cfg, home, item, now=None: fake_say(cfg, home, item["text"])
        self.home = Path(self.tmp.name) / "home"
        self.work = Path(self.tmp.name) / "work"
        self.home.mkdir()
        self.work.mkdir()
        self.cfg = {"link_name": "derpy", "wake_apps": ALL}

    def tearDown(self):
        self.C.say = self._say
        self.C._send = self._send
        Base.tearDown(self)

    def _setup_covering_after_exhaustion(self):
        """Lead claude is exhausted (reset unknown), codex expires, antigravity covers at gen=4, cp=2."""
        import time as _time
        t = _time.time()
        M_, md = self.C.majordomo_open(self.cfg, self.home)
        try:
            md.apply(dict(sender="owner", duty="d1", event="appoint", cmd_id="c-app", lead="claude",
                          task_class="witness-chore"), "owner", now=t - 120)
            md.apply(dict(sender="claude", duty="d1", event="checkpoint", cmd_id="c-cp1", ticket="1",
                          cp="1", next_step="step 2"), "worker", now=t - 120)
            md.apply(dict(sender="monitor:derpy", duty="d1", event="lost", cmd_id="c-lost",
                          reason="exhausted", allowance="claude-weekly", reset="unknown"),
                     "monitor", "SIMULATED", now=t - 120)
            md.apply(dict(sender="monitor:derpy", duty="d1", event="offer", cmd_id="c-off1",
                          to="codex", basis="rank 2"), "monitor", now=t - 120)
            md.apply(dict(sender="monitor:derpy", duty="d1", event="expired", cmd_id="c-exp1",
                          ticket="3"), "monitor", "SIMULATED", now=t - 120)
            md.apply(dict(sender="monitor:derpy", duty="d1", event="offer", cmd_id="c-off2",
                          to="antigravity", basis="rank 3"), "monitor", now=t - 120)
            for ev, extra in (("accept", {}), ("load", {}), ("progress", {"cp": "2", "next_step": "step 3"})):
                md.apply(dict(sender="antigravity", duty="d1", event=ev, cmd_id="c-" + ev,
                              ticket="4", **extra), "worker", now=t - 100)
            d = md.duty("d1")
            self.assertEqual((d["state"], d["holder"], d["gen"], d["cp"]), ("covering", "antigravity", 4, 2))
        finally:
            md.close()
        return t

    def test_stale_holder_cannot_hold_active_cover_via_inbox(self):
        """A stale former holder (gen 1) must not be able to place the covering worker on hold via `uncertain`."""
        t = self._setup_covering_after_exhaustion()
        ib = self.work / "majordomo-inbox"
        ib.mkdir()
        (ib / "1-stale-uncertain.json").write_text(json.dumps({
            "from": "claude", "duty": "d1", "event": "uncertain", "ticket": "1", "cmd_id": "stale-u1"
        }), "utf-8")
        (ib / "2-cover-progress.json").write_text(json.dumps({
            "from": "antigravity", "duty": "d1", "event": "progress", "ticket": "4", "cp": "3", "cmd_id": "ag-p3"
        }), "utf-8")
        self.C.majordomo_tick(self.cfg, self.home, self.work, now=t)
        self.assertTrue((ib / "refused" / "1-stale-uncertain.receipt.json").exists(),
                        "stale holder's uncertain command was accepted into done/ instead of refused/")
        self.assertTrue((ib / "done" / "2-cover-progress.receipt.json").exists(),
                        "active covering worker's legitimate progress must not be blocked by stale uncertain")
        M_, md = self.C.majordomo_open(self.cfg, self.home)
        try:
            d = md.duty("d1")
            self.assertEqual((d["risk"], d["cp"], d["holder"]), (0, 3, "antigravity"))
        finally:
            md.close()

    def test_stale_exhausted_lead_cannot_reclaim_via_inbox_available_and_handback(self):
        """A stale exhausted lead carrying an old ticket must not self-trigger available+handback through the inbox."""
        t = self._setup_covering_after_exhaustion()
        ib = self.work / "majordomo-inbox"
        ib.mkdir()
        (ib / "1-stale-available.json").write_text(json.dumps({
            "from": "claude", "duty": "d1", "event": "available", "ticket": "1", "cmd_id": "stale-a1"
        }), "utf-8")
        (ib / "2-stale-handback.json").write_text(json.dumps({
            "from": "claude", "duty": "d1", "event": "handback", "ticket": "1", "cmd_id": "stale-h1"
        }), "utf-8")
        self.C.majordomo_tick(self.cfg, self.home, self.work, now=t)
        M_, md = self.C.majordomo_open(self.cfg, self.home)
        try:
            d = md.duty("d1")
        finally:
            md.close()
        self.assertTrue((ib / "refused" / "1-stale-available.receipt.json").exists(),
                        "stale exhausted lead's inbox available was accepted (state=%s holder=%s exhausted=%s)" % (
                            d["state"], d["holder"], d["exhausted"]))
        self.assertTrue((ib / "refused" / "2-stale-handback.receipt.json").exists(),
                        "stale-ticket handback must be refused")
        self.assertEqual((d["state"], d["holder"]), ("covering", "antigravity"))

    def test_delivered_link_notices_preserve_risk_and_pause_overlay(self):
        """Delivered link notices for pause-while-held and reconcile-while-paused must keep risk/pause visible."""
        M_, md = self.C.majordomo_open(self.cfg, self.home)
        try:
            md.apply(dict(sender="owner", duty="d1", event="appoint", cmd_id="n-app", lead="claude"), "owner")
            md.apply(dict(sender="claude", duty="d1", event="checkpoint", cmd_id="n-cp3", ticket="1", cp="3"), "worker")
            md.apply(dict(sender="claude", duty="d1", event="begin", cmd_id="n-beg", ticket="1"), "worker")
            md.apply(dict(sender="monitor:derpy", duty="d1", event="uncertain", cmd_id="n-unc"), "monitor")
        finally:
            md.close()
        self.C.majordomo_tick(self.cfg, self.home, self.work)
        before_pause = len(self.sent)
        M_, md = self.C.majordomo_open(self.cfg, self.home)
        try:
            md.apply(dict(sender="owner", duty="d1", event="pause", cmd_id="n-pause"), "owner")
        finally:
            md.close()
        self.C.majordomo_tick(self.cfg, self.home, self.work)
        pause_sent = "\n".join(self.sent[before_pause:])
        self.assertIn(PAUSED_RISK, pause_sent,
                      "delivered link notice for pause while held dropped the unresolved risk warning")
        before_reconcile = len(self.sent)
        M_, md = self.C.majordomo_open(self.cfg, self.home)
        try:
            md.apply(dict(sender="owner", duty="d1", event="reconcile", cmd_id="n-rec",
                          happened="happened", cp="4", evidence_sha256="a" * 64), "owner")
        finally:
            md.close()
        self.C.majordomo_tick(self.cfg, self.home, self.work)
        reconcile_sent = "\n".join(self.sent[before_reconcile:])
        self.assertIn("Pause remains in force.", reconcile_sent,
                      "delivered link notice for reconcile while paused omitted that Pause remains in force")

    def test_paused_banner_does_not_claim_lost_former_holder_resumed(self):
        """Pausing a waiting duty after a covering worker was lost must not show the former holder as resumed."""
        t = self._setup_covering_after_exhaustion()
        M_, md = self.C.majordomo_open(self.cfg, self.home)
        try:
            md.apply(dict(sender="monitor:derpy", duty="d1", event="lost", cmd_id="c-lost-ag",
                          reason="disconnect"), "monitor", "SIMULATED", now=t)
            md.apply(dict(sender="owner", duty="d1", event="pause", cmd_id="c-pause-wait"), "owner", now=t)
            shown = md.display(md.duty("d1"))
        finally:
            md.close()
        self.C.majordomo_tick(self.cfg, self.home, self.work, now=t)
        banner = (self.home / "majordomo-banner.md").read_text("utf-8")
        self.assertNotIn("antigravity resumed", shown,
                         "display() surfaced stale last_verified text from a lost former holder")
        self.assertNotIn("antigravity resumed", banner,
                         "majordomo-banner.md surfaced stale last_verified text from a lost former holder")


class WitnessFindings(Wiring):
    """Antigravity's live DERPY witness, 12-11 (Discussions/2026-12-11-majordomo-witness-derpy-stalled-...)."""

    def test_reading_completed_witness_again_preserves_report_and_receipts(self):
        self.C.majordomo_witness(self.cfg, self.home, self.work)
        _, md = self.C.majordomo_open(self.cfg, self.home)
        try:
            duty = md.duties()[0]
            for event in ("accept", "load", "progress"):
                command = dict(sender=duty["holder"], duty=duty["duty"], event=event,
                               cmd_id=event, ticket=duty["gen"])
                if event == "progress":
                    command["cp"] = 2
                md.apply(command, "worker")
        finally:
            md.close()
        report = self.C.majordomo_witness(self.cfg, self.home, self.work, check=True, now=2e9)
        self.assertIn("| 10 | LIVE-HOST | active | active |", report)
        sent = list(self.sent)
        reread = self.C.majordomo_witness(self.cfg, self.home, self.work, check=True, now=2e9 + 360)
        self.assertEqual(reread, report)
        self.assertEqual(self.sent, sent)

    def test_finished_witness_is_closed_and_never_reoffered_past_grace(self):
        t0 = 1_800_000_000.0
        self.C.majordomo_witness(self.cfg, self.home, self.work, now=t0)
        M_, md = self.C.majordomo_open(self.cfg, self.home)
        w = json.loads(md.db.execute("select v from meta where k='witness'").fetchone()["v"])
        duty = w["duty"]
        g = md.duty(duty)["gen"]
        for ev, extra in (("accept", {}), ("load", {}), ("progress", {"cp": "2"})):
            md.apply(dict(sender="antigravity", duty=duty, event=ev, cmd_id=ev, ticket=str(g), **extra),
                     "worker", now=t0 + 10)
        md.close()
        t_done = t0 + 120
        self.C.majordomo_witness(self.cfg, self.home, self.work, check=True, now=t_done)
        M_, md = self.C.majordomo_open(self.cfg, self.home)
        md.apply(dict(sender="owner", duty="ctrl-1", event="appoint", cmd_id="c-app",
                      lead="claude", task_class="witness-chore"), "owner", now=t_done)
        md.apply(dict(sender="claude", duty="ctrl-1", event="checkpoint", cmd_id="c-cp1",
                      ticket="1", cp="1", next_step="real work"), "worker", now=t_done)
        md.close()
        before = len(self.sent)
        self.C.majordomo_tick(self.cfg, self.home, self.work, now=t_done + 305)
        new = self.sent[before:]
        M_, md = self.C.majordomo_open(self.cfg, self.home)
        try:
            self.assertEqual(md.duty(duty)["state"], "closed")
            kinds = [r["kind"] for r in md.db.execute("select kind from notice where duty=? order by id", (duty,))]
            self.assertIn("handback_offered", kinds)
            self.assertIn("restored", kinds)
            self.assertFalse(any(duty in s and "you're offered" in s for s in new))
            self.assertEqual(md.duty("ctrl-1")["state"], "offered")
            self.assertTrue(any("ctrl-1" in s and "you're offered" in s for s in new))
        finally:
            md.close()

    def test_time_to_accept_starts_at_delivery(self):
        M_, md = self.C.majordomo_open(self.cfg, self.home)
        md.apply(dict(sender="owner", duty="d1", event="appoint", cmd_id="a", lead="claude",
                      task_class="witness-chore"), "owner", now=1000)
        md.apply(dict(sender="monitor:derpy", duty="d1", event="lost", cmd_id="l", reason="exhausted",
                      allowance="claude-weekly"), "monitor", now=1000)
        md.tick(ALL, now=1000)
        self.assertEqual(md.duty("d1")["since"], 1000)
        md.close()
        self.C.majordomo_tick(self.cfg, self.home, self.work, now=1001)     # delivered now (real clock)
        M_, md = self.C.majordomo_open(self.cfg, self.home)
        self.assertGreater(md.duty("d1")["since"], 1001)
        md.close()

    def test_offline_offer_is_never_sent_twice(self):
        self.offline = True
        self.C.majordomo_witness(self.cfg, self.home, self.work)
        self.offline = False
        self.C.majordomo_tick(self.cfg, self.home, self.work)
        self.C.majordomo_tick(self.cfg, self.home, self.work)
        self.assertEqual(sum("@antigravity you're offered" in s for s in self.sent), 1)
        self.assertFalse((self.work / "link-outbox").exists() and list((self.work / "link-outbox").glob("*.json")))

    def test_a_new_witness_closes_the_last_one(self):
        self.C.majordomo_witness(self.cfg, self.home, self.work, now=1_800_000_000)
        self.C.majordomo_witness(self.cfg, self.home, self.work, now=1_800_000_600)
        M_, md = self.C.majordomo_open(self.cfg, self.home)
        states = sorted(d["state"] for d in md.duties())
        md.close()
        self.assertEqual(states, ["closed", "offered"])

    def test_hourly_cap_lets_a_duty_offer_through_and_logs_what_it_holds(self):
        C = self.C
        saved = (C.inbox, C.runners, C.find_runner, C._by_tier)
        try:
            now = 1_800_000_000
            offer = ("2027-01-15T08:00:00Z", "msg:box-derpy/9",
                     "derpy: Majordomo: @antigravity you're offered duty d1 (generation 4) on derpy.")
            chat = ("2027-01-15T08:00:00Z", "msg:box-derpy/8", "derpy: hello")
            C.runners = lambda: [{"app": "antigravity", "max_wakes_per_hour": "4"}]
            C.find_runner = lambda r: "agy"
            C._by_tier = lambda cfg, home, app, st, new, t: new
            st = {"antigravity": {"seen": [], "woke": [now - 60 * i for i in range(1, 5)]}}
            (self.home / "agent-wake.json").write_text(json.dumps(st), "utf-8")
            cfg = dict(self.cfg, wake_apps=["antigravity"])
            C.inbox = lambda cfg, last=200: [chat]
            self.assertEqual(C.wake_plan(cfg, self.home, now=now), [])
            self.assertIn("hourly cap 4", (self.home / "wake-log.csv").read_text())
            C.inbox = lambda cfg, last=200: [chat, offer]
            self.assertEqual(len(C.wake_plan(cfg, self.home, now=now)), 1)
        finally:
            C.inbox, C.runners, C.find_runner, C._by_tier = saved


class Audit3(Base):
    """AG-P2-3 and AG-P0-6c (audit3): no test hook in a command, the reset clock in UTC, and the inbox never
    follows a link a sandbox planted."""

    def test_a_command_field_cannot_trigger_the_test_fault(self):
        self.start()
        r = self.worker("claude", "checkpoint", cp="4", fail_before_commit="yes")
        self.assertEqual(self.md.duty("d1")["cp"], 4, r)

    def test_reset_time_is_read_as_utc_in_a_summer_time_zone(self):
        import calendar
        import os
        import time
        if not hasattr(time, "tzset"):
            self.skipTest("no tzset here")
        old = os.environ.get("TZ")
        os.environ["TZ"] = "America/New_York"
        time.tzset()
        try:
            at = calendar.timegm((2026, 7, 1, 12, 0, 0))
            self.assertTrue(M._passed("2026-07-01T12:00:00Z", at))
            self.assertFalse(M._passed("2026-07-01T12:00:00Z", at - 1))
        finally:
            if old is None:
                os.environ.pop("TZ", None)
            else:
                os.environ["TZ"] = old
            time.tzset()

    def _link(self, target, link):
        import os
        try:
            os.symlink(target, link)
        except (OSError, AttributeError, NotImplementedError):
            self.skipTest("can't make symlinks here")

    def test_inbox_never_reads_a_linked_command_or_writes_through_a_linked_folder(self):
        self.start()
        root = Path(self.tmp.name)
        inbox = root / "work" / "majordomo-inbox"
        inbox.mkdir(parents=True)
        secret = root / "secret.json"
        secret.write_text(json.dumps({"sender": "claude", "duty": "d1", "event": "checkpoint", "cp": "4",
                                      "ticket": str(self.md.duty("d1")["gen"]), "cmd_id": "s1"}), "utf-8")
        self._link(secret, inbox / "a.json")
        out = M.read_inbox(self.md, inbox)
        self.assertEqual(out[0][1].get("refused"), "a_link_is_never_followed")
        self.assertEqual(self.md.duty("d1")["cp"], 3)
        self.assertTrue(secret.exists())
        elsewhere = root / "elsewhere"
        elsewhere.mkdir()
        self._link(elsewhere, inbox / "done")
        (inbox / "b.json").write_text(json.dumps({"sender": "claude", "duty": "d1", "event": "checkpoint",
                                                  "cp": "4", "ticket": str(self.md.duty("d1")["gen"]),
                                                  "cmd_id": "b1"}), "utf-8")
        M.read_inbox(self.md, inbox)
        self.assertEqual(list(elsewhere.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
