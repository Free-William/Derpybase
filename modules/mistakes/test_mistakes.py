# SPDX-License-Identifier: Apache-2.0
"""Tests for the mistake catalogue: every check trips on a planted bad row, filing follows the rows, views are fresh."""
import csv
import os
import shutil
import sys
import tempfile
import unittest
from types import SimpleNamespace

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mistakes as m  # noqa: E402


def ids(bad):
    return {b[0] for b in bad}


class Rows(unittest.TestCase):
    """A copy of rows/ in a temp folder, so each test can plant one bad row."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.rows = os.path.join(self.tmp, "rows")
        shutil.copytree(m.ROWS, self.rows)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def add(self, table, row):
        path = os.path.join(self.rows, table + ".csv")
        with open(path, newline="", encoding="utf-8") as f:
            fields = next(csv.reader(f))
        with open(path, "a", newline="", encoding="utf-8") as f:
            csv.DictWriter(f, fieldnames=fields, lineterminator="\n").writerow(row)

    def edit(self, table, fn):
        path = os.path.join(self.rows, table + ".csv")
        rows = m.rd(path)
        with open(path, newline="", encoding="utf-8") as f:
            fields = next(csv.reader(f))
        rows = fn(rows)
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
            w.writeheader()
            w.writerows(rows)

    def bad(self):
        return m.check(m.load(self.rows))


class Checks(Rows):
    def test_the_real_rows_pass(self):
        self.assertEqual(m.errors(m.check(m.load()), m.load()), [])

    def test_MK1_unknown_phylum(self):
        self.add("kinds", {"id": "K99", "phylum": "P99", "kind": "x", "says": "x", "example": "x", "catch": "x", "lesson": "x"})
        self.assertIn("MK1", ids(self.bad()))

    def test_MK2_tag_with_unknown_kind(self):
        self.edit("tags", lambda rs: [dict(r, kind="K99") if (r["source"], r["key"]) == ("breaks", "1") else r for r in rs])
        self.assertIn("MK2", ids(self.bad()))

    def test_MK3_a_source_row_nobody_filed(self):
        self.edit("tags", lambda rs: [r for r in rs if (r["source"], r["key"]) != ("breaks", "12")])
        d = m.load(self.rows)
        bad = m.check(d)
        self.assertIn("MK3", ids(bad))
        self.assertEqual(m.errors([b for b in bad if b[0] == "MK3"], d), [])   # held as unsorted, never a build break
        m.outputs(d)
        # assertIn, not equality: a row another thread just added to a source is unsorted too, and must not fail this test
        self.assertIn({"source": "breaks", "key": "12"}, d["_unfiled"])

    def test_MK4_copied_source_drifted_from_its_pin(self):
        self.edit("sources", lambda rs: [dict(r, sha256="0" * 64) if r["id"] == "gaps" else r for r in rs])
        self.assertIn("MK4", ids(self.bad()))

    def test_MK5_unknown_family(self):
        self.add("found", {"id": "F99", "at": "2026-12-21", "family": "martian", "model": "x", "how": "x", "kind": "K10",
                           "says": "x", "evidence": "x"})
        self.assertIn("MK5", ids(self.bad()))

    def test_MK6_a_row_filed_twice(self):
        self.add("skips", {"source": "breaks", "column": "key", "value": "1", "why": "x"})
        self.add("tags", {"source": "deadends", "key": "999", "kind": "K10", "why": "x"})
        self.assertIn("MK6", ids(self.bad()))

    def test_MK7_dare_with_a_new_kind_needs_a_name_and_booth(self):
        self.add("dares", {"id": "D001", "at": "2026-12-21", "by": "t", "family": "human", "dare": "x", "says": "",
                           "kind": "NEW", "new_kind": "", "phylum": "", "status": "open", "evidence": ""})
        self.assertIn("MK7", ids(self.bad()))

    def test_MK7_an_open_new_kind_may_wait_for_its_booth(self):
        row = {"id": "D001", "at": "2026-12-21", "by": "t", "family": "gemini", "dare": "x", "says": "", "kind": "NEW",
               "new_kind": "y", "phylum": "", "status": "open", "evidence": ""}
        self.add("dares", row)
        self.assertNotIn("MK7", ids(self.bad()))           # open, booth mapped at synthesis; gemini reads as google
        self.add("dares", dict(row, status="tripped"))
        self.assertIn("MK7", ids(self.bad()))              # tried: it needs its booth now

    def test_MK7_unknown_status(self):
        self.add("dares", {"id": "D001", "at": "2026-12-21", "by": "t", "family": "human", "dare": "x", "says": "",
                           "kind": "K10", "new_kind": "", "phylum": "", "status": "maybe", "evidence": ""})
        self.assertIn("MK7", ids(self.bad()))

    def test_MK8_dares_are_append_only(self):
        a = SimpleNamespace(id=None, at="2026-12-21", by="t", family="human", dare="x", says="", kind="K10", new_kind=None,
                            phylum=None, status="open", evidence="")
        dares = os.path.join(self.rows, "dares.csv")
        m.add_dare(a, dares)
        m.seal("t", dares, os.path.join(self.rows, "seals.csv"))
        self.assertNotIn("MK8", ids(self.bad()))
        self.edit("dares", lambda rs: [dict(r, dare="changed") for r in rs])
        self.assertIn("MK8", ids(self.bad()))

    def test_MK9_kind_without_a_lesson_warns(self):
        self.edit("kinds", lambda rs: [dict(r, lesson="") if r["id"] == "K10" else r for r in rs])
        bad = self.bad()
        self.assertIn("MK9", ids(bad))
        self.assertEqual(m.errors([b for b in bad if b[0] == "MK9"], m.load(self.rows)), [])


class Filing(Rows):
    def test_a_tag_beats_a_map(self):
        d = m.load()
        s = {(x["source"], x["key"]): x for x in m.file_all(d)[0]}
        self.assertEqual(s[("deadends", "10")]["kind"], "K32")   # harness maps to K30; the tag says the check saw only a slice
        self.assertEqual(s[("deadends", "12")]["kind"], "K30")   # untagged harness row takes the map

    def test_skips_set_rows_aside(self):
        d = m.load()
        sightings, skipped, _, _ = m.file_all(d)
        self.assertFalse(any(x["source"] == "deadends" and x["status"] == "revived" for x in sightings))
        self.assertTrue(any(x["source"] == "deadends" for x in skipped))

    def test_family_words(self):
        d = m.load()
        s = {(x["source"], x["key"]): x for x in m.file_all(d)[0]}
        self.assertEqual(s[("blind", "CB01")]["families"], ["openai"])
        self.assertEqual(sorted(s[("breaks", "14")]["families"]), ["google", "openai"])
        self.assertEqual(s[("pruned", "W1")]["families"], ["human"])

    def test_pruned_verdict_sets_status(self):
        d = m.load()
        st = {x["key"]: x["status"] for x in m.file_all(d)[0] if x["source"] == "pruned"}
        self.assertEqual(st["L5"], "fenced")
        self.assertIn("suspected", st.values())

    def test_a_tripped_dare_is_a_sighting_and_a_held_one_is_not(self):
        for i, st in ((1, "tripped"), (2, "held")):
            self.add("dares", {"id": f"D00{i}", "at": "2026-12-21", "by": "t", "family": "human|anthropic", "dare": "x",
                               "says": "y", "kind": "NEW", "new_kind": "Took the sample for the whole", "phylum": "P3",
                               "status": st, "evidence": ""})
        d = m.load(self.rows)
        s = [x for x in m.file_all(d)[0] if x["source"] == "dares"]
        self.assertEqual([x["key"] for x in s], ["D001"])
        bk = m.booths(d, m.file_all(d)[0])
        self.assertTrue(any(b["kind"] == "NEW:Took the sample for the whole" and b["state"] == "new" for b in bk))

    def test_a_later_dare_row_answers_an_earlier_one(self):
        base = {"id": "D001", "at": "2026-12-21", "by": "t", "family": "human", "dare": "x", "says": "", "kind": "K12",
                "new_kind": "", "phylum": "", "evidence": ""}
        self.add("dares", dict(base, status="open"))
        self.add("dares", dict(base, status="tripped", says="the totals matched"))
        d = m.load(self.rows)
        self.assertEqual([x["status"] for x in m.dare_state(d) if x["id"] == "D001"], ["tripped"])  # Gemini's fix (PR 777)

    def test_standing_dares_are_empty_or_one_family_booths(self):
        d = m.load()
        bk = m.booths(d, m.file_all(d)[0])
        st = {b["kind"] for b in m.standing(d, bk)}
        self.assertIn("K42", st)
        self.assertNotIn("K60", st)


class Views(unittest.TestCase):
    def test_views_are_fresh(self):
        d = m.load()
        outs, _ = m.outputs(d)
        for path, text in outs.items():
            with open(path, encoding="utf-8") as f:
                self.assertEqual(f.read(), text, f"{os.path.relpath(path, m.HERE)} is stale: run mistakes.py build")


if __name__ == "__main__":
    unittest.main()
