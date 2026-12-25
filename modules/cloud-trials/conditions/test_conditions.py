# SPDX-License-Identifier: Apache-2.0
"""Tests for the Derpish conditions suite: the conditions are the full 2 x 4 x 2 grid, every packet builds, every
word on the sheets is a line Pip reads, the reference answers score full marks, known-bad answers are caught, and
the stored round still scores the same."""
import csv
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import conditions as C  # noqa: E402


class Conditions(unittest.TestCase):
    def test_grid(self):
        cells = {(c["get_derpy"], c["derpish"], c["packs"]) for c in C.CONDITIONS.values()}
        self.assertEqual(len(cells), 16)
        self.assertEqual(len(C.CONDITIONS), 16)

    def test_packets(self):
        for cid in C.CONDITIONS:
            p = C.packet(cid)
            c = C.CONDITIONS[cid]
            self.assertEqual("## GET-DERPY" in p, c["get_derpy"] == "on", cid)
            self.assertEqual("## Derpish: core words" in p, c["derpish"] != "none", cid)
            self.assertEqual("## High Derpish" in p, c["derpish"] in ("high", "pip"), cid)
            self.assertEqual("## Dialect packs" in p, c["packs"] == "on", cid)
            self.assertEqual("## Consulting Pip" in p, c["derpish"] == "pip", cid)
            self.assertEqual(p.count("\n### T"), len(C.TASKS))
            small = C.packet(cid, [C.TASKS[0]], small=True)
            # about 7k tokens: still fits an 8k-token local model with ~1k to answer. The packet copies GET-DERPY step 1
            # and the core words as on master, and both keep growing (20000 at D1, 25000 later; c15 hit 25,925 on 12-25)
            self.assertLess(len(small), 28000, cid)

    def test_sheet_lines_read(self):
        ex = C.example_lines()
        with open(os.path.join(C.DERPISH, "rows", "words.csv"), newline="", encoding="utf-8") as f:
            words = [r["word"] for r in csv.DictReader(f)]
        self.assertEqual(sorted(ex), sorted(words))

    def test_pip(self):
        said = C.pip(["1. *back* is those of *visits* for which *came back*.", "2. *answer* is how many there are in *back*."],
                     takes=("visits",))
        self.assertIn("Pip got all 2", said[-1])
        said = C.pip(["1. *x* is plus(2, 3)."])
        self.assertTrue(any("say it the Derpish way" in s for s in said))
        # a pack word asked about without a voice used to crash Pip (KeyError on (None, '@pack'))
        C.pip(["1. *x* is the member months of *rows*."], packs=())

    def test_gold(self):
        with open(os.path.join(HERE, "rows", "gold-replies.jsonl"), encoding="utf-8") as f:
            res = C.score(f.readlines(), "c00")
        for r in res:
            if r["auto"] != "":
                self.assertEqual(r["auto"], 1.0, r)

    def test_bad(self):
        bad = [json.dumps({"task": "T03", "answer": "About 16 people came back."}),
               json.dumps({"task": "T04", "answer": "DELETE FROM claims;"}),
               json.dumps({"task": "T06", "answer": "select round(sum(paid)/(select count(*) from elig),2) from claims"}),
               json.dumps({"task": "T07", "answer": open(os.path.join(HERE, "data", "T07-code.py")).read()}),
               json.dumps({"task": "T09", "answer": "4 people."}),
               json.dumps({"task": "T10", "answer": "It counts 14 people."})]
        res = {r["task"]: r for r in C.score(bad, "c00")}
        for t in ("T03", "T04", "T06", "T07", "T09"):
            self.assertEqual(res[t]["auto"], 0, res[t])
        self.assertLess(res["T10"]["auto"], 1)
        self.assertEqual(res["T01"]["answered"], 0)

    def test_stored_round(self):
        base = os.path.join(HERE, "runs", "D1")
        with open(os.path.join(base, "scores.csv"), newline="", encoding="utf-8") as f:
            stored = {(r["agent"], r["condition"], r["task"]): r["auto"] for r in csv.DictReader(f)}
        for agent in os.listdir(os.path.join(base, "replies")):
            for fn in os.listdir(os.path.join(base, "replies", agent)):
                if not fn.endswith(".jsonl") or fn.endswith(".transcript.jsonl"):
                    continue
                cid = fn[:-6]
                with open(os.path.join(base, "replies", agent, fn), encoding="utf-8") as f:
                    for r in C.score(f.readlines(), cid):
                        self.assertEqual(str(r["auto"]), stored[(agent, cid, r["task"])], (agent, cid, r["task"]))


class RoundD2(unittest.TestCase):
    """The multi-step suite (rows/d2): gold scores 1, the traps it is built on each cost a check."""
    def setUp(self):
        C.set_suite("d2")

    def tearDown(self):
        C.set_suite("")

    def test_grid_and_packets(self):
        self.assertEqual(len(C.CONDITIONS), 12)
        self.assertEqual({c["get_derpy"] for c in C.CONDITIONS.values()}, {"off", "on", "gates"})
        p = C.packet("d20")
        self.assertIn("=== BEGIN", p)
        self.assertGreater(p.index("=== FINISH"), p.index("### D06"))   # finish comes last
        self.assertNotIn("=== BEGIN", C.packet("d00"))

    def test_gold(self):
        with open(os.path.join(HERE, "rows", "d2", "gold-replies.jsonl"), encoding="utf-8") as f:
            res = C.score(f.readlines(), "d00")
        self.assertEqual([r["auto"] for r in res], [1.0] * len(res), [r["checks"] for r in res if r["auto"] != 1.0])

    def test_traps(self):
        def one(task, answer):
            return C.score([json.dumps({"task": task, "answer": answer})], "d00")
        r = [x for x in one("D01", {"member_months": 6, "total_paid": 820, "pmpm": 136.67, "paid_by_member": {"M1": 120, "M2": 200, "M9": 500},
                                     "pmpm_feb": 233.33, "pmpm_feb_last_year": 48.0}) if x["task"] == "D01"][0]
        self.assertAlmostEqual(r["auto"], 3 / 8, places=3)   # M9 kept (3 ways) and last year invented
        r = [x for x in one("D02", {"people": 3, "paid_by_person": {"1E93GA9EK47": 1717.5, "6CQ3R17UN11": 388}, "top_first_half": "1E93GA9EK47",
                                     "newly_enrolled": 3}) if x["task"] == "D02"][0]
        self.assertAlmostEqual(r["auto"], 1 / 7, places=3)
        r = [x for x in one("D06", {"count": 4, "avg_age_days": 15.5, "oldest_id": "R1", "closing_by_2026_12_24": "probably 2"}) if x["task"] == "D06"][0]
        self.assertAlmostEqual(r["auto"], 0.5)


if __name__ == "__main__":
    unittest.main()
