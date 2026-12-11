"""Majordomo route tests. Every fault here is injected (SIMULATED); the real dispatch is the witness on a box."""
import json
import os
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
        self.lose(reason="exhausted", allowance="claude-weekly", reset="2027-01-01T00:00:00")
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
        self.home = Path(self.tmp.name) / "home"
        self.work = Path(self.tmp.name) / "work"
        self.home.mkdir()
        self.work.mkdir()
        self.cfg = {"link_name": "derpy", "wake_apps": ALL}

    def tearDown(self):
        self.C.say = self._say
        Base.tearDown(self)

    def test_inbox_refuses_owner_and_applies_worker(self):
        M_, md = self.C.majordomo_open(self.cfg, self.home)
        md.apply(dict(sender="owner", duty="d1", event="appoint", cmd_id="a", lead="codex"), "owner")
        md.close()
        ib = self.work / "majordomo-inbox"
        ib.mkdir()
        (ib / "1.json").write_text(json.dumps({"from": "codex", "duty": "d1", "event": "checkpoint",
                                               "ticket": "1", "cmd_id": "c1", "cp": "2"}), "utf-8")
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

    def test_witness_first_half_posts_a_real_offer(self):
        out = self.C.majordomo_witness(self.cfg, self.home, self.work)
        self.assertIn("offered to antigravity after codex was lost", out)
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


if __name__ == "__main__":
    unittest.main()
