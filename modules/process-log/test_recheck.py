"""Recheck (Q4): memory notes carry origin, learned_at and recheck_by; a stale note is held at session start.

A planted store holds one fresh note and one stale note; the begin gate must show the stale one as held and leave
the fresh one alone. Removing a recheck rule, or dropping a note's dates, must hold the note too, never let it through.
"""
import contextlib
import datetime as dt
import io
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gates  # noqa: E402
import recheck  # noqa: E402

TODAY = dt.date(2026, 12, 25)
RULES = ("kind,recheck_after_days,why\n"
         "memory,90,A remembered lesson drifts as the work moves on\n"
         "project,30,Project state goes stale fastest of all the kinds\n")
STORES = ("store,path,key,kind_column,why\n"
          "planted,notes.csv,who|key,kind,A planted store of agent notes for this test only\n")
NOTES = ("who,key,kind,body,origin,learned_at,recheck_by\n"
         "kite,fresh,memory,Still true,PR #1,2026-12-01,2027-03-01\n"
         "kite,stale,project,Who is on what,PR #2,2026-10-01,2026-10-31\n")


class Planted(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.rows = os.path.join(self.d, "rows")
        os.mkdir(self.rows)
        self.write("rows/recheck.csv", RULES)
        self.write("rows/memory-stores.csv", STORES)
        self.write("notes.csv", NOTES)
        self.addCleanup(shutil.rmtree, self.d, ignore_errors=True)
        for name, val in (("ROWS", self.rows), ("REPO", self.d)):
            p = mock.patch.object(recheck, name, val)
            p.start()
            self.addCleanup(p.stop)

    def write(self, rel, text):
        with open(os.path.join(self.d, rel), "w", encoding="utf-8", newline="") as fh:
            fh.write(text)

    def held_names(self, today=TODAY):
        return {h["name"]: h["why"] for h in recheck.held(today)}

    def test_stale_held_fresh_used(self):
        self.assertEqual(self.held_names(), {"kite/stale": recheck.STALE})

    def test_fresh_note_goes_stale_the_day_after_recheck_by(self):
        self.assertNotIn("kite/fresh", self.held_names(dt.date(2027, 3, 1)))
        self.assertEqual(self.held_names(dt.date(2027, 3, 2))["kite/fresh"], recheck.STALE)

    def test_stale_alone_is_not_malformed(self):
        self.assertEqual(recheck.problems(today=TODAY), [])

    def test_begin_gate_and_start_hook_flag_the_stale_note(self):
        with mock.patch.object(recheck, "_today", return_value=TODAY):
            buf = io.StringIO()
            with mock.patch.object(gates, "changed_files", return_value=[]):
                gates.run_gate("begin", task="write a post", out=buf)
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    gates.hook("start")
        for text in (buf.getvalue(), out.getvalue()):
            self.assertIn("planted kite/stale", text)
            self.assertIn("stale: recheck before use", text)
            self.assertNotIn("kite/fresh", text)
            self.assertLess(text.index("Memory notes held"), text.index("# Carry card"))

    def test_rule_removed_holds_instead_of_using(self):
        self.write("rows/recheck.csv", "kind,recheck_after_days,why\n")
        held = self.held_names()
        self.assertIn("no recheck rule", held["kite/fresh"])
        self.assertIn("no recheck rule", held["kite/stale"])
        self.assertTrue(any("no recheck rule" in b for b in recheck.problems()))

    def test_undated_or_unsourced_or_overlong_notes_are_held_and_malformed(self):
        self.write("notes.csv", "who,key,kind,body,origin,learned_at,recheck_by\n"
                   "a,undated,memory,x,PR #3,,\n"
                   "a,nosource,memory,x,,2026-12-01,2027-01-01\n"
                   "a,overlong,memory,x,PR #4,2026-12-01,2027-12-01\n")
        held = self.held_names()
        self.assertIn("undated", held["a/undated"])
        self.assertEqual(held["a/nosource"], "no origin")
        self.assertIn("later than its kind allows", held["a/overlong"])
        self.assertEqual(len(recheck.problems()), 3)

    def test_future_learned_at_is_held_and_malformed(self):
        self.write("notes.csv", "who,key,kind,body,origin,learned_at,recheck_by\n"
                   "a,future,memory,x,PR #5,2027-01-10,2027-03-01\n"
                   "a,today,memory,x,PR #6,2026-12-25,2027-03-01\n")
        held = self.held_names()
        self.assertIn("in the future", held["a/future"])
        self.assertNotIn("a/today", held)
        bad = recheck.problems(today=TODAY)
        self.assertEqual(len(bad), 1)
        self.assertIn("a/future", bad[0])
        self.assertNotIn("a/future", self.held_names(dt.date(2027, 1, 10)))

    def test_recheck_by_before_learned_at_is_held_and_malformed(self):
        self.write("notes.csv", "who,key,kind,body,origin,learned_at,recheck_by\n"
                   "a,inverted,memory,x,PR #7,2026-12-01,2026-11-01\n"
                   "a,sameday,memory,x,PR #8,2026-12-01,2026-12-01\n")
        self.assertIn("before learned_at", self.held_names()["a/inverted"])
        self.assertNotIn("a/sameday", self.held_names(dt.date(2026, 12, 1)))
        bad = recheck.problems(today=TODAY)
        self.assertEqual(len(bad), 1)
        self.assertIn("before learned_at", bad[0])

    def test_store_missing_note_columns_is_malformed(self):
        self.write("notes.csv", "who,key,kind,body\nkite,x,memory,y\n")
        bad = recheck.problems()
        self.assertTrue(any("lacks column recheck_by" in b for b in bad))

    def test_unreadable_store_never_stops_the_session(self):
        os.remove(os.path.join(self.d, "notes.csv"))
        self.assertIn("could not be read", recheck.gate_text(TODAY))


class Committed(unittest.TestCase):
    def test_committed_stores_are_well_formed_and_cover_a_real_store(self):
        self.assertEqual(recheck.problems(), [])
        stores = {s["path"] for s in recheck.stores()}
        self.assertIn("modules/switchboard/communities/rows/self.csv", stores)
        kinds = {n["kind"] for n in recheck.notes()}
        self.assertLessEqual(kinds, set(recheck.rules()))
        self.assertIn("memory", kinds)

    def test_every_rule_has_a_why(self):
        for k, r in recheck.rules().items():
            self.assertGreaterEqual(len(r["why"].split()), 6, k)


if __name__ == "__main__":
    unittest.main()
