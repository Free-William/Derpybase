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
        self.assertEqual(call(row(), row(family="openai", run="r2", independent="no", source="r1")), "one-witness")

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

    def test_a_late_report_of_an_old_failure_is_history(self):
        self.assertEqual(call(row(at="2026-12-01"), row(cause="revived", at="2026-12-10", run="p"),
                              row(at="2026-12-05", family="openai", run="late")), "revived")

    def test_out_of_order_results_line_up_by_date(self):
        a = [row(at="2026-12-10", run="new", family="openai"), row(at="2026-12-01", run="old"),
             row(cause="revived", at="2026-12-05", run="p", family="google")]
        self.assertEqual(call(*a), "one-witness")

    def test_stubborn_needs_the_same_failure(self):
        self.assertEqual(call(row(), row(cause="timeout", run="r2")), "one-witness")
        self.assertEqual(call(row(cause="timeout"), row(cause="timeout", run="r2")), "stubborn")

    def test_two_families_timing_out_is_not_one_family(self):
        self.assertEqual(call(row(cause="timeout"), row(cause="timeout", family="openai", run="r2")), "agreed-unsure")

    # C61 recheck on PR 822 (Antigravity on DERPY, Codex on BEAST)
    def test_dependent_rows_never_make_or_break_stubborn(self):
        two = [row(cause="timeout"), row(cause="timeout", run="r2")]
        deps = [row(cause="wrong-answer", run=f"d{i}", independent="no", source="r1") for i in range(3)]
        self.assertEqual(call(*two, *deps), "stubborn")
        self.assertEqual(call(row(cause="timeout"), row(cause="timeout", run="d", independent="no", source="r1")), "one-witness")

    def test_same_day_times_order_the_rows(self):
        self.assertEqual(call(row(at="2026-12-19T15:00Z", cause="revived", run="p"), row(at="2026-12-19T09:00Z")), "revived")

    def test_two_families_failing_differently_agree_it_stops(self):
        self.assertEqual(call(row(), row(cause="timeout", family="openai", run="r2")), "agreed-unsure")

    def test_dependent_setting_rows_are_not_a_reopen(self):
        self.assertEqual(call(row(cause="harness", independent="no", source="x")), "dependent-only")

    def test_a_setting_row_is_not_a_family_vote(self):
        s, fams, runs = deadends.call_for([row(), row(cause="harness", family="openai", run="r2")], DATA)
        self.assertEqual((s["call"], fams), ("one-witness", ["anthropic"]))

    def test_only_a_person_clears_a_safety_stop(self):
        stop = row(cause="safety-stop", at="2026-12-01")
        self.assertEqual(call(stop, row(cause="revived", at="2026-12-02", family="openai", run="p")), "parked")
        self.assertEqual(call(stop, row(cause="revived", at="2026-12-02", family="human", run="p")), "revived")

    def test_a_dependent_safety_stop_still_parks(self):
        self.assertEqual(call(row(), row(cause="safety-stop", family="openai", run="s", independent="no", source="r1")), "parked")

    def test_a_gap_is_never_dead(self):
        self.assertEqual(call(row(cause="gap", family="tool")), "one-witness")
        self.assertNotEqual(call(row(cause="gap"), row(family="openai", run="r2")), "dead")

    def test_a_relayed_human_pass_does_not_clear_a_safety_stop(self):
        stop = row(cause="safety-stop", at="2026-12-01")
        relay = row(cause="revived", at="2026-12-02", family="human", run="h", independent="no", source="x")
        model = row(cause="revived", at="2026-12-03", family="openai", run="p")
        self.assertEqual(call(stop, relay, model), "parked")

    def test_padded_run_ids_are_one_run(self):
        self.assertEqual(call(row(cause="timeout", run="r1"), row(cause="timeout", run=" r1 ")), "one-witness")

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
        self.assertIn("DE4", trip(row(run="  ")))

    def test_de5_sealed_rows_changed(self):
        d = copy.deepcopy(DATA)
        d["seals"] = [{"rows": "1", "sha256": "0" * 64, "sealed_at": "t", "note": ""}]
        self.assertIn("DE5", {c for c, _, _ in deadends.check(d, TODAY)})

    def test_de6_not_independent_without_source(self):
        self.assertIn("DE6", trip(row(independent="no")))

    def test_de7_to_human_is_flagged(self):
        self.assertIn("DE7", trip(row(cause="safety-stop")) | trip(row(cause="safety-stop", branch="task:team-round", family="google", run="g1")))

    def test_de9_written_out_of_date_order(self):
        self.assertIn("DE9", trip(row(at="2026-12-01", branch="ci:forks/gate")))

    def test_de6_independent_is_yes_or_no(self):
        self.assertIn("DE6", trip(row(independent="YES")))
        self.assertIn("DE6", trip(row(source="note")))

    def test_de8_counts_stubborn_and_ignores_backfill_and_dependents(self):
        self.assertIn("DE8", trip(row(at="2026-11-01", branch="task:old", cause="timeout")) |
                      trip(row(at="2026-11-02", branch="task:old", cause="timeout", run="r2")))
        d = copy.deepcopy(DATA); d["seals"] = []
        d["deadends"] += [row(at="2026-12-18", branch="task:fresh"), row(at="2026-11-01", branch="task:fresh", run="old", family="openai", cause="timeout")]
        self.assertNotIn("task:fresh", " ".join(m for c, _, m in deadends.check(d, TODAY) if c == "DE8"))
        d["deadends"] = copy.deepcopy(DATA["deadends"]) + [row(at="2026-11-01", branch="task:x"), row(at="2026-12-18", branch="task:x", run="d", independent="no", source="r1")]
        self.assertIn("task:x", " ".join(m for c, _, m in deadends.check(d, TODAY) if c == "DE8"))

    def test_de8_backfill_does_not_age_a_recent_retry(self):
        # Codex on DERPY (C61): a harness failure backfilled at 12-01 must not age a later retry, in either order.
        for cause in ("wrong-answer", "harness"):
            for day, stale in (("04", True), ("05", False), ("19", False)):
                recent = row(at=f"2026-12-{day}", branch="task:bf", cause=cause, run="new")
                old = row(at="2026-12-01", branch="task:bf", cause="harness", run="old")
                for pair in ((recent, old), (old, recent)):
                    d = copy.deepcopy(DATA); d["seals"] = []
                    d["deadends"] += list(pair)
                    got = [m for c, _, m in deadends.check(d, TODAY) if c == "DE8" and "task:bf" in m]
                    self.assertEqual(len(got), 1 if stale else 0, (cause, day, got))
                    if stale:
                        self.assertIn(f"2026-12-{day}", got[0])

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
