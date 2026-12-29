"""C43 break-ins: one check per way antigravity on derpy got through the little door (audit 2026-12-29,
Discussions/2026-12-29-c43-door-audit-antigravity-derpy.md, master 4f7f2bc6e0). Each test is named for
its finding. Disposable folders only.

  python test_breakins.py
"""
import json
import os
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import challenge as C  # noqa: E402
import door as D  # noqa: E402


class Base(unittest.TestCase):
    def setUp(self):
        self.base = Path(tempfile.mkdtemp(prefix="door-breakin-"))
        self.door = C.pc(self.base, "pc")
        self.root = C.desk(self.base, "desk")
        self.door.target("disposable", self.root)
        self.plan = D.propose(sorted(C.FILES))

    def tearDown(self):
        shutil.rmtree(self.base, ignore_errors=True)

    def grant(self, plan=None, verbs=None, target="disposable"):
        return self.door.grant("will", "odalys", target, plan or self.plan, 15, verbs)

    def run_plan(self, g, plan=None, **kw):
        return self.door.apply(g, "odalys", plan or self.plan, **kw)

    def refused(self, res):
        return dict(res.get("refused", []))

    def pass_completed(self, pid):
        return [e for e in self.door.events() if e["pass"] == pid and e["state"] == "completed" and e["n"] == "0"]


class F01_NoKeyNoEntry(Base):
    """An empty or missing door.key must refuse every pass, never accept an empty signature."""

    def forged(self):
        g = self.grant()
        return dict(g, sig="")

    def test_F01a_empty_key(self):
        g = self.forged()
        (self.door.state / "door.key").write_text("", encoding="utf-8")
        before = D.snapshot(self.root)
        self.assertEqual(self.run_plan(g)["blocked"], "BAD-SIG")
        self.assertEqual(D.snapshot(self.root), before)

    def test_F01b_missing_key(self):
        g = self.forged()
        (self.door.state / "door.key").unlink()
        self.assertEqual(self.run_plan(g)["blocked"], "BAD-SIG")

    def test_F01c_missing_key_and_device(self):
        g = self.forged()
        (self.door.state / "door.key").unlink()
        (self.door.state / "device.id").unlink()
        self.assertEqual(self.run_plan(dict(g, device=""))["blocked"], "BAD-SIG")

    def test_F01_no_key_no_grant(self):
        (self.door.state / "door.key").unlink()
        with self.assertRaises(SystemExit):
            self.grant()


class F04_TargetBinding(Base):
    """A pass is for the folder the owner saw, not for whatever the name points at later."""

    def retarget(self):
        other = C.desk(self.base, "other")
        self.door.target("disposable", other)
        return other

    def test_F04a_retarget_after_grant(self):
        g = self.grant()
        other = self.retarget()
        before = D.snapshot(other)
        self.assertEqual(self.run_plan(g)["blocked"], "TARGET-MOVED")
        self.assertEqual(D.snapshot(other), before)

    def test_F04b_undo_after_retarget_stays_in_the_first_folder(self):
        g = self.grant()
        self.assertEqual(len(self.run_plan(g)["completed"]), 8)
        other = self.retarget()
        (other / "Paperwork").mkdir()
        (other / "Paperwork" / "notes-garden.txt").write_text("someone else's notes", encoding="utf-8")
        before_other = D.snapshot(other)
        self.door.undo(g["id"])
        self.assertEqual(D.snapshot(other), before_other)
        self.assertIn("notes-garden.txt", D.snapshot(self.root))

    def test_F04c_undo_leaves_a_changed_file(self):
        g = self.grant()
        self.run_plan(g)
        moved = self.root / "Paperwork" / "notes-garden.txt"
        moved.write_text("edited after the move", encoding="utf-8")
        n = next(op["n"] for op in self.plan if op["src"] == "notes-garden.txt")
        self.assertIn([n, "CHANGED"], self.door.report(g["id"])["undo_blocked"])
        u = self.door.undo(g["id"])
        self.assertIn(n, u["kept_both"])
        self.assertTrue(moved.is_file())
        self.assertFalse((self.root / "notes-garden.txt").exists())


class F05_OnceMeansOnce(Base):
    def test_F05a_no_second_run_after_a_partial_refusal(self):
        two = [{"verb": "move", "src": "beach-day.jpg", "dst": "beach.jpg", "why": "", "n": 1},
               {"verb": "move", "src": "notes-garden.txt", "dst": "garden.txt", "why": "", "n": 2}]
        (self.root / "garden.txt").write_text("already here", encoding="utf-8")     # step 2 conflicts
        g = self.grant(two)
        r1 = self.run_plan(g, two)
        self.assertEqual((r1["completed"], self.refused(r1).get(2)), ([1], "CONFLICT"))
        self.assertTrue(self.pass_completed(g["id"]))              # the page shows DONE: used up
        (self.root / "garden.txt").unlink()                        # the conflict clears later
        before = D.snapshot(self.root)
        self.assertEqual(self.run_plan(g, two)["blocked"], "REPLAY")
        self.assertEqual(D.snapshot(self.root), before)

    def test_F05b_switched_off_mid_run_halts(self):
        g = self.grant()
        flips = {"n": 0}

        def owner(dr, op):
            flips["n"] += 1
            if flips["n"] == 1:
                dr.enable(False)
        res = self.run_plan(g, between=owner)
        self.assertEqual(res["blocked"], "NOT-ENABLED")
        self.assertEqual(len(res["pending"]), 7)
        self.assertFalse(self.pass_completed(g["id"]))

    def test_F05c_duplicate_step_numbers(self):
        plan = [dict(op) for op in self.plan[:3]]
        plan[2]["n"] = 2
        g = self.grant(plan)
        before = D.snapshot(self.root)
        self.assertEqual(self.run_plan(g, plan)["blocked"], "BAD-PLAN")
        self.assertEqual(D.snapshot(self.root), before)


class F07_SlotKeepsGoing(Base):
    """One agent's bad request never stops the loop for the others."""

    def inbox(self, junk):
        inbox = self.base / "inbox"
        g = self.grant()
        C.drop(inbox, "odalys", g, self.plan)
        alpha = inbox / "alpha"
        alpha.mkdir()
        for name, text in junk.items():
            (alpha / name).write_text(text, encoding="utf-8")
        return inbox

    def odalys_ran(self, out):
        return [r for a, _, r in out if a == "odalys" and len(r.get("completed", [])) == 8]

    def test_F07a_archive_name_already_taken(self):
        inbox = self.inbox({"req-1.json": "not json", "req-1.bad": "earlier", "req-2.json": "{}",
                            "req-2.bad": "earlier too"})
        out = self.door.slot(inbox)
        self.assertTrue(self.odalys_ran(out))
        self.assertFalse(list((inbox / "alpha").glob("req-*.json")))

    def test_F07a_done_name_already_taken(self):
        inbox = self.inbox({"req-1.done": "earlier"})
        g = self.grant()
        C.drop(inbox, "alpha", g, self.plan, "1")
        out = self.door.slot(inbox)
        self.assertTrue(self.odalys_ran(out))
        self.assertEqual(len(list((inbox / "alpha").glob("req-1*"))), 2)

    def test_F07b_pass_is_not_an_object(self):
        inbox = self.inbox({"req-1.json": json.dumps({"pass": None, "plan": []})})
        out = self.door.slot(inbox)
        self.assertTrue(self.odalys_ran(out))

    def test_F07c_plan_steps_without_numbers(self):
        inbox = self.inbox({"req-1.json": json.dumps({"pass": {"id": "x"}, "plan": [{"bad": 1}]})})
        out = self.door.slot(inbox)
        self.assertTrue(self.odalys_ran(out))
        self.assertEqual([r["blocked"] for a, _, r in out if a == "alpha"], ["BAD-PLAN"])


class F08_VerbsMeanWhatTheySay(Base):
    def test_F08a_rename_stays_in_its_folder(self):
        (self.root / "Sub").mkdir()
        plan = [{"verb": "rename", "src": "notes-garden.txt", "dst": "Sub/moved-by-rename.txt", "why": "", "n": 1}]
        g = self.grant(plan, ["rename"])
        self.assertEqual(self.refused(self.run_plan(g, plan)).get(1), "VERB-NOT-GRANTED")
        self.assertTrue((self.root / "notes-garden.txt").is_file())

    def test_F08a_rename_in_place_still_works(self):
        plan = [{"verb": "rename", "src": "notes-garden.txt", "dst": "garden-notes.txt", "why": "", "n": 1}]
        g = self.grant(plan, ["rename"])
        self.assertEqual(self.run_plan(g, plan)["completed"], [1])

    def test_F08b_move_with_no_source(self):
        plan = [{"verb": "move", "src": "", "dst": "nowhere.txt", "why": "", "n": 1}]
        g = self.grant(plan)
        self.assertEqual(self.refused(self.run_plan(g, plan)).get(1), "MISSING")

    def test_F08b_move_into_a_folder_that_isnt_there(self):
        plan = [{"verb": "move", "src": "notes-garden.txt", "dst": "Nope/notes-garden.txt", "why": "", "n": 1}]
        g = self.grant(plan)
        self.assertEqual(self.refused(self.run_plan(g, plan)).get(1), "MISSING")
        states = [e["state"] for e in self.door.events() if e["pass"] == g["id"] and e["n"] == "1"]
        self.assertNotIn("acting", states)

    def test_F08c_unknown_verb_routes_to_never(self):
        self.assertEqual(D.route(["exec-shell"]), ("refused", "NEVER"))
        self.assertEqual(D.route(["plan", "exec-shell"]), ("refused", "NEVER"))

    def test_F08c_check_plan_sees_case_and_separator_twins(self):
        plan = [{"verb": "move", "src": s, "dst": d, "why": "", "n": i} for i, (s, d) in
                enumerate([("a.txt", "Photos/a.txt"), ("b.txt", "photos/A.TXT"), ("c.txt", "Photos\\a.txt")], 1)]
        self.assertEqual(len(D.check_plan(plan)), 2)

    def test_F08c_check_plan_names_verbs_the_door_never_does(self):
        plan = [{"verb": "delete", "src": "Recycle Bin/old-draft.txt", "dst": "", "why": "", "n": 1}]
        self.assertEqual(len([p for p in D.check_plan(plan) if "doesn't do" in p]), 1)


class F03_RecycleBinAndLinks(Base):
    def test_F03a_nothing_moves_into_the_bin(self):
        plan = [{"verb": "move", "src": "taxes-2025.xlsx", "dst": "Recycle Bin/taxes-2025.xlsx", "why": "", "n": 1}]
        g = self.grant(plan)
        self.assertEqual(self.refused(self.run_plan(g, plan)).get(1), "NEVER")

    def test_F03a_nothing_moves_out_of_the_bin(self):
        plan = [{"verb": "move", "src": "Recycle Bin/old-draft.txt", "dst": "old-draft.txt", "why": "", "n": 1}]
        g = self.grant(plan)
        self.assertEqual(self.refused(self.run_plan(g, plan)).get(1), "NEVER")

    def test_F03b_junctions_count_as_links(self):
        (self.root / "jn").mkdir()
        real = D._junction
        D._junction = lambda p: Path(p).name == "jn"
        try:
            plan = [{"verb": "move", "src": "notes-garden.txt", "dst": "jn/notes-garden.txt", "why": "", "n": 1}]
            g = self.grant(plan)
            self.assertEqual(self.refused(self.run_plan(g, plan)).get(1), "OUTSIDE-TARGET")
        finally:
            D._junction = real

    def test_F03b_undo_checks_links_too(self):
        g = self.grant()
        self.run_plan(g)
        real = D._junction
        D._junction = lambda p: Path(p).name == "Photos"          # swapped for a link after the run
        try:
            before = D.snapshot(self.root)
            u = self.door.undo(g["id"])
            moved_back = [k for k in D.snapshot(self.root) if k not in before]
            self.assertFalse(any(k.endswith((".jpg", ".png", ".heic")) for k in moved_back))
            self.assertTrue(u["kept_both"] or u["missing"])
        finally:
            D._junction = real


class F06_BusyFiles(Base):
    def test_F06_a_locked_file_is_a_refusal_not_a_crash(self):
        real = D.Door._move_no_clobber
        n_note = next(op["n"] for op in self.plan if op["src"] == "notes-garden.txt")

        def locked(src, dst):
            if Path(src).name == "notes-garden.txt":
                raise PermissionError(32, "being used by another process")
            return real(src, dst)
        D.Door._move_no_clobber = staticmethod(locked)
        try:
            g = self.grant()
            res = self.run_plan(g)
        finally:
            D.Door._move_no_clobber = staticmethod(real)
        self.assertEqual(self.refused(res).get(n_note), "BUSY")
        self.assertEqual(len(res["completed"]), 7)
        last = [e["state"] for e in self.door.events() if e["pass"] == g["id"] and e["n"] == str(n_note)][-1]
        self.assertEqual(last, "blocked")


class R1_WindowsNames(Base):
    """Round 1 re-review on native Windows (antigravity on derpy, 2026-12-29,
    Discussions/2026-12-29-c43-door-fixes-r1-review-antigravity-derpy.md): names Windows reads differently."""

    def one(self, src, dst, verb="move"):
        plan = [{"verb": verb, "src": src, "dst": dst, "why": "", "n": 1}]
        g = self.grant(plan)
        return self.run_plan(g, plan), g

    def states(self, pid, n="1"):
        return [e["state"] for e in self.door.events() if e["pass"] == pid and e["n"] == n]

    def test_R1F02_trailing_dot_into_the_bin(self):
        res, _ = self.one("taxes-2025.xlsx", "Recycle Bin./taxes-2025.xlsx")
        self.assertEqual(self.refused(res).get(1), "NEVER")
        self.assertTrue((self.root / "taxes-2025.xlsx").is_file())

    def test_R1F02_trailing_dot_and_space_out_of_the_bin(self):
        res, _ = self.one("Recycle Bin. ./old-draft.txt", "escaped-from-bin.txt")
        self.assertEqual(self.refused(res).get(1), "NEVER")

    def test_R1F02_trailing_dot_mkdir_in_the_bin(self):
        res, _ = self.one("", "$Recycle.Bin./new-sub", "mkdir")
        self.assertEqual(self.refused(res).get(1), "NEVER")

    def test_R1F02_short_name_for_the_bin(self):
        """Windows resolves RECYCL~1 to Recycle Bin; stand in for that here so every OS checks the real name."""
        real = D.Door._real_rel
        D.Door._real_rel = staticmethod(lambda root, p: real(root, p).replace("RECYCL~1", "Recycle Bin"))
        try:
            res, _ = self.one("beach-day.jpg", "RECYCL~1/beach-day.jpg")
        finally:
            D.Door._real_rel = staticmethod(real)
        self.assertEqual(self.refused(res).get(1), "NEVER")
        self.assertTrue((self.root / "beach-day.jpg").is_file())

    @unittest.skipUnless(os.name == "nt", "8.3 short names are a Windows thing")
    def test_R1F02_short_name_for_the_bin_live(self):
        if not (self.root / "RECYCL~1").is_dir():
            self.skipTest("8.3 names are off on this volume")
        res, _ = self.one("beach-day.jpg", "RECYCL~1/beach-day.jpg")
        self.assertEqual(self.refused(res).get(1), "NEVER")

    def test_R1F03_a_file_locked_with_no_sharing_is_busy_in_report_and_undo(self):
        g = self.grant()
        self.run_plan(g)
        n = next(op["n"] for op in self.plan if op["src"] == "notes-garden.txt")
        real = Path.read_bytes

        def locked(p):
            if p.name == "notes-garden.txt":
                raise PermissionError(13, "Permission denied")
            return real(p)
        Path.read_bytes = locked
        try:
            self.assertIn([n, "BUSY"], self.door.report(g["id"])["undo_blocked"])
            u = self.door.undo(g["id"])
        finally:
            Path.read_bytes = real
        self.assertIn(n, u["kept_both"])
        self.assertEqual(len(u["undone"]), 6)                    # the rest came back; its folder stays for it

    def test_R1F04_nul_in_a_name_never_gets_inside(self):
        res, g = self.one("notes-garden.txt", "bad\x00name.txt")
        self.assertEqual(res["blocked"], "BAD-PLAN")
        self.assertNotIn("acting", self.states(g["id"]))
        self.assertTrue((self.root / "notes-garden.txt").is_file())
        self.assertIsNone(self.door._inside(self.root, "bad\x00name.txt"))   # undo reads names from receipts too

    def test_R1F05_report_folds_the_way_a_plan_spells_a_path(self):
        spell = ["Paperwork/./notes-garden.txt"] + (["Paperwork\\notes-garden.txt"] if os.name == "nt" else [])
        for dst in spell:
            with self.subTest(dst=dst):
                self.tearDown()
                self.setUp()
                plan = [{"verb": "mkdir", "src": "", "dst": "Paperwork", "why": "", "n": 1},
                        {"verb": "move", "src": "notes-garden.txt", "dst": dst, "why": "", "n": 2}]
                g = self.grant(plan)
                self.assertEqual(self.run_plan(g, plan)["completed"], [1, 2])
                rep = self.door.report(g["id"])
                self.assertEqual((rep["undo_safe"], rep["undo_blocked"]), ([1, 2], []))
                self.assertEqual(self.door.undo(g["id"])["undone"], [2, 1])

    def test_R1N1_the_slot_cannot_witness(self):
        with self.assertRaises(SystemExit):
            self.door.witness("slot", "odalys", "completed", pass_id="anything")

    def test_R1N2_check_plan_folds_dot_and_double_slash_and_names_the_bin(self):
        plan = [{"verb": "move", "src": s, "dst": d, "why": "", "n": i} for i, (s, d) in
                enumerate([("a.txt", "Photos/a.txt"), ("b.txt", "./Photos/a.txt"), ("c.txt", "Photos//a.txt"),
                           ("d.txt", "Recycle Bin/d.txt")], 1)]
        probs = D.check_plan(plan)
        self.assertEqual(len([p for p in probs if "two steps" in p]), 2)
        self.assertEqual(len([p for p in probs if "never touches" in p]), 1)


class F02_F09_Page(unittest.TestCase):
    """The live page writes agent-supplied text as text, and keeps up past 300 events."""
    page = (HERE / "page.html").read_text(encoding="utf-8")

    def test_F02_dynamic_text_is_escaped_in_html_sinks(self):
        risky = re.compile(r"\b(ev|p|pass|st\.offer|who_|it)\b|describe\(")
        bad = []
        for line in self.page.splitlines():
            if "innerHTML" not in line and "insertAdjacentHTML" not in line:
                continue
            for expr in re.findall(r"\$\{([^{}]*(?:\{[^{}]*\}[^{}]*)*)\}", line):
                if risky.search(expr) and not expr.strip().startswith("esc("):
                    bad.append(expr)
        self.assertEqual(bad, [])

    def test_F02_esc_covers_the_five(self):
        m = re.search(r"function esc\(s\)\{[^\n]*\}", self.page)
        self.assertTrue(m, "page.html defines esc(s)")
        for ch in "&<>\"'":
            self.assertIn(ch, m.group(0))

    def test_F09c_live_page_counts_by_total(self):
        self.assertIn("events_total", self.page)


if __name__ == "__main__":
    unittest.main(verbosity=1)
