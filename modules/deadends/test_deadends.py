"""Tests for deadends.py: the seed rows pass, the calls follow the signal rows, and a planted bad row trips each check."""
import copy
import datetime
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import deadends  # noqa: E402

DATA = deadends.load()
TODAY = datetime.date(2026, 12, 19)


def row(**kw):
    base = {"at": "2026-12-19", "branch": "task:demo", "cause": "wrong-answer", "family": "anthropic", "model": "m",
            "run": "r1", "independent": "yes", "source": "", "says": "x", "evidence": "y", "by": "test"}
    base.update(kw)
    return base


def call(*rows):
    s, fams, runs = deadends.call_for(list(rows), DATA)
    return s["call"] if s else None


def trip(r):
    d = copy.deepcopy(DATA)
    d["seals"] = []
    d["deadends"].append(r)
    return {c for c, _, _ in deadends.check(d, TODAY)}


class Calls(unittest.TestCase):
    def test_one_model_once_is_a_witness_not_a_verdict(self):
        self.assertEqual(call(row()), "one-witness")

    def test_two_families_agreeing_call_it_dead(self):
        self.assertEqual(call(row(), row(family="openai", run="r2")), "dead")

    def test_same_family_twice_is_stubborn_not_dead(self):
        self.assertEqual(call(row(), row(run="r2")), "stubborn")

    def test_a_handed_on_run_is_not_a_second_witness(self):
        self.assertEqual(call(row(), row(family="openai", run="r2", independent="no", source="r1")), "stubborn")

    def test_a_deterministic_tool_is_enough(self):
        self.assertEqual(call(row(cause="test-fail", family="tool")), "dead")

    def test_gap_agreement_is_a_confirmed_gap(self):
        self.assertEqual(call(row(cause="gap"), row(cause="gap", family="google", run="r2")), "confirmed-gap")

    def test_our_harness_is_not_the_branch(self):
        self.assertEqual(call(row(cause="harness"), row(cause="harness", family="openai", run="r2")), "not-the-branch")

    def test_one_harness_row_does_not_outvote_a_witness(self):
        self.assertEqual(call(row(), row(cause="harness", family="openai", run="r2")), "one-witness")

    def test_one_safety_stop_is_parked(self):
        self.assertEqual(call(row(cause="safety-stop")), "parked")

    def test_safety_stops_across_families_go_to_our_human(self):
        self.assertEqual(call(row(cause="safety-stop"), row(cause="safety-stop", family="google", run="r2")), "to-human")

    def test_revived_wins_when_last(self):
        self.assertEqual(call(row(cause="timeout"), row(cause="revived", run="r2")), "revived")
        self.assertEqual(call(row(cause="revived"), row(cause="timeout", family="tool", run="r2")), "one-witness")
        self.assertEqual(call(row(cause="timeout"), row(cause="revived", run="r2"), row(cause="revived", run="r3", independent="no", source="r2")), "revived")

    def test_failures_before_a_pass_are_history(self):
        old = [row(family=f, run=f) for f in ("anthropic", "openai")]
        self.assertEqual(call(*old, row(cause="revived", family="google", run="g"), row(family="ibm", run="i")), "one-witness")

    def test_a_dependent_pass_resets_nothing(self):
        fails = [row(family=f, run=f) for f in ("anthropic", "openai")]
        self.assertEqual(call(*fails, row(cause="revived", run="t", independent="no", source="g")), "dead")

    def test_only_traces_of_an_external_pass(self):
        traces = [row(cause="revived", run=run, independent="no", source="external") for run in ("a", "b")]
        for count in (1, 2):
            signal, families, runs = deadends.call_for(traces[:count], DATA)
            self.assertEqual((signal["call"], families, runs), ("dependent-only", [], count))
        self.assertEqual(call(*traces, row()), "one-witness")
        self.assertEqual(call(*traces, row(cause="revived")), "revived")

    def test_dependent_rows_alone_are_no_witness(self):
        self.assertEqual(call(row(independent="no", source="g")), "dependent-only")

    def test_a_person_saying_no(self):
        self.assertEqual(call(row(cause="refused", family="human")), "closed-by-person")

    def test_seed_has_the_cross_family_gaps(self):
        got = {c["branch"]: c["call"] for c in deadends.calls(DATA)}
        self.assertEqual(got["terrain:s.3.3"], "confirmed-gap")
        self.assertEqual(got["ci:forks/gate"], "revived")


class Checks(unittest.TestCase):
    def test_seed_rows_have_no_errors(self):
        self.assertEqual([b for b in deadends.check(DATA, TODAY) if b[1] == "error"], [])

    def test_de1_unknown_cause(self):
        self.assertIn("DE1", trip(row(cause="vibes")))

    def test_de2_unknown_family(self):
        self.assertIn("DE2", trip(row(family="anthropik")))

    def test_de3_branch_does_not_resolve(self):
        self.assertIn("DE3", trip(row(branch="fork:no-such/option")))
        self.assertIn("DE3", trip(row(branch="terrain:zz.9")))
        self.assertIn("DE3", trip(row(branch="nowhere:x")))

    def test_de4_no_evidence(self):
        self.assertIn("DE4", trip(row(evidence="")))

    def test_de5_sealed_rows_changed(self):
        d = copy.deepcopy(DATA)
        d["seals"] = [{"rows": "1", "sha256": "0" * 64, "sealed_at": "t", "note": ""}]
        self.assertIn("DE5", {c for c, _, _ in deadends.check(d, TODAY)})

    def test_de6_not_independent_without_source(self):
        self.assertIn("DE6", trip(row(independent="no")))

    def test_de7_to_human_is_flagged(self):
        self.assertIn("DE7", trip(row(cause="safety-stop")) | trip(row(cause="safety-stop", branch="task:team-round", family="google", run="g1")))

    def test_de8_stale_reopen_candidate(self):
        self.assertIn("DE8", trip(row(at="2026-11-01", branch="task:old")))

    def test_de8_delayed_pass_trace_is_not_a_retry(self):
        for cause in ("wrong-answer", "harness"):
            with self.subTest(cause=cause):
                history = [row(at="2026-12-01", cause="revived", run="pass"),
                           row(at="2026-12-04", cause=cause),
                           row(cause="revived", independent="no", source="pass", run="trace")]
                data = dict(DATA, deadends=history, seals=[])
                self.assertEqual(deadends.calls(data)[0]["last"], "2026-12-19")
                warnings = [msg for code, _, msg in deadends.check(data, TODAY) if code == "DE8"]
                self.assertEqual(len(warnings), 1)
                self.assertIn("2026-12-04", warnings[0])
                history.append(row(cause=cause, run="retry"))
                self.assertFalse(any(code == "DE8" for code, _, _ in deadends.check(data, TODAY)))

    def test_de8_repeat_reports_do_not_count_as_retries(self):
        for cause in ("wrong-answer", "gap", "timeout", "cant-do", "test-fail",
                      "harness", "blocked", "flaky", "abandoned"):
            with self.subTest(cause=cause):
                history = [row(at="2026-12-04", cause=cause),
                           row(cause=cause, independent="no", source="r1", says="more detail")]
                data = dict(DATA, deadends=history, seals=[])
                self.assertEqual(deadends.calls(data)[0]["last"], "2026-12-19")
                self.assertEqual([code for code, _, _ in deadends.check(data, TODAY)], ["DE8"])

    def test_de8_backfilled_reports_use_failure_dates(self):
        for cause in ("wrong-answer", "gap", "timeout", "cant-do", "test-fail",
                      "harness", "blocked", "flaky", "abandoned"):
            old = row(at="2026-12-04", cause=cause)
            with self.subTest(cause=cause, backfill="distinct retry"):
                data = dict(DATA, deadends=[row(run="retry", cause="harness"), old], seals=[])
                self.assertIn(deadends.calls(data)[0]["call"], ("one-witness", "not-the-branch"))
                self.assertFalse(deadends.check(data, TODAY))
            with self.subTest(cause=cause, backfill="original failure"):
                note = row(cause=cause, independent="no", source="r1")
                data = dict(DATA, deadends=[note, old], seals=[])
                warnings = [msg for code, _, msg in deadends.check(data, TODAY) if code == "DE8"]
                self.assertEqual(len(warnings), 1)
                self.assertIn(old["at"], warnings[0])

    def test_de8_tracks_distinct_attempts_per_branch_since_pass(self):
        history = [row(at="2026-11-01", cause="harness"),
                   row(at="2026-11-03", cause="revived", run="pass"),
                   row(at="2026-12-01", cause="harness"),
                   row(at="2026-12-04", cause="blocked", run="r2", independent="no", source="r1"),
                   row(cause="harness"), row(branch="task:other", cause="blocked", run="r2")]
        data = dict(DATA, deadends=history, seals=[])
        warnings = [msg for code, _, msg in deadends.check(data, TODAY) if code == "DE8"]
        self.assertEqual(len(warnings), 1)
        self.assertIn("task:demo", warnings[0])
        self.assertIn("2026-12-04", warnings[0])
        self.assertFalse(deadends.check(data, TODAY - datetime.timedelta(days=1)))
        history.append(row(cause="revived", run="fixed"))
        history.append(row(cause="harness", run="r1"))
        self.assertFalse(deadends.check(data, TODAY))
        del history[-2:]
        history.append(row(cause="harness", run="r3"))
        self.assertFalse(deadends.check(data, TODAY))


class Views(unittest.TestCase):
    def test_tree_hangs_every_branch_on_a_root(self):
        nodes = {n["id"]: n for n in deadends.tree(DATA)}
        for n in nodes.values():
            if n["parent"]:
                self.assertIn(n["parent"], nodes, n["id"])
        self.assertEqual(nodes["fork:beast-bus-path/drive-app"]["verdict"], "chosen")

    def test_views_fresh(self):
        # index.html also carries labels from the forks log and terrain, which other work appends to; it is rebuilt by
        # deadends.py build and is not held fresh here, so a fork row elsewhere never fails this pack's CI.
        for path, text in ((deadends.DOC, deadends.draw_doc(DATA)), (deadends.CALLS, deadends.draw_calls(DATA))):
            with open(path, encoding="utf-8") as fh:
                self.assertEqual(fh.read(), text, f"{os.path.basename(path)} is stale: run deadends.py build")


if __name__ == "__main__":
    unittest.main()
