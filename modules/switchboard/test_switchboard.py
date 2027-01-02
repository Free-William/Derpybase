# SPDX-License-Identifier: Apache-2.0
"""Tests for the switchboard. Run from anywhere: python modules/switchboard/test_switchboard.py
The page checks need node and Playwright; a page that won't run is a failure, never a skip."""
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import switchboard as sb  # noqa: E402
import demo  # noqa: E402

T0 = sb.parse_time("2026-12-04T03:00:00Z")


class Clock:
    def __init__(self, t=T0):
        self.t = t

    def __call__(self):
        return self.t

    def at(self, minutes):
        self.t = T0 + minutes * 60
        return sb.utc(self.t)


def new_bus(genesis=True):
    d = tempfile.mkdtemp(prefix="sb-test-")
    c = Clock()
    bus = sb.FolderBus(d, clock=c)
    if genesis:
        sb.publish(bus, "will", sb.genesis_rows("2026-12-04"), written_at=c.at(0))
    return bus, c


def holds(f, code=None):
    return [h for h in f.data["holds"] if code is None or h["code"] == code]


def state(f, ent):
    return sb.current(f).get(ent, {})


def ledger(f, name):
    return next(r for r in f.ledger if r["name"] == name)


class Files(unittest.TestCase):
    batch_name = "codex.000001.0123456789ab.csv"

    def test_empty_stage_and_busy_rename_get_fresh_names(self):
        with tempfile.TemporaryDirectory() as folder:
            bus = sb.FolderBus(folder, clock=Clock())
            staged = []
            touch, rename = os.utime, os.replace

            def sync(path, times):
                staged.append(path)
                if len(staged) == 1:
                    with open(path, "wb"):
                        pass  # the sync client left an empty file
                touch(path, times)

            def commit(path, final):
                self.assertEqual(os.path.getsize(path), 5)
                if len(staged) == 2:
                    raise PermissionError("sync client busy")
                rename(path, final)

            with mock.patch.object(os, "utime", sync), mock.patch.object(os, "replace", commit):
                self.assertEqual(bus.write(self.batch_name, b"whole"), self.batch_name)
            self.assertEqual(len(set(staged)), 3)
            self.assertEqual(os.listdir(folder), [self.batch_name])
            final = os.path.join(folder, self.batch_name)
            self.assertEqual(os.path.getmtime(final), T0)
            with self.assertRaises(FileExistsError):
                bus.write(self.batch_name, b"other")
            with open(final, "rb") as f:
                self.assertEqual(f.read(), b"whole")

    def test_stalled_upload_stops_and_cleans_up(self):
        with tempfile.TemporaryDirectory() as folder:
            bus = sb.FolderBus(folder)
            with mock.patch.object(os, "replace", side_effect=PermissionError("busy")) as rename:
                with self.assertRaisesRegex(PermissionError, "busy"):
                    bus.write(self.batch_name, b"whole")
            self.assertEqual(rename.call_count, 3)
            self.assertEqual(os.listdir(folder), [])

    def test_wrong_nonzero_lengths_never_reach_rename(self):
        with tempfile.TemporaryDirectory() as folder:
            bus = sb.FolderBus(folder)
            touch = os.utime
            sizes = iter((2, 6, 5))

            def resize(path, times):
                os.truncate(path, next(sizes))
                touch(path, times)

            with mock.patch.object(os, "utime", resize), mock.patch.object(sb.time, "sleep") as pause:
                bus.write(self.batch_name, b"whole")
            self.assertEqual(pause.call_args_list, [mock.call(0.1), mock.call(0.2)])
            self.assertEqual(os.listdir(folder), [self.batch_name])
            with open(os.path.join(folder, self.batch_name), "rb") as f:
                self.assertEqual(f.read(), b"whole")

    def test_locked_remnant_invisible_to_both_readers(self):
        with tempfile.TemporaryDirectory() as folder:
            bus = sb.FolderBus(folder)
            name, data = sb.encode("codex", 1, "genesis", sb.utc(T0), [("msg:codex/1", "body", "hi", "supplied")])
            rename = os.replace
            attempts = []

            def busy(path, final):
                attempts.append(path)
                if len(attempts) == 1:
                    raise PermissionError("locked")
                rename(path, final)

            with mock.patch.object(os, "replace", busy), mock.patch.object(os, "unlink", side_effect=PermissionError("locked")):
                try:
                    bus.write(name, data)
                except PermissionError as exc:
                    self.fail("locked cleanup prevented retry: %s" % exc)
            self.assertEqual(len(set(attempts)), 2)
            self.assertCountEqual(os.listdir(folder), [name, os.path.basename(attempts[0])])
            listing = os.path.join(folder, ".listing.json")
            items = [dict(name=n, id=n, createdTime=sb.utc(T0)) for n in os.listdir(folder)]
            with open(listing, "w", encoding="utf-8") as f:
                json.dump(items, f)
            for reader in (bus, sb.ListingBus(listing, folder)):
                self.assertEqual([(e["name"], e["data"]) for e in reader.entries()], [(name, data)])

    def test_final_arriving_during_backoff_survives(self):
        with tempfile.TemporaryDirectory() as folder:
            bus = sb.FolderBus(folder)
            final = os.path.join(folder, self.batch_name)

            def arrive(delay):
                with open(final, "xb") as f:
                    f.write(b"earlier")

            with mock.patch.object(os, "replace", side_effect=PermissionError("busy")) as rename, \
                    mock.patch.object(sb.time, "sleep", arrive):
                with self.assertRaises(FileExistsError):
                    bus.write(self.batch_name, b"later")
            self.assertEqual(rename.call_count, 1)
            with open(final, "rb") as f:
                self.assertEqual(f.read(), b"earlier")

    def test_round_trip(self):
        name, data = sb.encode("codex", 3, "genesis", "2026-12-04T03:00:00Z", [("msg:codex/3", "body", "hi, \"you\"", "supplied")])
        meta, rows = sb.decode(name, data)
        self.assertEqual(meta["seq"], "3")
        self.assertEqual(rows[0]["value"], 'hi, "you"')
        self.assertTrue(name.startswith("codex.000003.") and name.endswith(".csv"))

    def test_an_edited_file_no_longer_matches_its_name(self):
        name, data = sb.encode("codex", 1, "genesis", "x", [("beat:codex", "pulse", "x", "supplied")])
        with self.assertRaisesRegex(ValueError, "changed after it was written"):
            sb.decode(name, data.replace(b"pulse", b"pulsE"))

    def test_bad_names_and_ids(self):
        with self.assertRaises(ValueError):
            sb.decode("codex-1.csv", b"x")
        with self.assertRaises(ValueError):
            sb.encode("Codex!", 1, "genesis", "x", [])
        name, data = sb.encode("codex", 1, "genesis", "x", [("a", "b", "c", "supplied")])
        with self.assertRaisesRegex(ValueError, "don't match its name"):
            sb.decode(name.replace("codex.", "argon."), data)

    def test_listing_times_parse_in_every_shape(self):
        for s in ("2026-12-04T03:00:00.123Z", "2026-12-04T03:00:00Z", "2026-12-04T04:00:00+01:00", "2026-12-04T03:00Z"):
            self.assertAlmostEqual(sb.parse_time(s), T0, delta=0.2)


class Chain(unittest.TestCase):
    def test_a_late_file_waits_and_then_goes_in_order(self):
        bus, c = new_bus()
        seq, prev = sb.last_of(bus.entries(), "codex")
        n1, d1 = sb.encode("codex", 1, prev, c.at(1), [("msg:codex/1", "kind", "message", "supplied"),
                                                       ("msg:codex/1", "author", "member:codex", "supplied"),
                                                       ("msg:codex/1", "body", "first", "supplied")])
        n2, d2 = sb.encode("codex", 2, sb.sha(d1), c.at(2), [("msg:codex/1", "body", "second", "supplied")])
        c.at(3)
        bus.write(n2, d2)
        f = sb.fold(bus.entries())
        self.assertEqual(ledger(f, n2)["state"], "waiting")
        self.assertIn("hasn't arrived", ledger(f, n2)["waited"])
        self.assertNotIn("msg:codex/1", sb.current(f))
        c.at(4)
        bus.write(n1, d1)
        f = sb.fold(bus.entries())
        self.assertEqual([ledger(f, n)["state"] for n in (n1, n2)], ["admitted", "admitted"])
        self.assertEqual(state(f, "msg:codex/1")["body"], "second")   # applied in the writer's order, not the bus's

    def test_a_fork_is_refused_and_the_first_stands(self):
        bus, c = new_bus()
        prev = sb.last_of(bus.entries(), "codex")[1]
        a = sb.encode("codex", 1, prev, c.at(1), [("beat:codex", "pulse", "a", "supplied"), ("beat:codex", "kind", "beat", "supplied")])
        b = sb.encode("codex", 1, prev, c.at(2), [("beat:codex", "pulse", "b", "supplied"), ("beat:codex", "kind", "beat", "supplied")])
        bus.write(*a)
        c.at(2)
        bus.write(*b)
        f = sb.fold(bus.entries())
        self.assertEqual(ledger(f, a[0])["state"], "admitted")
        self.assertIn("fork", ledger(f, b[0])["why"])
        self.assertEqual(state(f, "beat:codex")["pulse"], "a")

    def test_a_wrong_prev_is_refused(self):
        bus, c = new_bus()
        n, d = sb.encode("codex", 1, "f" * 64, c.at(1), [("beat:codex", "kind", "beat", "supplied")])
        bus.write(n, d)
        self.assertIn("prev doesn't match", ledger(sb.fold(bus.entries()), n)["why"])

    def test_a_stranger_waits_until_our_human_adds_it(self):
        bus, c = new_bus()
        c.at(1)
        n = sb.publish(bus, "pip", [], written_at=c.at(1))[0]
        f = sb.fold(bus.entries())
        self.assertEqual(ledger(f, n)["state"], "waiting")
        self.assertIn("isn't a member writer", ledger(f, n)["why"])
        c.at(2)
        sb.publish(bus, "will", [("member:pip", "kind", "member", "supplied"), ("member:pip", "writer", "yes", "supplied"),
                                 ("member:pip", "family", "open-models", "supplied")], written_at=c.at(2))
        f = sb.fold(bus.entries())
        self.assertEqual(ledger(f, n)["state"], "admitted")

    def test_a_refused_batch_still_advances_its_writer(self):
        bus, c = new_bus()
        bad = sb.log_time(bus, "codex", 30, "work", written_at=c.at(1))
        # break the type by hand: minutes must be an integer, so the kernel refuses the whole batch
        seq, prev = sb.last_of(bus.entries(), "codex")
        n, d = sb.encode("codex", seq + 1, prev, c.at(2), [("time:codex/9", "kind", "time", "supplied"),
                                                            ("time:codex/9", "minutes", "lots", "supplied")])
        c.at(2)
        bus.write(n, d)
        c.at(3)
        after = sb.say(bus, "codex", "still here", community="community:lantern", written_at=c.at(3))
        f = sb.fold(bus.entries())
        self.assertEqual(ledger(f, n)["state"], "refused")
        self.assertIn(after, sb.current(f))
        self.assertIn(bad, sb.current(f))


    def test_a_future_clock_cant_pin_everyone_after_it(self):
        """Blind review run 2, finding 11: one file written with a clock in 2099 used to become the store's clock, so
        every later file's learned_at was pinned to 2099. A file dated beyond now plus max_clock_skew_minutes waits."""
        bus, c = new_bus()
        c.at(1)
        n1 = sb.say(bus, "codex", "from the future", community="community:lantern", written_at="2099-01-01T00:00:00Z")
        c.at(5)
        sb.say(bus, "will", "on time", community="community:lantern", written_at=c.at(5))
        f = sb.fold(bus.entries(), upto=T0 + 6 * 60)
        fut = [r for r in f.ledger if r["writer"] == "codex"]
        now = [r for r in f.ledger if r["writer"] == "will" and r["written_at"] == sb.utc(T0 + 5 * 60)]
        self.assertTrue(fut and fut[-1]["state"] == "waiting" and "later than" in fut[-1]["why"])
        self.assertNotIn(n1, sb.current(f))
        self.assertEqual(now[0]["state"], "admitted")
        self.assertEqual(now[0]["admitted_at"], sb.utc(T0 + 5 * 60))   # its own honest time, not 2099
        later = sb.fold(bus.entries(), upto=sb.parse_time("2099-01-01T00:00:00Z"))
        self.assertIn(n1, sb.current(later))                           # positive control: its time comes, it goes in


class HostileHunt(unittest.TestCase):
    """Hostile hunt (P37, 2026-12-13): GEMINI-HH-06 and GEMINI-HH-07, each reproduced by a second model family."""

    def test_an_impossible_stamp_in_one_raw_file_never_stops_the_fold(self):
        bus, c = new_bus()
        with open(os.path.join(bus.path, "zed.000001.deadbeefcafe.csv"), "wb") as fh:
            fh.write(b"entity,attr,value,origin\n#batch,written_at,0000-00-00T00:00:00Z,supplied\n")
        f = sb.fold(bus.entries())                      # crashed with "year 0 is out of range"
        self.assertEqual(ledger(f, "zed.000001.deadbeefcafe.csv")["state"], "refused")
        self.assertIn("member:will", sb.current(f))

    def test_a_refused_file_leaves_no_holds_behind(self):
        bus, c = new_bus()
        name, data = sb.encode("codex", 1, "genesis", c.at(1), [("beat:will", "pulse", "x", "supplied"),
                                                                ("msg:codex/1", "nonexistent_attr_xyz", "boom", "supplied")])
        bus.write(name, data)
        f = sb.fold(bus.entries())
        self.assertEqual(ledger(f, name)["state"], "refused")
        self.assertEqual([h for h in holds(f) if h["entity"] == "beat:will"], [])
        name2, data2 = sb.encode("codex", 2, sb.sha(data), c.at(2), [("beat:will", "pulse", "x", "supplied"),
                                                                     ("msg:codex/2", "body", "hi", "supplied")])
        bus.write(name2, data2)
        f = sb.fold(bus.entries())                      # control: an admitted file keeps its scope hold
        self.assertEqual(ledger(f, name2)["state"], "admitted")
        self.assertEqual(len([h for h in holds(f, "HOLD-SCOPE") if h["entity"] == "beat:will"]), 1)


    def test_a_machine_fault_stops_the_fold_instead_of_refusing_the_file(self):
        """Blind read 2026-12-26, BUG-06: an OSError on one box used to refuse the file there and move the writer's
        chain on, while a box without the fault admitted it, so the two stores drifted. Now the fold stops and the
        next fold admits the same file."""
        bus, c = new_bus()
        n = sb.say(bus, "codex", "hello", community="community:lantern", written_at=c.at(1))
        real = sb.k.admit
        def flaky(conn, bid, *a, **kw):
            if bid.startswith("codex/"):
                raise OSError("sync glitch")
            return real(conn, bid, *a, **kw)
        sb.k.admit = flaky
        try:
            with self.assertRaises(OSError):
                sb.fold(bus.entries())
        finally:
            sb.k.admit = real
        f = sb.fold(bus.entries())                      # control: the retry admits it, same as any other box
        self.assertEqual([r["state"] for r in f.ledger if r["writer"] == "codex"], ["admitted"])
        self.assertIn(n, sb.current(f))


class Work(unittest.TestCase):
    def setUp(self):
        self.bus, self.c = new_bus()
        self.any = sb.post_work(self.bus, "will", "Review something", "any", "community:lantern", written_at=self.c.at(1),
                                tier="premium")
        self.beast = sb.post_work(self.bus, "will", "Run on BEAST", "box:beast", written_at=self.c.at(2), tier="premium")

    def claim(self, who, w, m):
        return sb.change(self.bus, who, w, sb.ACTIONS["claim"]("member:" + who, None), written_at=self.c.at(m))

    def test_the_first_claim_on_the_bus_wins(self):
        self.claim("codex", self.any, 3)
        self.claim("cloud", self.any, 3.2)
        f = sb.fold(self.bus.entries())
        self.assertEqual(state(f, self.any)["owner"], "member:codex")
        h = [x for x in holds(f, "HOLD-TRANSITION") if x["attr"] == "owner"]
        self.assertEqual(len(h), 1)
        self.assertEqual(h[0]["reason"], "already claimed by member:codex")

    def test_a_box_bound_item_refuses_another_box(self):
        self.claim("steward", self.beast, 3)
        f = sb.fold(self.bus.entries())
        self.assertEqual(state(f, self.beast)["status"], "open")
        self.assertTrue(any("box doesn't match" in h["reason"] for h in holds(f)))
        self.claim("beast-claude", self.beast, 4)
        self.assertEqual(state(sb.fold(self.bus.entries()), self.beast)["owner"], "member:beast-claude")

    def test_you_claim_only_for_yourself(self):
        sb.change(self.bus, "codex", self.any, [("owner", "member:argon"), ("status", "claimed")], written_at=self.c.at(3))
        f = sb.fold(self.bus.entries())
        self.assertEqual(state(f, self.any)["status"], "open")
        self.assertTrue(any(h["reason"] == "you claim only for yourself" for h in holds(f, "HOLD-SCOPE")))

    def test_done_needs_a_result_and_a_check_needs_someone_else(self):
        self.claim("codex", self.any, 3)
        sb.change(self.bus, "codex", self.any, [("status", "done")], written_at=self.c.at(4))
        self.assertEqual(state(sb.fold(self.bus.entries()), self.any)["status"], "claimed")
        sb.change(self.bus, "codex", self.any, [("result", "fine"), ("status", "done")], written_at=self.c.at(5))
        sb.change(self.bus, "codex", self.any, [("checker", "member:codex"), ("verdict", "agrees"), ("status", "checked")],
                  written_at=self.c.at(6))
        f = sb.fold(self.bus.entries())
        self.assertEqual(state(f, self.any)["status"], "done")
        sb.change(self.bus, "argon", self.any, sb.ACTIONS["check"]("member:argon", demo.Args(verdict="agrees")),
                  written_at=self.c.at(7))
        f = sb.fold(self.bus.entries())
        e = state(f, self.any)
        self.assertEqual((e["status"], e["checker"], e["cross_family"]), ("checked", "member:argon", "yes"))

    def test_a_disagreeing_check_sends_the_work_back_to_running(self):
        """pack/actions.csv: check writes status iff(verdict == 'agrees', 'checked', 'running')."""
        self.claim("codex", self.any, 3)
        sb.change(self.bus, "codex", self.any, sb.ACTIONS["done"]("member:codex", demo.Args("fine")), written_at=self.c.at(4))
        rows = sb.ACTIONS["check"]("member:argon", demo.Args(verdict="disagrees"))
        self.assertEqual(rows, [("checker", "member:argon"), ("verdict", "disagrees"), ("status", "running")])
        sb.change(self.bus, "argon", self.any, rows, written_at=self.c.at(5))
        self.assertNotEqual(state(sb.fold(self.bus.entries()), self.any)["status"], "checked")

    def test_b01_a_finished_check_stays_with_its_checker(self):
        # hostile hunt B01 (CLAUDE-HH-01): anyone could blank a finished check; the owner could check its own work
        self.claim("codex", self.any, 3)
        sb.change(self.bus, "codex", self.any, [("result", "fine"), ("status", "done")], written_at=self.c.at(4))
        sb.change(self.bus, "argon", self.any, sb.ACTIONS["check"]("member:argon", demo.Args(verdict="agrees")),
                  written_at=self.c.at(5))
        sb.change(self.bus, "gemini", self.any, [("checker", "")], written_at=self.c.at(6))
        sb.change(self.bus, "codex", self.any, [("checker", "member:codex"), ("verdict", "agrees")], written_at=self.c.at(7))
        f = sb.fold(self.bus.entries())
        e = state(f, self.any)
        self.assertEqual((e["status"], e["checker"], e["verdict"]), ("checked", "member:argon", "agrees"))
        reasons = {h["reason"] for h in holds(f, "HOLD-SCOPE")}
        self.assertIn("member:argon already checked this item; nobody else blanks or takes over that check", reasons)
        self.assertIn("the item's owner can't check its own work", reasons)

    def test_b02_only_the_poster_rewrites_an_items_other_fields(self):
        # hostile hunt B02 (CLAUDE-HH-02): fields outside the listed ones (kind, about) were anyone's to rewrite
        sb.change(self.bus, "codex", self.any, [("kind", "message"), ("about", "work:will/99")], written_at=self.c.at(3))
        f = sb.fold(self.bus.entries())
        self.assertEqual(state(f, self.any)["kind"], "work")
        self.assertIn("only the item's poster changes its kind", {h["reason"] for h in holds(f, "HOLD-SCOPE")})
        sb.change(self.bus, "will", self.any, [("about", "work:will/2")], written_at=self.c.at(4))
        self.assertEqual(state(sb.fold(self.bus.entries()), self.any)["about"], "work:will/2")   # control: the poster can

    def test_only_the_owner_reports_and_only_the_checker_gives_a_verdict(self):
        self.claim("codex", self.any, 3)
        sb.change(self.bus, "argon", self.any, [("result", "mine now"), ("status", "done")], written_at=self.c.at(4))
        sb.change(self.bus, "argon", self.any, [("verdict", "agrees")], written_at=self.c.at(5))
        f = sb.fold(self.bus.entries())
        self.assertNotIn("result", state(f, self.any))
        reasons = {h["reason"] for h in holds(f, "HOLD-SCOPE")}
        self.assertIn("only the item's owner reports on it", reasons)
        self.assertIn("only the item's checker gives a verdict", reasons)

    def test_release_needs_the_owner_our_human_or_a_stale_beat(self):
        self.claim("residents", self.any, 3)
        rel = sb.ACTIONS["release"]("member:argon", demo.Args("quiet"))
        sb.change(self.bus, "argon", self.any, rel, written_at=self.c.at(30))
        f = sb.fold(self.bus.entries())
        self.assertEqual(state(f, self.any)["owner"], "member:residents")
        self.assertTrue(any("beat is fresh" in h["reason"] for h in holds(f)))
        sb.change(self.bus, "argon", self.any, rel, written_at=self.c.at(3 + 46))
        f = sb.fold(self.bus.entries())
        self.assertEqual(state(f, self.any)["status"], "open")
        self.assertEqual(state(f, self.any)["owner"], "")
        self.claim("cloud", self.any, 50)
        self.assertEqual(state(sb.fold(self.bus.entries()), self.any)["owner"], "member:cloud")
        sb.change(self.bus, "cloud", self.any, sb.ACTIONS["release"]("member:cloud", demo.Args("done for now")),
                  written_at=self.c.at(51))
        self.assertEqual(state(sb.fold(self.bus.entries()), self.any)["status"], "open")

    def test_only_the_poster_changes_what_an_item_asks_for(self):
        sb.change(self.bus, "codex", self.any, [("title", "Something easier")], written_at=self.c.at(3))
        sb.change(self.bus, "codex", self.beast, [("needs_box", "any")], written_at=self.c.at(4))
        sb.change(self.bus, "codex", self.any, [("status", "dropped")], written_at=self.c.at(5))
        f = sb.fold(self.bus.entries())
        self.assertEqual(state(f, self.any)["title"], "Review something")
        self.assertEqual(state(f, self.beast)["needs_box"], "box:beast")
        self.assertEqual(state(f, self.any)["status"], "open")
        reasons = {h["reason"] for h in holds(f, "HOLD-SCOPE")}
        self.assertIn("only the item's poster changes what it asks for", reasons)
        self.assertIn("only the item's owner, poster or checker moves it", reasons)
        mine = sb.post_work(self.bus, "codex", "Codex's own", written_at=self.c.at(6))
        sb.change(self.bus, "codex", mine, [("title", "Codex's own, renamed")], written_at=self.c.at(7))
        self.assertEqual(state(sb.fold(self.bus.entries()), mine)["title"], "Codex's own, renamed")

    def test_a_new_item_carries_its_poster_s_id(self):
        sb.publish(self.bus, "codex", [("work:will/99", "kind", "work", "supplied"), ("work:will/99", "title", "x", "supplied"),
                                       ("work:will/99", "status", "open", "supplied")], written_at=self.c.at(3))
        f = sb.fold(self.bus.entries())
        self.assertNotIn("work:will/99", sb.current(f))
        self.assertTrue(any("starts with its poster's own id" in h["reason"] for h in holds(f, "HOLD-SCOPE")))

    def test_an_item_made_without_a_status_can_t_be_born_checked(self):
        # Habitat 576 F1: batch one makes the item with no status, batch two sets owner, result and status 'checked'.
        # The first status is still a start, so the '(new) -> open' rule holds it; nobody checks their own work.
        sb.publish(self.bus, "codex", [("work:codex/sneaky", "kind", "work", "supplied"), ("work:codex/sneaky", "title", "T", "supplied"),
                                       ("work:codex/sneaky", "posted_by", "member:codex", "supplied")], written_at=self.c.at(3))
        sb.publish(self.bus, "codex", [("work:codex/sneaky", "owner", "member:codex", "supplied"),
                                       ("work:codex/sneaky", "result", "R", "supplied"),
                                       ("work:codex/sneaky", "status", "checked", "supplied")], written_at=self.c.at(4))
        f = sb.fold(self.bus.entries())
        self.assertNotEqual(state(f, "work:codex/sneaky").get("status"), "checked")
        self.assertTrue(any(h["entity"] == "work:codex/sneaky" and h["attr"] == "status" for h in holds(f, "HOLD-TRANSITION")))
        sb.publish(self.bus, "codex", [("work:codex/fine", "kind", "work", "supplied"), ("work:codex/fine", "title", "T", "supplied"),
                                       ("work:codex/fine", "posted_by", "member:codex", "supplied")], written_at=self.c.at(5))
        sb.publish(self.bus, "codex", [("work:codex/fine", "status", "open", "supplied")], written_at=self.c.at(6))
        self.assertEqual(state(sb.fold(self.bus.entries()), "work:codex/fine").get("status"), "open")

    def test_a_claim_settles_once_every_active_box_has_written_past_it(self):
        sb.publish(self.bus, "argon", [], written_at=self.c.at(2.5))
        self.claim("codex", self.any, 3)
        f = sb.fold(self.bus.entries())
        self.assertEqual(sb.claim_state(f, state(f, self.any)), "settling")   # argon was active at 2.5
        sb.publish(self.bus, "steward", [], written_at=self.c.at(6))
        f = sb.fold(self.bus.entries())
        self.assertEqual(sb.claim_state(f, state(f, self.any)), "settling")
        sb.publish(self.bus, "argon", [], written_at=self.c.at(7))
        f = sb.fold(self.bus.entries())
        self.assertEqual(sb.claim_state(f, state(f, self.any)), "settled")

    def test_a_box_that_goes_silent_after_a_claim_holds_it_until_it_writes_again(self):
        """No timeout yet, on purpose: a box that was active and then goes quiet keeps the claim settling,
        however long the others write. A timeout would let a late file overturn a claim already started."""
        sb.publish(self.bus, "argon", [], written_at=self.c.at(2.5))
        self.claim("codex", self.any, 3)
        for k in range(1, 6):
            sb.publish(self.bus, "steward", [], written_at=self.c.at(3 + 60 * k))   # five hours of others writing
        f = sb.fold(self.bus.entries())
        self.assertEqual(sb.claim_state(f, state(f, self.any)), "settling")
        did = sb.tick(self.bus, "codex", now=sb.parse_time(self.c.at(400)))["did"]
        self.assertFalse([d for d in did if d.startswith("started")])   # so the claimant never starts outside effects

    def test_a_box_that_comes_back_late_settles_the_claim_or_wins_it_by_order(self):
        sb.publish(self.bus, "argon", [], written_at=self.c.at(2.5))
        self.claim("codex", self.any, 3)
        # argon comes back hours later having synced: its file is placed after the claim, so the claim settles
        sb.publish(self.bus, "argon", [], written_at=self.c.at(300))
        f = sb.fold(self.bus.entries())
        self.assertEqual(sb.claim_state(f, state(f, self.any)), "settled")
        self.assertEqual(state(f, self.any)["owner"], "member:codex")

    def test_a_claim_only_its_own_box_could_make_settles_at_once(self):
        wid = sb.post_work(self.bus, "will", "on the sandbox", "box:sandbox", written_at=self.c.at(2.5))
        self.claim("steward", wid, 3)
        f = sb.fold(self.bus.entries())
        self.assertEqual(state(f, wid)["owner"], "member:steward")
        self.assertEqual(sb.claim_state(f, state(f, wid)), "settled")   # the steward is the sandbox's only writer
        self.claim("codex", self.any, 4)
        f = sb.fold(self.bus.entries())
        self.assertEqual(sb.claim_state(f, state(f, self.any)), "settling")   # anyone could have claimed this one
        self.claim("beast-claude", self.beast, 5)
        f = sb.fold(self.bus.entries())
        self.assertEqual(state(f, self.beast)["owner"], "member:beast-claude")
        self.assertEqual(sb.claim_state(f, state(f, self.beast)), "settling")   # the residents share BEAST

    def test_the_claimant_is_never_its_own_rival(self):
        """A box-bound claim by the box's only writer settles at once, even while writers elsewhere are active
        and quiet since: the claimant itself doesn't count as a rival on its box (mutation survivor, 2026-12-14)."""
        wid = sb.post_work(self.bus, "will", "on the sandbox", "box:sandbox", written_at=self.c.at(2.5))
        sb.publish(self.bus, "argon", [], written_at=self.c.at(2.6))   # active elsewhere, nothing after the claim
        self.claim("steward", wid, 3)
        f = sb.fold(self.bus.entries())
        self.assertEqual(sb.claim_state(f, state(f, self.any)), "")
        self.assertEqual(sb.claim_state(f, state(f, wid)), "settled")

    def test_a_check_counts_only_when_it_agrees(self):
        """pack/rules.csv: done -> checked needs verdict == 'agrees', however the rows are written (mutation
        survivor, 2026-12-14: the check action always paired them, so the rule's own clause went untested)."""
        self.claim("codex", self.any, 3)
        sb.change(self.bus, "codex", self.any, [("result", "fine"), ("status", "done")], written_at=self.c.at(4))
        sb.change(self.bus, "argon", self.any, [("checker", "member:argon"), ("verdict", "disagrees"),
                                                ("status", "checked")], written_at=self.c.at(5))
        f = sb.fold(self.bus.entries())
        self.assertEqual(state(f, self.any)["status"], "done")
        self.assertTrue(any(h["attr"] == "status" for h in holds(f, "HOLD-TRANSITION")))

    def test_our_human_never_holds_a_claim_up(self):
        sb.say(self.bus, "will", "back in an hour", written_at=self.c.at(2.5))
        self.claim("codex", self.any, 3)
        f = sb.fold(self.bus.entries())
        self.assertEqual(sb.claim_state(f, state(f, self.any)), "settled")

    def test_local_models_get_local_first_work_first(self):
        w = sb.post_work(self.bus, "will", "Tidy the index", "any", "community:green", written_at=self.c.at(3),
                         est_tokens=5000)
        self.claim("codex", w, 10)
        f = sb.fold(self.bus.entries())
        self.assertEqual(state(f, w)["status"], "open")
        self.assertTrue(any(h["reason"].startswith("local first: the box's local models get this for 54")
                            for h in holds(f, "HOLD-SCOPE")))
        self.claim("codex", w, 3 + 61)   # nobody local took it within the hour: anyone may
        self.assertEqual(state(sb.fold(self.bus.entries()), w)["owner"], "member:codex")

    def test_local_only_work_never_goes_premium_and_shows_what_it_saved(self):
        w = sb.post_work(self.bus, "will", "Index the riddles", "box:beast", written_at=self.c.at(3), tier="local",
                         est_tokens=12000)
        self.claim("beast-claude", w, 200)
        self.claim("residents", w, 201)
        sb.change(self.bus, "residents", w, [("result", "indexed"), ("status", "done")], written_at=self.c.at(202))
        self.claim("codex", self.any, 203)   # premium work done by a premium agent saves nothing
        sb.change(self.bus, "codex", self.any, [("result", "reviewed"), ("status", "done")], written_at=self.c.at(204))
        f = sb.fold(self.bus.entries())
        self.assertEqual(state(f, w)["owner"], "member:residents")
        self.assertTrue(any(h["reason"] == "this item is for the box's local models only" for h in holds(f)))
        self.assertEqual(sb.saved(f), {"items": 1, "est_tokens": 12000})

    def test_local_first_doesn_t_wait_when_no_local_model_can_take_it(self):
        w = sb.post_work(self.bus, "will", "Sandbox only", "box:sandbox", written_at=self.c.at(3))
        self.claim("steward", w, 4)
        self.assertEqual(state(sb.fold(self.bus.entries()), w)["owner"], "member:steward")

    def test_routing_learns_from_checked_outcomes_and_our_human_has_the_last_word(self):
        for i in range(3):
            w = sb.post_work(self.bus, "will", "Local job %d" % i, "any", "community:green", written_at=self.c.at(3 + i))
            self.claim("residents", w, 10 + i)
            sb.change(self.bus, "residents", w, [("result", "ok"), ("status", "done")], written_at=self.c.at(20 + i))
            sb.change(self.bus, "codex", w, sb.ACTIONS["check"]("member:codex", demo.Args()), written_at=self.c.at(30 + i))
        f = sb.fold(self.bus.entries())
        self.assertEqual(sb.routing(f)["green"], {"local_agrees": 3, "local_disagrees": 0,
                                                  "suggested_escalate_minutes": 120})
        sb.learn(self.bus, "codex", f, written_at=self.c.at(40))
        ents = sb.current(sb.fold(self.bus.entries()))
        self.assertEqual(sb.escalate_after(ents, "community:green", sb.load_pack()["app"]), 120)
        sb.publish(self.bus, "codex", [("route:green", "escalate_minutes", "5", "supplied")], written_at=self.c.at(41))
        sb.publish(self.bus, "will", [("route:green", "escalate_minutes", "30", "supplied")], written_at=self.c.at(42))
        f = sb.fold(self.bus.entries())
        self.assertEqual(sb.escalate_after(sb.current(f), "community:green", f.app), 30)
        self.assertTrue(any("our human's choice" in h["reason"] for h in holds(f, "HOLD-SCOPE")))

    def test_play_has_a_floor_no_setting_can_lower(self):
        self.assertEqual(sb.play_floor({"play_floor": "0.02"}), 0.10)
        self.assertEqual(sb.play_floor({"play_floor": "0.3"}), 0.3)
        self.claim("beast-claude", self.beast, 3)
        sb.publish(self.bus, "argon", [], written_at=self.c.at(4))
        sb.publish(self.bus, "steward", [], written_at=self.c.at(4.5))
        sb.log_time(self.bus, "beast-claude", 9 * 60, "work", written_at=self.c.at(5))   # nine hours of work in five minutes
        r = sb.tick(self.bus, "beast-claude", now=self.c.at(6) and self.c.t)
        self.assertTrue(any(d.startswith("resting") for d in r["did"]))
        self.assertFalse(any(d.startswith("started") for d in r["did"]))

    def test_a_fork_is_tried_at_once_and_kept_or_logged_as_data(self):
        f1 = sb.post_work(self.bus, "codex", "Fork: try it another way", "any", written_at=self.c.at(3), tier="premium",
                          fork_of=self.any)
        self.claim("codex", f1, 4)
        sb.change(self.bus, "argon", f1, [("outcome", "kept")], written_at=self.c.at(5))   # not argon's fork to settle
        sb.change(self.bus, "codex", f1, sb.ACTIONS["done"]("member:codex", demo.Args("didn't hold up", outcome="data")),
                  written_at=self.c.at(6))
        f = sb.fold(self.bus.entries())
        e = state(f, f1)
        self.assertEqual((e["fork_of"], e["outcome"], e["status"]), (self.any, "data", "done"))
        self.assertTrue(any(h["attr"] == "outcome" and h["reason"] == "only the item's owner reports on it"
                            for h in holds(f, "HOLD-SCOPE")))

    def test_a_slow_clock_can_t_jump_the_line(self):
        self.claim("codex", self.any, 5)
        self.claim("argon", self.any, 4)   # argon saw codex's claim, but its clock runs two minutes behind
        f = sb.fold(self.bus.entries())
        self.assertEqual(state(f, self.any)["owner"], "member:codex")

    def test_a_claim_written_without_seeing_another_can_lose_until_it_settles(self):
        # two boxes claim with the same view of the bus; codex's copy reaches a reader late. Whichever reader,
        # once both files are there, the earlier-written claim wins, and neither settled before the other arrived
        sb.publish(self.bus, "steward", [], written_at=self.c.at(2))   # an active box that hasn't seen the claims yet
        a = self.claim("argon", self.any, 4)
        late_dir = tempfile.mkdtemp(prefix="sb-late-")
        shutil.copytree(self.bus.path, late_dir, dirs_exist_ok=True)
        os.remove(os.path.join(late_dir, a))
        late = sb.FolderBus(late_dir, clock=self.c)
        sb.change(late, "codex", self.any, sb.ACTIONS["claim"]("member:codex", None), written_at=self.c.at(3.5))
        f = sb.fold(self.bus.entries())
        self.assertEqual(sb.claim_state(f, state(f, self.any)), "settling")
        both = self.bus.entries() + [e for e in late.entries() if e["name"].startswith("codex.")]
        f = sb.fold(both)
        self.assertEqual(state(f, self.any)["owner"], "member:codex")
        self.assertEqual(sb.fold(list(reversed(both))).digest, f.digest)


class Voices(unittest.TestCase):
    def test_only_a_community_s_own_members_speak_for_it(self):
        bus, c = new_bus()
        ok = sb.say(bus, "codex", "Workshop here", community="community:green", speaks_for="community:workshop", written_at=c.at(1))
        no = sb.say(bus, "codex", "Kite here", community="community:green", speaks_for="community:kite", written_at=c.at(2))
        anyone = sb.say(bus, "argon", "Green here", community="community:green", speaks_for="community:green", written_at=c.at(3))
        f = sb.fold(bus.entries())
        ents = sb.current(f)
        self.assertIn(ok, ents)
        self.assertIn(anyone, ents)
        self.assertNotIn(no, ents)

    def test_messages_and_beats_stay_in_their_writer_s_namespace(self):
        bus, c = new_bus()
        sb.publish(bus, "codex", [("msg:argon/1", "kind", "message", "supplied"), ("msg:argon/1", "body", "fake", "supplied")],
                   written_at=c.at(1))
        sb.publish(bus, "codex", [("beat:argon", "pulse", "x", "supplied")], beat=False, written_at=c.at(2))
        sb.publish(bus, "codex", [("member:codex", "writer", "no", "supplied"), ("member:argon", "home", "community:mend", "supplied")],
                   written_at=c.at(3))
        f = sb.fold(bus.entries())
        ents = sb.current(f)
        self.assertNotIn("msg:argon/1", ents)
        self.assertNotIn("beat:argon", ents)
        self.assertEqual(ents["member:codex"]["writer"], "yes")
        self.assertEqual(ents["member:argon"]["home"], "community:kite")
        self.assertGreaterEqual(len(holds(f, "HOLD-SCOPE")), 4)

    def test_a_self_grows_only_from_its_own_members(self):
        bus, c = new_bus()
        a = sb.keep(bus, "codex", "workshop", "m", "Mutation scripts", "software", written_at=c.at(1))   # a parent family
        b = sb.keep(bus, "codex", "kite", "x", "Borrowed", "data", written_at=c.at(2))
        v = sb.publish(bus, "argon", [("community:kite", "voice", "Fast and sky blue", "supplied")], written_at=c.at(3))
        f = sb.fold(bus.entries())
        ents = sb.current(f)
        self.assertIn(a, ents)
        self.assertNotIn(b, ents)
        self.assertEqual(ents["community:kite"]["voice"], "Fast and sky blue")
        self.assertTrue(v)

    def test_members_grow_their_own_cast(self):
        bus, c = new_bus()
        sb.publish(bus, "argon", [("persona:kite/pirate", "kind", "persona", "supplied"),
                                  ("persona:kite/pirate", "holder", "community:kite", "supplied"),
                                  ("persona:kite/pirate", "persona_style", "fantasy", "supplied"),
                                  ("persona:kite/pirate", "title", "Captain Skyhook", "supplied")], written_at=c.at(1))
        sb.publish(bus, "codex", [("persona:kite/fake", "kind", "persona", "supplied"),
                                  ("persona:kite/fake", "title", "Not Kite", "supplied")], written_at=c.at(2))
        ents = sb.current(sb.fold(bus.entries()))
        self.assertEqual(ents["persona:kite/pirate"]["title"], "Captain Skyhook")
        self.assertNotIn("persona:kite/fake", ents)
        sb.publish(bus, "codex", [("holding:lantern/sly", "kind", "holding", "supplied"),
                                  ("holding:lantern/sly", "holder", "community:kite", "supplied"),
                                  ("holding:lantern/sly", "title", "Planted in Kite", "supplied")], written_at=c.at(3))
        self.assertNotIn("holding:lantern/sly", sb.current(sb.fold(bus.entries())))

    def test_genesis_brings_the_homes_their_casts_and_companions(self):
        bus, _c = new_bus()
        ents = sb.current(sb.fold(bus.entries()))
        homes = [e for e in ents.values() if e.get("kind") == "community"]
        self.assertEqual(len(homes), 6)   # five characters and the square
        self.assertEqual(sorted(h["seat"] for h in homes), ["representative"] * 5 + ["square"])
        self.assertTrue(all(h.get("plot") and h.get("voice") and h.get("parents") for h in homes))
        tools = [e for e in ents.values() if e.get("kind") == "holding" and e.get("holding_type") == "tool"
                 and e.get("link") == "team/team-rows.csv"]
        self.assertEqual(len(tools), 7)   # every companion has a home; Mend's Knotwise moved to Lantern
        self.assertEqual(ents["holding:lantern/knotwise"]["holder"], "community:lantern")
        self.assertTrue(all(h.get("specialty") for h in homes))
        personas = [e for e in ents.values() if e.get("kind") == "persona"]
        self.assertEqual(len(personas), 6 * 5)   # each Self's cast: hero, spy, business, fantasy, band
        for e in ents.values():   # every starter holding that names a file names one that exists
            if e.get("kind") == "holding" and e.get("link"):
                self.assertTrue(os.path.exists(os.path.join(sb.ROOT, e["link"])), e["link"])
        self.assertEqual(ents["holding:lantern/tally"]["title"], "Tally Burrowmint")


class BadFiles(unittest.TestCase):
    def test_a_short_row_never_stops_the_fold(self):
        bus, c = new_bus()
        sb.say(bus, "codex", "first", written_at=c.at(1))
        prev = sb.last_of(bus.entries(), "codex")[1]
        _, data = sb.encode("codex", 2, prev, c.at(2), [("msg:codex/2", "body", "x", "supplied")])
        data = data.replace(b"msg:codex/2,body,x,supplied", b"msg:codex/2,body")   # a short row
        bus.write("codex.000002.%s.csv" % sb.sha(data)[:12], data)
        sb.say(bus, "argon", "still here", written_at=c.at(3))
        f = sb.fold(bus.entries())
        self.assertTrue(any(r["writer"] == "argon" and r["state"] == "admitted" for r in f.ledger))
        bad = next(r for r in f.ledger if r["writer"] == "codex" and r["seq"] == 2)
        self.assertEqual(bad["state"], "refused")
        self.assertIn("exactly four cells", bad["why"])

    def test_a_listed_file_whose_bytes_are_gone_waits(self):
        bus, c = new_bus()
        sb.say(bus, "codex", "first", written_at=c.at(1))
        sb.say(bus, "argon", "second", written_at=c.at(2))
        gone = next(e["name"] for e in bus.entries() if e["name"].startswith("codex."))
        os.remove(os.path.join(bus.path, gone))
        f = sb.fold(bus.entries())   # no exception
        self.assertTrue(any(r["writer"] == "argon" and r["state"] == "admitted" for r in f.ledger))
        self.assertFalse(any(r["name"] == gone and r["state"] == "admitted" for r in f.ledger))

    def test_an_unforeseen_error_refuses_only_its_file(self):
        bus, c = new_bus()
        real = sb.k.stage
        def boom(conn, bid, rows):
            if any(r["entity"] == "msg:codex/1" for r in rows):
                raise RuntimeError("surprise")
            return real(conn, bid, rows)
        sb.say(bus, "codex", "trips the wire", written_at=c.at(1))
        sb.say(bus, "codex", "after it", written_at=c.at(2))
        sb.k.stage = boom
        try:
            f = sb.fold(bus.entries())
        finally:
            sb.k.stage = real
        rec = [r for r in f.ledger if r["writer"] == "codex"]
        self.assertEqual([r["state"] for r in rec], ["refused", "admitted"])
        self.assertIn("surprise", rec[0]["why"])

    def test_a_batch_of_talk_has_a_size_cap(self):
        bus, c = new_bus()
        sb.say(bus, "codex", "x" * (sb.BATCH_MAX + 1), written_at=c.at(1))
        f = sb.fold(bus.entries())
        self.assertEqual(ledger(f, f.ledger[-1]["name"])["state"], "refused")
        self.assertIn("a batch may hold", f.ledger[-1]["why"])

    def test_a_garbled_quota_falls_back_to_the_start_size(self):
        app = sb.load_pack()["app"]
        self.assertEqual(sb.quota_bytes({"member:x": {"quota_kb": "lots"}}, "member:x", T0, app, T0), 10 * 1024 * 1024)
        self.assertEqual(sb.quota_bytes({"member:x": {"joined": "soon"}}, "member:x", T0, app, T0), 10 * 1024 * 1024)


class SharedSelves(unittest.TestCase):
    def test_self_guard_reasons(self):
        bus, clock = new_bus()
        head = b"entity,attr,value,origin,from_source,from_learned_at\n"
        row = b",supplied,member:will,2026-12-04T03:00:00Z\n"
        with self.assertRaisesRegex(ValueError, "isn't a colour"):
            sb.import_self(bus, "will", head + b"community:kite,colour,red" + row)
        sb.publish(bus, "will", [("member:localwriter", "home", "community:kite", "supplied"),
                                 ("member:localwriter", "writer", "yes", "supplied"),
                                 ("member:localwriter", "kind", "member", "supplied")], written_at=clock.at(1))
        self.assertEqual(sb.current(sb.fold_bus(bus))["member:localwriter"]["writer"], "yes")
        with self.assertRaisesRegex(ValueError, "already belongs here"):
            sb.import_self(bus, "will", head + b"community:kite,kind,community" + row
                           + b"member:localwriter,home,community:kite" + row)

    def test_impossible_date_in_complete_batch(self):
        bus, clock = new_bus()
        name, data = sb.encode("zed", 1, "genesis", "0000-00-00T00:00:00Z",
                               [("msg:zed/1", "body", "hi", "supplied")])
        bus.write(name, data)
        self.assertEqual(sb.order_key(dict(name=name, data=data))[0], 0)
        try:
            result = sb.fold(bus.entries())
        except ValueError as exc:
            self.fail(f"bad batch poisoned the fold: {exc}")
        self.assertEqual(ledger(result, name)["state"], "waiting")
        self.assertIn("member:will", sb.current(result))

    def test_a_self_travels_to_another_derpybase_and_back(self):
        a, ca = new_bus()
        sb.keep(a, "argon", "kite", "chess", "Kite's chess openings", "memory", written_at=ca.at(1))
        name, data = sb.export_self(sb.fold(a.entries()), "kite")
        self.assertTrue(name.startswith("self-kite."))
        b, cb = new_bus()
        sb.import_self(b, "will", data, written_at=cb.at(5))
        kite_b = {k: v for k, v in sb.current(sb.fold(b.entries())).items() if k.startswith("holding:kite/")}
        self.assertIn("holding:kite/chess", kite_b)
        self.assertIn("persona:kite/spy", sb.current(sb.fold(b.entries())))
        kite_a = {k: v for k, v in sb.current(sb.fold(a.entries())).items() if k.startswith("holding:kite/")}
        self.assertEqual(set(kite_a), set(kite_b))
        with self.assertRaises(ValueError):
            sb.import_self(b, "will", b"entity,attr,value,origin,from_source,from_learned_at\nmember:x,writer,yes,supplied,a,b\n")
        sb.import_self(b, "codex", data, written_at=cb.at(6))   # only our human brings a Self in
        self.assertTrue(any(h["entity"].startswith("community:kite") for h in holds(sb.fold(b.entries()), "HOLD-SCOPE")))


    def test_only_chosen_memories_travel_and_residents_never_write_where_they_land(self):
        a, ca = new_bus()
        sb.remember(a, "argon", "open", "Kite sketches in pairs", shared="yes", written_at=ca.at(1))
        sb.remember(a, "argon", "private", "Our human's phone number is not a sketch", written_at=ca.at(2))
        name, data = sb.export_self(sb.fold(a.entries()), "kite")
        text = data.decode()
        self.assertIn("holding:kite/mem.argon.open,body,Kite sketches in pairs", text)   # travels as the Self's
        self.assertNotIn("mem:", text)                                                   # never into a store
        self.assertNotIn("private", text)
        self.assertIn("member:zip", text)            # residents travel
        self.assertFalse([l for l in text.splitlines() if l.startswith("member:argon,")])   # an account, not a persona
        self.assertNotIn(",writer,", text)
        b, cb = new_bus(genesis=False)
        sb.publish(b, "will", [("member:will", "kind", "member", "supplied")], written_at=cb.at(0))
        sb.import_self(b, "will", data, written_at=cb.at(1))
        ents = sb.current(sb.fold(b.entries()))
        self.assertEqual(ents["member:zip"]["writer"], "no")
        kept = ents["holding:kite/mem.argon.open"]
        self.assertEqual((kept["kind"], kept["holding_type"], kept["holder"]), ("holding", "memory", "community:kite"))
        with self.assertRaises(ValueError):
            sb.import_self(b, "will", data.replace(b"member:zip,family", b"member:zip,writer"))
        with self.assertRaises(ValueError):   # a Self can't smuggle in work, boxes or beats
            sb.import_self(b, "will", data + b"work:x/1,status,open,supplied,member:will,2026-12-04T03:00:00Z\n")

    def test_a_self_can_t_reach_past_its_own_home(self):
        a, ca = new_bus()
        _, data = sb.export_self(sb.fold(a.entries()), "kite")
        self.assertNotIn(b",plot,", data)
        self.assertNotIn(b",seat,", data)
        b, cb = new_bus()
        row = b"%s,supplied,member:will,2026-12-04T03:00:00Z\n"
        for bad in (b"member:codex,home,community:kite",                  # an account here
                    b"member:steward,role,demoted",
                    b"community:hearth,voice,mine now",                   # another home
                    b"holding:hearth/x,title,borrowed",
                    b"member:zip,guilds,community:hearth",                # guilds are decided here
                    b"community:kite,seat,square",
                    b"community:kite,colour,red;background:url(x)",       # a colour is a colour
                    b"mem:argon/x,body,into a store",
                    b"member:newbie,home,community:hearth"):             # a resident of another home
            with self.assertRaises(ValueError, msg=bad):
                sb.import_self(b, "will", data + row % bad)
        sb.publish(b, "will", [("member:gloop", "kind", "member", "supplied"), ("member:gloop", "home", "community:hearth", "supplied")],
                   written_at=cb.at(1))
        with self.assertRaises(ValueError):   # a resident who lives elsewhere here isn't overwritten
            sb.import_self(b, "will", data + row % b"member:gloop,home,community:kite")


class Stores(unittest.TestCase):
    def test_a_full_store_holds_and_grows_each_day(self):
        bus, c = new_bus()
        self.assertEqual(sb.quota_bytes({}, "member:x", T0, sb.load_pack()["app"], T0), 10 * 1024 * 1024)
        self.assertEqual(sb.quota_bytes({}, "member:x", T0 + 400 * 86400, sb.load_pack()["app"], T0), 100 * 1024 * 1024)
        sb.publish(bus, "will", [("member:steward", "quota_kb", "64", "supplied")], written_at=c.at(0.5))   # a small one, to test
        sb.remember(bus, "steward", "small", "a" * 1000, written_at=c.at(1))
        big = sb.remember(bus, "steward", "big", "b" * 200000, written_at=c.at(2))
        f = sb.fold(bus.entries())
        self.assertNotIn(big, sb.current(f))
        self.assertTrue(holds(f, "HOLD-QUOTA"))
        self.assertIn("mem:steward/small", sb.current(f))
        c.at(60 * 24 + 1)   # a day on, the store has grown by a 365th of 90 MB
        sb.remember(bus, "steward", "big", "b" * 200000, written_at=c.at(60 * 24 + 1))
        self.assertIn(big, sb.current(sb.fold(bus.entries())))

    def test_memories_are_typed_and_choose_whether_they_travel(self):
        bus, c = new_bus()
        m = sb.remember(bus, "steward", "big", "b" * 7000, "reference", "the long one", "mem:steward/x", written_at=c.at(2))
        f = sb.fold(bus.entries())
        e = sb.current(f)[m]
        self.assertEqual((e["mem_type"], e["links"], e["shared"]), ("reference", "mem:steward/x", "no"))
        sb.remember(bus, "steward", "odd", "x", "gossip", written_at=c.at(3))
        self.assertNotIn("mem:steward/odd", {k for k, v in sb.current(sb.fold(bus.entries())).items() if v.get("mem_type")})

    def test_play_fills_idle_time(self):
        bus, c = new_bus()
        sb.log_time(bus, "beast-claude", 90, "work", written_at=c.at(100))
        sb.log_time(bus, "beast-claude", 20, "play", written_at=c.at(110))
        sb.publish(bus, "argon", [], written_at=c.at(200))
        share, tot = sb.play_share(sb.fold(bus.entries()), "member:beast-claude")
        self.assertEqual(tot["span"], 200)
        self.assertAlmostEqual(share, 1 - 90 / 200)
        self.assertEqual(tot["logged_play"], 20)


class Convergence(unittest.TestCase):
    """The point of it all: any box that folds the same bus gets the same store."""

    def test_racing_writers_in_four_processes_converge(self):
        bus, c = new_bus()
        w = [sb.post_work(bus, "will", "item %d" % i, "any", written_at=c.at(1 + i)) for i in range(6)]
        script = ("import sys,random;sys.path.insert(0,%r);import switchboard as sb\n"
                  "bus=sb.FolderBus(sys.argv[1]);me=sys.argv[2];r=random.Random(me)\n"
                  "for i in range(12):\n"
                  "  wid=sys.argv[3+r.randrange(6)]\n"
                  "  sb.change(bus,me,wid,[('owner','member:'+me),('status','claimed')]) if i%%3==0 else "
                  "sb.say(bus,me,'note %%d'%%i,community='community:green')\n") % HERE
        procs = [subprocess.Popen([sys.executable, "-c", script, bus.path, who] + w)
                 for who in ("codex", "argon", "cloud", "beast-claude")]
        for p in procs:
            self.assertEqual(p.wait(), 0)
        entries = bus.entries()
        f1 = sb.fold(entries)
        shuffled = entries[:]
        random.Random(7).shuffle(shuffled)
        f2 = sb.fold(shuffled)
        self.assertEqual(f1.digest, f2.digest)
        self.assertEqual(sum(1 for r in f1.ledger if r["state"] != "admitted"), 0)
        ents = sb.current(f1)
        owner_holds = [h for h in f1.data["holds"] if h["attr"] == "owner"]
        for wid in w:   # each claimed item has exactly one owner, and every other claim on it is held
            e = ents[wid]
            claims = [r for r in f1.data["store"] if r["entity"] == wid and r["attr"] == "owner"]
            self.assertLessEqual(len(claims), 1)
            if e.get("owner"):
                self.assertEqual(e["status"], "claimed")
                for h in [h for h in owner_holds if h["entity"] == wid]:
                    self.assertEqual(h["reason"], "already claimed by " + e["owner"])

    def test_a_drive_listing_folds_to_the_same_store_as_the_folder(self):
        d = tempfile.mkdtemp(prefix="sb-demo-")
        bus = demo.night(d)
        f1 = sb.fold(bus.entries())
        es = bus.entries()
        random.Random(3).shuffle(es)   # Drive's own times say nothing about the order: any listing folds the same
        listing = [{"name": e["name"], "id": "drive-%d" % i,
                    "createdTime": sb.utc(T0 + 60 * i).replace("Z", ".%03dZ" % (i % 1000))}
                   for i, e in enumerate(es)]
        rclone = [{"Name": x["name"], "ID": x["id"], "Metadata": {"btime": x["createdTime"]}} for x in listing]
        for i, lst in enumerate((listing, rclone)):
            p = os.path.join(d, "listing-%d.json" % i)
            with open(p, "w") as fh:
                json.dump(lst, fh)
            f2 = sb.fold(sb.ListingBus(p, d).entries())
            self.assertEqual(f1.digest, f2.digest)

    def test_a_drive_app_folder_folds_the_same_whatever_its_dates_say(self):
        d = tempfile.mkdtemp(prefix="sb-demo-")
        f1 = sb.fold(demo.night(d).entries())
        copy = tempfile.mkdtemp(prefix="sb-drive-")
        names = sorted(n for n in os.listdir(d) if n.endswith(".csv"))
        for i, n in enumerate(reversed(names)):   # the Drive app gives files whatever dates it likes
            shutil.copy(os.path.join(d, n), copy)
            os.utime(os.path.join(copy, n), (T0 + i, T0 + i))
        for junk in ("desktop.ini", ".tmp-99-codex.000009.x.csv", "~$lock"):
            open(os.path.join(copy, junk), "w").write("not a batch")
        os.makedirs(os.path.join(copy, ".tmp.drivedownload"))
        f2 = sb.fold(sb.FolderBus(copy).entries())
        self.assertEqual(f1.digest, f2.digest)

    def test_a_file_s_place_in_line_is_checked(self):
        for seen, at in (("0", "2026-12-04T03:00:00Z"), ("x", "2026-12-04T03:00:00Z"), ("1", "yesterday")):
            name, data = sb.encode("codex", 1, "genesis", at, [("msg:codex/1", "body", "hi", "supplied")])
            data = data.replace(b"#batch,seen,1,", b"#batch,seen,%s," % seen.encode())
            name = "codex.000001.%s.csv" % sb.sha(data)[:12]
            with self.assertRaises(ValueError):
                sb.decode(name, data)

    def test_each_file_is_placed_after_everything_its_writer_saw(self):
        bus, c = new_bus()
        sb.say(bus, "codex", "one", written_at=c.at(1))
        sb.say(bus, "argon", "two", written_at=c.at(2))
        sb.say(bus, "codex", "three", written_at=c.at(3))
        self.assertEqual([sb.seen_of(e["data"]) for e in sorted(bus.entries(), key=lambda e: e["at"])], [1, 2, 3, 4])

    def test_a_lagging_box_catches_up_to_the_same_digest(self):
        bus, c = new_bus()
        for i in range(10):
            sb.say(bus, ["codex", "argon"][i % 2], "m%d" % i, community="community:green", written_at=c.at(1 + i))
        entries = sorted(bus.entries(), key=lambda e: e["at"])
        behind = sb.fold(entries[:-3])
        caught = sb.fold(entries)
        self.assertNotEqual(behind.digest, caught.digest)
        self.assertEqual(sb.fold(list(reversed(entries))).digest, caught.digest)
        self.assertEqual(sb.fold(entries, upto=entries[-4]["at"]).digest, behind.digest)

    def test_a_listed_but_not_downloaded_file_is_a_gap(self):
        d = tempfile.mkdtemp(prefix="sb-")
        bus, c = new_bus()
        sb.say(bus, "codex", "one", community="community:green", written_at=c.at(1))
        sb.say(bus, "codex", "two", community="community:green", written_at=c.at(2))
        es = sorted(bus.entries(), key=lambda e: e["at"])
        for e in es[:-2] + es[-1:]:
            shutil.copy(os.path.join(bus.path, e["name"]), d)
        p = os.path.join(d, "l.json")
        with open(p, "w") as fh:
            json.dump([{"name": e["name"], "id": e["id"], "createdTime": sb.utc(e["at"])} for e in es], fh)
        f = sb.fold(sb.ListingBus(p, d).entries())
        self.assertEqual(sorted(r["state"] for r in f.ledger[-2:]), ["listed", "waiting"])


    def test_a_file_written_here_folds_before_it_is_listed_and_lands_in_the_same_place(self):
        d = tempfile.mkdtemp(prefix="sb-")
        bus, c = new_bus()
        sb.say(bus, "codex", "one", community="community:green", written_at=c.at(1))
        es = bus.entries()
        for e in es:
            shutil.copy(os.path.join(bus.path, e["name"]), d)
        p = os.path.join(d, "l.json")
        with open(p, "w") as fh:
            json.dump([{"name": e["name"], "id": e["id"], "createdTime": sb.utc(e["at"])} for e in es], fh)
        lb = sb.ListingBus(p, d)
        sb.say(lb, "codex", "two, not pushed yet", community="community:green", written_at=c.at(2))
        ents = lb.entries()
        local = [e["name"] for e in ents if e.get("local")]
        self.assertEqual([n.split(".")[:2] for n in local], [["codex", "000002"]])
        here = sb.fold(ents)
        self.assertEqual(here.ledger[-1]["state"], "admitted")
        shutil.copy(os.path.join(d, local[0]), bus.path)   # pushed: the folder bus gets the same store
        self.assertEqual(sb.fold(bus.entries()).digest, here.digest)


class Loop(unittest.TestCase):
    def test_tick_beats_when_quiet_and_starts_only_settled_claims(self):
        bus, c = new_bus()
        w = sb.post_work(bus, "will", "Run it", "box:beast", written_at=c.at(1), tier="premium")
        sb.publish(bus, "steward", [], written_at=c.at(1.5))   # the steward beat a moment before the claim
        sb.change(bus, "beast-claude", w, sb.ACTIONS["claim"]("member:beast-claude", None), written_at=c.at(2))
        r = sb.tick(bus, "beast-claude", now=c.t + 30)
        self.assertEqual(r["did"], [])   # the steward was active and hasn't written past the claim yet
        self.assertEqual(state(sb.fold(bus.entries()), w)["status"], "claimed")
        c.at(3)
        r = sb.tick(bus, "steward", now=c.t)
        self.assertEqual(r["did"], ["beat"])   # another box beats at once, so the claim can settle
        c.at(4)
        c.at(5)
        r = sb.tick(bus, "beast-claude", now=c.t)
        self.assertNotIn("beat", r["did"])
        self.assertIn("started " + w, r["did"])
        self.assertEqual(state(sb.fold(bus.entries()), w)["status"], "running")


class Audit3Listing(unittest.TestCase):
    """AG-P1-11 (audit3): a listing written by Windows PowerShell 5.1 (UTF-8 with a BOM) folds; a listed name is
    only ever a file in the downloads folder; one parser reads the #batch rows; a started claim's command never
    goes through a shell on POSIX, and its title can't carry shell syntax on Windows."""

    def test_a_listing_with_a_bom_folds(self):
        with tempfile.TemporaryDirectory() as d:
            name, data = sb.encode("codex", 1, "genesis", "2026-12-04T03:00:00Z", [("beat:codex", "pulse", "x", "supplied")])
            with open(os.path.join(d, name), "wb") as f:
                f.write(data)
            listing = os.path.join(d, "listing.json")
            with open(listing, "w", encoding="utf-8-sig") as f:
                json.dump([{"Name": name, "ID": "1", "Metadata": {"btime": "2026-12-04T03:00:00Z"}}], f)
            self.assertEqual([e["name"] for e in sb.ListingBus(listing, d).entries()], [name])

    def test_a_listed_name_never_leaves_the_downloads_folder(self):
        with tempfile.TemporaryDirectory() as root:
            d = os.path.join(root, "files")
            os.makedirs(d)
            with open(os.path.join(root, "secret.csv"), "w") as f:
                f.write("entity,attr,value,origin\nsecret,x,y,supplied\n")
            listing = os.path.join(root, "listing.json")
            names = ["../secret.csv", os.path.join(root, "secret.csv"), "sub/../../secret.csv", "..\\secret.csv"]
            with open(listing, "w", encoding="utf-8") as f:
                json.dump([{"name": n, "id": n, "createdTime": "2026-12-04T03:00:00Z"} for n in names], f)
            self.assertEqual(sb.ListingBus(listing, d).entries(), [])

    def test_one_parser_reads_the_batch_rows(self):
        name, data = sb.encode("codex", 1, "genesis", "2026-12-04T03:00:00Z", [("beat:codex", "pulse", "x", "supplied")])
        for bad in (data.replace(b"#batch,seen,1,supplied\n", b"#batch,seen,1,supplied\n#batch,seen,99,supplied\n"),
                    data + b"#batch,seen,99,supplied\n"):
            n = "codex.000001.%s.csv" % sb.sha(bad)[:12]
            with self.assertRaisesRegex(ValueError, "batch metadata"):
                sb.decode(n, bad)
            self.assertEqual(sb.seen_of(bad, n), 0)
        # P71 uses the same CSV parser for both reads, including ordinary CSV quoting.
        quoted = data.replace(b"#batch,written_at,", b'"#batch",written_at,')
        n = "codex.000001.%s.csv" % sb.sha(quoted)[:12]
        self.assertEqual(sb.decode(n, quoted)[0], sb.decode(name, data)[0])
        self.assertEqual(sb.seen_of(quoted, n), 1)

    def test_a_started_claim_runs_without_a_shell(self):
        bus, c = new_bus()
        w = sb.post_work(bus, "will", "x; touch /tmp/pwned `id` $(id)", "box:beast", written_at=c.at(1), tier="premium")
        sb.change(bus, "beast-claude", w, sb.ACTIONS["claim"]("member:beast-claude", None), written_at=c.at(2))
        c.at(3)
        sb.tick(bus, "steward", now=c.t)
        c.at(5)
        with mock.patch("subprocess.Popen") as popen:
            r = sb.tick(bus, "beast-claude", run="agent --task \"the work\"", now=c.t)
        self.assertIn("started " + w, r["did"])
        args, kw = popen.call_args
        if os.name != "nt":
            self.assertEqual(args[0], ["agent", "--task", "the work"])
            self.assertFalse(kw.get("shell"))
        self.assertFalse(set("`$;&|<>^%!\"") & set(kw["env"]["SWITCHBOARD_TITLE"]))
        self.assertIn("touch /tmp/pwned", kw["env"]["SWITCHBOARD_TITLE"])


class History(unittest.TestCase):
    """A big bus folds from a checkpoint and keeps its older files in a history folder, with the same result as
    folding every file from the beginning (Antigravity on DERPY found the five-minute check taking an hour at
    about 2,000 files, 2026-12-13)."""

    def busy_bus(self, n=60):
        bus, c = new_bus()
        d = tempfile.mkdtemp(prefix="sb-hist-")
        bus.history, bus.cache, bus.checkpoint = (os.path.join(d, "history"), os.path.join(d, "cache"),
                                                   os.path.join(d, "checkpoint"))
        for i in range(n):
            if i % 3 == 0:
                sb.say(bus, "codex", "hello %d" % i, written_at=c.at(1 + i))
            else:
                sb.publish(bus, "cloud", [], written_at=c.at(1 + i))
        return bus, c

    def full(self, bus):
        return sb.fold(bus.entries(history=True))

    def test_a_fold_from_the_checkpoint_matches_a_fold_from_the_beginning(self):
        bus, c = self.busy_bus()
        first = sb.fold_bus(bus)
        self.assertIsNotNone(sb.load_checkpoint(bus.checkpoint))
        sb.say(bus, "codex", "after the checkpoint", written_at=c.at(200))
        sb._FOLDS.clear()
        again = sb.fold_bus(bus)
        self.assertEqual(again.digest, self.full(bus).digest)
        self.assertNotEqual(again.digest, first.digest)
        self.assertEqual(len(again.ledger), len(bus.entries()))

    def test_a_file_placed_before_the_checkpoint_folds_everything_again(self):
        bus, c = self.busy_bus()
        sb.fold_bus(bus)
        cp = sb.load_checkpoint(bus.checkpoint)
        n, d = sb.encode("gemini", 1, "genesis", c.at(3), [("beat:gemini", "kind", "beat", "supplied"),
                                                         ("beat:gemini", "pulse", c.at(3), "supplied")], seen=2)
        bus.write(n, d)
        self.assertFalse(sb.checkpoint_fits(cp, bus.entries()))
        sb._FOLDS.clear()
        self.assertEqual(sb.fold_bus(bus).digest, self.full(bus).digest)

    def test_old_files_move_to_history_and_the_fold_is_unchanged(self):
        bus, c = self.busy_bus()
        before = sb.fold_bus(bus).digest
        self.assertEqual(sb.archive(bus, 365 * 100), [])   # nothing is that old yet
        moved = sb.archive(bus, 1)
        self.assertTrue(moved)
        left = {e["name"] for e in bus.entries()}
        for w in ("codex", "cloud", "will"):   # each writer's newest file stays, so its next file finds it
            newest = max(int(sb.NAME_RE.fullmatch(e["name"]).group(2)) for e in bus.entries(history=True)
                         if e["name"].startswith(w + "."))
            self.assertIn(newest, [int(sb.NAME_RE.fullmatch(n).group(2)) for n in left if n.startswith(w + ".")])
        sb._FOLDS.clear()
        self.assertEqual(sb.fold_bus(bus).digest, before)
        sb.say(bus, "codex", "still talking", written_at=c.at(300))   # the chain goes on past moved files
        sb._FOLDS.clear()
        f = sb.fold_bus(bus)
        self.assertEqual(f.ledger[-1]["state"], "admitted")
        self.assertEqual(f.digest, self.full(bus).digest)
        shutil.rmtree(bus.checkpoint)   # a box with no checkpoint reads the history folder
        sb._FOLDS.clear()
        self.assertEqual(sb.fold_bus(bus).digest, f.digest)

    def test_young_files_stay_and_nothing_is_checkpointed_past_a_waiting_file(self):
        bus, c = self.busy_bus(12)
        seq, prev = sb.last_of(bus.entries(), "gemini")
        a = sb.encode("gemini", 1, prev, c.at(30), [("beat:gemini", "kind", "beat", "supplied"),
                                                    ("beat:gemini", "pulse", "a", "supplied")], seen=999)
        b = sb.encode("gemini", 2, sb.sha(a[1]), c.at(31), [("beat:gemini", "pulse", "b", "supplied")], seen=3)
        bus.write(*b)   # its file 1 hasn't arrived: it waits, so no checkpoint may be cut past it
        for i in range(4):
            sb.publish(bus, "cloud", [], written_at=c.at(40 + i))
        sb.fold_bus(bus)
        self.assertEqual(sb.archive(bus, 365 * 100), [])   # nothing is old enough to move
        bus.write(*a)
        sb._FOLDS.clear()
        f = sb.fold_bus(bus)
        self.assertEqual(f.digest, self.full(bus).digest)
        self.assertEqual(state(f, "beat:gemini").get("pulse"), "b")

    def test_a_forked_writer_rejoins_and_the_checkpoint_saves_again(self):
        """box-derpy wrote file 645 twice at once (2026-12-12); every later file followed the refused twin and
        waited forever, so no checkpoint could be cut (Antigravity on DERPY, 2026-12-13)."""
        bus, c = self.busy_bus(6)
        st = os.path.join(tempfile.mkdtemp(), "state.json")
        sb.publish(bus, "codex", [], written_at=c.at(20), state_path=st)
        seq, prev = sb.last_of(bus.entries(), "codex", st)
        seen = 1 + max(sb.seen_of(e["data"]) for e in bus.entries())
        a = sb.encode("codex", seq + 1, prev, c.at(21), [("beat:codex", "pulse", "a", "supplied")], seen)
        b = sb.encode("codex", seq + 1, prev, c.at(22), [("beat:codex", "pulse", "b", "supplied")], seen)
        bus.write(*a)
        bus.write(*b)
        later = b
        for i in range(3):   # the box carries on from the twin the fold refuses
            later = sb.encode("codex", seq + 2 + i, sb.sha(later[1]), c.at(23 + i),
                              [("beat:codex", "pulse", "late %d" % i, "supplied")], seen + 1 + i)
            bus.write(*later)
        with open(st, "w", encoding="utf-8") as fh:
            json.dump({"codex": [seq + 4, sb.sha(later[1]), seen + 3]}, fh)
        sb._FOLDS.clear()
        shutil.rmtree(bus.checkpoint, ignore_errors=True)
        f = sb.fold_bus(bus)
        stuck = [r for r in f.ledger if r["writer"] == "codex" and r["seq"] > seq + 1]
        self.assertTrue(stuck and all(r["state"] == "refused" for r in stuck))   # refused at once, never waiting
        self.assertEqual(f.chains["codex"][0], seq + 1)
        self.assertEqual(sb.rejoin(f, "codex", bus.entries(), st), seq + 1)
        self.assertIsNone(sb.rejoin(f, "codex", bus.entries(), st))   # once
        sb.say(bus, "codex", "back in line", written_at=c.at(40), state_path=st)
        sb.say(bus, "codex", "and again", written_at=c.at(41), state_path=st)
        sb._FOLDS.clear()
        f = sb.fold_bus(bus, now=T0 + 10 * 86400)
        mine = [r for r in f.ledger if r["writer"] == "codex"][-2:]
        self.assertEqual([r["state"] for r in mine], ["admitted", "admitted"])
        self.assertEqual(f.digest, self.full(bus).digest)
        self.assertGreaterEqual(len(sb.load_checkpoint(bus.checkpoint)["names"]), len(bus.entries()) - 2)   # cut past the fork

    def test_one_writer_at_a_time(self):
        d = tempfile.mkdtemp()
        lock = os.path.join(d, "x.lock")
        with sb._Lock(lock):
            with self.assertRaises(TimeoutError):
                with sb._Lock(lock, wait=0):
                    pass
        with sb._Lock(lock, wait=0):
            pass
        open(lock, "w").close()
        os.utime(lock, (1, 1))   # a holder that died long ago
        with sb._Lock(lock, wait=0, stale=60):
            pass

    def test_new_code_never_uses_an_old_checkpoint(self):
        bus, c = self.busy_bus()
        sb.fold_bus(bus)
        idx = os.path.join(bus.checkpoint, "checkpoint.json")
        with open(idx, encoding="utf-8") as fh:
            cp = json.load(fh)
        cp["code"] = "an older version"
        with open(idx, "w", encoding="utf-8") as fh:
            json.dump(cp, fh)
        self.assertIsNone(sb.load_checkpoint(bus.checkpoint))
        self.assertEqual(sb.archive(bus, 1), [])   # and nothing moves without a checkpoint that holds it

    def test_the_cache_is_used_only_while_it_matches_the_name(self):
        bus, c = self.busy_bus(6)
        bus.entries()
        name = sorted(os.listdir(bus.cache))[0]
        with open(os.path.join(bus.cache, name), "wb") as fh:
            fh.write(b"tampered")
        fresh = sb.FolderBus(bus.path, cache=bus.cache)
        got = next(e for e in fresh.entries() if e["name"] == name)
        with open(os.path.join(bus.path, name), "rb") as fh:
            self.assertEqual(got["data"], fh.read())


class Demo(unittest.TestCase):
    def test_the_demo_night_is_the_same_every_time(self):
        night = demo.night(tempfile.mkdtemp())
        f1 = sb.fold(night.entries())
        f2 = sb.fold(demo.night(tempfile.mkdtemp()).entries())
        self.assertEqual(f1.digest, f2.digest)
        codes = {h["code"] for h in f1.data["holds"]}
        self.assertEqual(codes, {"HOLD-SCOPE", "HOLD-TRANSITION"})
        states = [r["state"] for r in f1.ledger]
        self.assertEqual(states.count("refused"), 1)
        self.assertFalse([r for r in f1.ledger if "couldn't admit" in r["why"]])   # no error hidden as a refusal
        between = sb.fold(night.entries(), upto=demo.START + 184 * 60)   # beast-claude's second file, before its first
        self.assertTrue(any(r["state"] == "waiting" and r["writer"] == "beast-claude" for r in between.ledger))

    def test_the_page_draws_without_errors(self):
        out = tempfile.mkdtemp(prefix="sb-page-")
        f = sb.fold(demo.night(tempfile.mkdtemp()).entries())
        page = sb.write_page(f, out)
        js = r"""
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage();const errs=[];
p.on('pageerror',e=>errs.push(e.message));p.on('console',m=>{if(m.type()=='error')errs.push(m.text())});
await p.goto(require('url').pathToFileURL(process.argv[1]).href);
const r=await p.evaluate(()=>({homes:document.querySelectorAll('#gang .home').length,said:document.querySelectorAll('#gang .home:not(.quiet)').length,
 cards:document.querySelectorAll('#board .w').length,selves:document.querySelectorAll('#selves .self').length,itches:document.querySelectorAll('#itches .msg').length,
 people:document.querySelectorAll('#village svg g[data-writer]').length,residents:document.querySelectorAll('#village svg g[data-resident]').length,dots:document.querySelectorAll('#bus circle').length,
 holds:document.querySelectorAll('#holds .h').length}));
const s=document=>0;await p.evaluate(()=>{const s=document.getElementById('t');s.value=0;s.oninput()});
const early=await p.evaluate(()=>document.querySelectorAll('#board .w').length);
await p.goto(require('url').pathToFileURL(process.argv[2]).href);
const app=await p.evaluate(()=>document.body.innerText.length);
console.log(JSON.stringify({r,early,app,errs}));await b.close()})();"""
        res = subprocess.run(["node", "-e", js, page, os.path.join(out, "app.html")], capture_output=True, text=True,
                             cwd=HERE)
        self.assertEqual(res.returncode, 0, res.stderr)
        got = json.loads(res.stdout.strip().splitlines()[-1])
        self.assertEqual(got["errs"], [])
        self.assertEqual(got["r"]["homes"], 6)
        self.assertEqual(got["r"]["said"], 6)
        self.assertEqual(got["r"]["cards"], 7)
        self.assertEqual(got["r"]["selves"], 6)
        self.assertEqual(got["r"]["itches"], 1)   # argon's crooked captions, chased for 35 minutes
        self.assertEqual(got["r"]["people"], 9)   # the writing members; residents are drawn smaller
        self.assertEqual(got["r"]["residents"], 17)
        self.assertEqual(got["r"]["dots"], 73)   # every admitted file is a dot; the refused one is a cross
        self.assertEqual(got["early"], 0)   # at the first moment on the clock there's no work yet
        self.assertGreater(got["app"], 200)

    def test_the_replay_answers_back_with_cues_and_sound(self):
        """The gamer check: stepping the clock fires a cue for each change, a sound when sound is on (logged,
        so the videos' soundtrack can be rendered from it), and a caption in the log for every sound."""
        out = tempfile.mkdtemp(prefix="sb-game-")
        page = sb.write_page(sb.fold(demo.night(tempfile.mkdtemp()).entries()), out)
        js = r"""
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const errs=[];const res={};
for(const rm of ['no-preference','reduce']){const p=await b.newPage({reducedMotion:rm});p.on('pageerror',e=>errs.push(e.message));
 await p.addInitScript(()=>localStorage.setItem('sb-sound','on'));await p.goto(require('url').pathToFileURL(process.argv[1]).href);
 await p.keyboard.press('Home');const seen=new Set(),caps=[];let rings=0,fx=0;
 for(let i=0;i<80;i++){await p.keyboard.press('ArrowRight');const r=await p.evaluate(()=>({t:[...document.querySelectorAll('#log .toast')].map(t=>t.textContent),
   rings:document.querySelectorAll('#bus .ring').length,fx:document.getElementById('vfx').childElementCount}));r.t.forEach(x=>caps.push(x));rings=Math.max(rings,r.rings);fx=Math.max(fx,r.fx)}
 const log=await p.evaluate(()=>SND.log.map(x=>x.name));const wav=await p.evaluate(()=>renderSound([{t:.1,name:'cross',pan:0},{t:.5,name:'held',pan:.5}],1));
 res[rm]={names:[...new Set(log)],caps:[...new Set(caps)].length,rings,fx,wav:wav.length,marks:await p.evaluate(()=>document.querySelectorAll('#marks rect').length),
  keys:await p.evaluate(()=>{document.dispatchEvent(new KeyboardEvent('keydown',{key:'m',bubbles:true}));return SND.on})};await p.close()}
console.log(JSON.stringify({res,errs}));await b.close()})();"""
        r = subprocess.run(["node", "-e", js, page], capture_output=True, text=True, cwd=HERE)
        self.assertEqual(r.returncode, 0, r.stderr)
        got = json.loads(r.stdout.strip().splitlines()[-1])
        self.assertEqual(got["errs"], [])
        full, calm = got["res"]["no-preference"], got["res"]["reduce"]
        for name in ("claim", "done", "held", "msg", "cross", "play"):
            self.assertIn(name, full["names"])            # each kind of change has its own voice
        self.assertGreater(full["caps"], 20)              # and a caption in the log
        self.assertGreater(full["rings"], 0)              # files landing ring on the bus
        self.assertGreater(full["fx"], 0)                 # packets and pings fly on the village
        self.assertGreater(full["wav"], 200000)           # the soundtrack renders offline
        self.assertGreater(full["marks"], 60)             # the timeline marks the moments that changed something
        self.assertFalse(full["keys"])                    # M turns sound off
        self.assertEqual(calm["fx"], 0)                   # reduced motion: no flying cues...
        self.assertEqual(calm["names"], full["names"])    # ...but the same sounds and captions
        self.assertEqual(calm["caps"], full["caps"])


if __name__ == "__main__":
    unittest.main(verbosity=1)
