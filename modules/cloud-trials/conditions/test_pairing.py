# SPDX-License-Identifier: Apache-2.0
"""Tests for the Pip-with-a-small-model forks: picked steps become lines Pip reads, the pairings run end to end on a
stand-in model, and each pairing asks for what its row says (schema, Pip tries)."""
import glob
import json
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import conditions as C  # noqa: E402
import pairing as P  # noqa: E402


CLOUD = ("opus", "fable", "codex", "chatgpt")
_SETS = []


def refreshed(lines):
    """D1's lines in today's Derpish words: pocket-kin's renamed.csv says how each renamed word was said before."""
    sys.path.insert(0, os.path.join(HERE, "..", "..", "pocket-kin", "train"))
    import hearth
    return hearth.refreshed(lines)


def cloud_step_sets(at_most=60):
    """Step sets cloud agents wrote in D1 that Pip read whole, as picked steps (the first 60, to keep CI quick)."""
    if _SETS:
        return _SETS
    import unsure
    _, T = P.language()
    out = []
    for f in sorted(f for a in CLOUD for f in glob.glob(os.path.join(HERE, "runs", "D1", "replies", a, "c*.jsonl"))):
        with open(f, encoding="utf-8") as fh:
            for line in fh:
                r = json.loads(line)
                lines = [x for x in str(r.get("derpish", "")).splitlines() if re.match(r"^\s*\d+\.", x)]
                if not lines or len(out) >= at_most:
                    continue
                got, asks, _ = unsure.understand(T, P.SCOPE, refreshed(lines), voice=None)
                if got and not asks:
                    out.append([{"name": n, "word": w, "args": a.split("|") if a else []} for n, w, a in got])
    _SETS[:] = out
    return out


class Pairing(unittest.TestCase):
    def test_rows(self):
        self.assertEqual(sorted(P.PAIRINGS), ["p0", "p1", "p2", "p3", "p4"])
        for p in P.PAIRINGS.values():
            self.assertIn(p["shape"], ("free", "schema"))
            self.assertIn(p["steps"], ("free", "picked"))

    def test_picked_steps_are_lines_pip_reads(self):
        import unsure
        _, T = P.language()
        sets = cloud_step_sets()
        self.assertEqual(len(sets), 60)
        for steps in sets:
            got, asks, _ = unsure.understand(T, P.SCOPE, P.lines_of(steps), voice=None)
            self.assertEqual((len(got), asks), (len(steps), []), steps)

    def test_every_word_a_model_may_pick_is_on_the_sheet(self):
        ws = P.words()
        self.assertTrue(ws)
        self.assertEqual(set(ws), set(C.example_lines()))
        self.assertEqual(P.step_schema(ws)["properties"]["steps"]["items"]["properties"]["word"]["enum"], ws)

    def stand_in(self, steps_reply, calls):
        def talk(msgs, schema, name, mt):
            calls.append((name, schema is not None))
            if name == "steps":
                return steps_reply, "stop"
            return json.dumps({"derpish": "", "answer": "two readings: 14 or 19; which did you mean?"}), "stop"
        return talk

    def test_p3_pip_reads_picked_steps_first_try(self):
        steps = cloud_step_sets()[0]
        calls = []
        t = next(x for x in C.TASKS if x["task"] == "T03")
        j, log = P.one_task(self.stand_in(json.dumps({"steps": steps}), calls), "c06", t, P.PAIRINGS["p3"])
        self.assertIn("Pip got all", j["derpish"])
        self.assertTrue(j["json_ok"])
        self.assertEqual(calls, [("steps", True), ("reply", True)])

    def test_pip_tries_follow_the_row(self):
        prose = "1. *answer* is how many there are in each person who came back after first coming by ambulance."
        t = next(x for x in C.TASKS if x["task"] == "T03")
        for pid, n in (("p0", 1), ("p2", 3)):
            calls = []
            P.one_task(self.stand_in(prose, calls), "c06", t, P.PAIRINGS[pid])
            self.assertEqual([c for c in calls if c[0] == "steps"], [("steps", False)] * n, pid)
            self.assertEqual(calls[-1], ("reply", P.PAIRINGS[pid]["shape"] == "schema"), pid)

    def test_no_derpish_setup_asks_once(self):
        calls = []
        t = C.TASKS[0]
        P.one_task(self.stand_in("", calls), "c00", t, P.PAIRINGS["p3"])
        self.assertEqual(calls, [("reply", True)])


if __name__ == "__main__":
    unittest.main()
