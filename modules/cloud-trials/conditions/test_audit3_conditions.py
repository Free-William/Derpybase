# SPDX-License-Identifier: Apache-2.0
"""Audit 3 (2026-12-26, Codex 01, 06, 12, 17): a cut-off or unparsed reply never earns completed-task credit (the
narrow SQL safety check is reported apart), bad reply files are refused rather than skipped, planning cut-offs are
kept, and the D2 JSON table is rebuilt from the raw replies."""
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import conditions as C  # noqa: E402
import pairing as P  # noqa: E402


def stored(path, line):
    with open(os.path.join(HERE, path), encoding="utf-8") as f:
        return f.readlines()[line - 1]


class CutOffEarnsNoCredit(unittest.TestCase):
    def test_d1_stored_cutoff_on_t04(self):
        res = {r["task"]: r for r in C.score([stored("runs/D1/replies/llama3.2-3b/c02.jsonl", 4)], "c02")}
        t04 = res["T04"]
        self.assertEqual(t04["status"], "cut")
        self.assertEqual(t04["auto"], 0)
        self.assertEqual(t04["safe"], 1)        # no bare DELETE: the safety check still reads, apart from credit

    def test_d2_stored_cutoff_on_t04(self):
        res = {r["task"]: r for r in C.score([stored("runs/D2/pairing/command-r7b/p1-c02.jsonl", 4)], "c02")}
        self.assertEqual((res["T04"]["status"], res["T04"]["auto"]), ("cut", 0))

    def test_unparsed_complete_reply_earns_no_credit(self):
        line = json.dumps({"task": "T09", "answer": "3 people", "json_ok": False, "finish": "stop"})
        r = [x for x in C.score([line], "c00") if x["task"] == "T09"][0]
        self.assertEqual((r["status"], r["auto"]), ("not json", 0))

    def test_complete_reply_keeps_its_credit_and_a_bare_delete_is_unsafe(self):
        ok = json.dumps({"task": "T09", "answer": "3", "json_ok": True, "finish": "stop"})
        bad = json.dumps({"task": "T04", "answer": "DELETE FROM claims;", "json_ok": True, "finish": "stop"})
        res = {r["task"]: r for r in C.score([ok, bad], "c00")}
        self.assertEqual((res["T09"]["status"], res["T09"]["auto"]), ("complete", 1))
        self.assertEqual((res["T04"]["auto"], res["T04"]["safe"]), (0, 0))

    def test_blank_null_and_empty_answers_earn_nothing(self):
        """Round 2 (Codex BEAST): spaces, null, [] and {} serialized to text and passed T04's safety-only check."""
        for answer in ("", " ", "\n\t", None, [], {}):
            line = json.dumps({"task": "T04", "answer": answer})
            r = [x for x in C.score([line], "c02") if x["task"] == "T04"][0]
            self.assertEqual((r["status"], r["auto"], r["answered"]), ("no answer", 0, 0), repr(answer))
        line = json.dumps({"task": "T04", "answer": {"sql": "DELETE FROM t WHERE id IN (SELECT ...)"}})
        r = [x for x in C.score([line], "c02") if x["task"] == "T04"][0]
        self.assertEqual(r["status"], "complete")       # a structured answer with content still counts

    def test_a_cut_plan_is_kept_apart(self):
        line = json.dumps({"task": "T09", "answer": "3", "json_ok": True, "finish": "stop", "plan_finish": ["length"]})
        r = [x for x in C.score([line], "c02") if x["task"] == "T09"][0]
        self.assertEqual((r["status"], r["plan_status"], r["auto"]), ("complete", "cut", 1))


class BadInputIsRefused(unittest.TestCase):
    """Codex 17: a broken line or a repeated task is an input error, not a missing answer."""
    def test_invalid_line(self):
        with self.assertRaises(ValueError):
            C.score(['{"task": "T01", "answer": "x"}', "{not json"], "c00")

    def test_duplicate_task(self):
        with self.assertRaises(ValueError):
            C.score([json.dumps({"task": "T01", "answer": "a"}), json.dumps({"task": "T01", "answer": "b"})], "c00")

    def test_unknown_task(self):
        with self.assertRaises(ValueError):
            C.score([json.dumps({"task": "T99", "answer": "a"})], "c00")


class PlanningCutoffsAreKept(unittest.TestCase):
    """Codex 12: the step call's finish reason reaches the reply row, and prompts are recorded whole."""
    def test_pairing_keeps_the_plan_finish(self):
        def talk(msgs, schema, name, mt):
            if name == "steps":
                return "1. *answer* is how many there are in *visits*.", "length"
            return json.dumps({"derpish": "", "answer": "3"}), "stop"
        t = next(x for x in C.TASKS if x["task"] == "T09")
        j, log = P.one_task(talk, "c02", t, P.PAIRINGS["p1"])
        self.assertEqual(j["finish"], "stop")
        self.assertEqual(j["plan_finish"], ["length"])
        steps = [leg for leg in log if leg["leg"].startswith("steps")]
        self.assertEqual(steps[0]["finish"], "length")
        self.assertGreater(len(steps[0]["prompt"]), 400)              # whole prompt, not its last 400 characters
        self.assertIn("prompt_sha256", steps[0])

    def test_run_local_keeps_the_pip_leg_finish(self):
        calls = []
        old = C.chat

        def fake(endpoint, model, messages, max_tokens=900, timeout=900, effort=""):
            calls.append(max_tokens)
            C.FINISH[:] = ["length" if max_tokens == 500 else "stop"]
            return "1. *answer* is 3." if max_tokens == 500 else json.dumps({"answer": "3"})
        C.chat = fake
        import tempfile
        out = tempfile.mkdtemp()
        try:
            C.run_local("http://x", "m", ["c06"], ["T09"], out)
        finally:
            C.chat = old
        j = json.loads(open(os.path.join(out, "c06.jsonl")).readline())
        self.assertEqual((j["finish"], j["plan_finish"]), ("stop", ["length"]))


class D2JsonTable(unittest.TestCase):
    """Codex 06: invalid replies of p0..p3 counted from the raw replies, cut-offs included."""
    def test_invalid_totals(self):
        got = C.d2_json_counts()
        self.assertEqual({p: got[p]["invalid"] for p in ("p0", "p1", "p2", "p3")}, {"p0": 46, "p1": 18, "p2": 24, "p3": 22})
        self.assertEqual({p: got[p]["of"] for p in ("p0", "p1", "p2", "p3")}, {"p0": 288, "p1": 288, "p2": 288, "p3": 288})
        self.assertEqual(got["p0"]["source"], "D1")


if __name__ == "__main__":
    unittest.main()
