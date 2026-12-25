# Team DERPY (Claude, R8 of "the timeline where curation won"), 2026-12-25.
"""Programs wait at a gate before they may run on approved rows (R8).

Measure: programs.csv has an approval column; the runner refuses an unapproved program on approved rows, tested.

The rule is rows: rows/program-states.csv names the states (approval, origin, data) and rows/program-gate.csv says
which approval state may run on which rows, with a why. derpish.py only reads them (Language.gate, Run.call) and
checks them (check T11). This test runs real programs from rows/programs.csv in each state, then breaks the rows and
the code one way at a time and shows each break is caught.
"""
import csv
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import derpish  # noqa: E402

PANTRY = "business/food pantry"
STATE = {"money": 300, "helpers": 4, "hours": 2, "boxes": 20}   # 20 boxes, 2 hours: 20 families served, 60 waiting
DATA = ("sandbox", "proposed", "approved", "unstated")


def with_approval(T, key, approval, origin="inferred"):
    """T with one program row's approval changed, the way a proposed copy of it would arrive."""
    row = dict(T.programs[key])
    row.update(approval=approval, origin=origin, approved_by="" if approval != "approved" else row["approved_by"])
    T.programs[key] = row
    return T


def outcome(T, program, data):
    """('runs', answer) or ('held', note) for one run on the pantry's state."""
    v = derpish.run(T, program, PANTRY, {"state": dict(STATE)}, data=data)
    return ("held", v.note) if isinstance(v, derpish.Held) else ("runs", v)


def verdicts(make):
    """Everything this test claims, as one dict, for a Language maker (so a mutant can be swapped in)."""
    out = {}
    for approval in ("approved", "proposed", "rejected", "unstated"):
        for data in DATA:
            T = make()
            if approval != "approved":
                with_approval(T, ("families served", PANTRY), approval)
            out[("direct", approval, data)] = outcome(T, "families served", data)
            # nested: the approved outer program reaches the changed inner one, and the gate still stops it
            out[("nested", approval, data)] = outcome(T, "every family served", data)
    out["T11"] = derpish.check(make(), only={"T11"})[0][1]
    return out


def duplicating_gate(extra, make=derpish.Language):
    """A Language maker whose program-gate.csv has `extra` appended (a second row for a pair already said)."""
    def made():
        T = make()
        rows = list(derpish._csv("program-gate.csv")) + [extra]
        T.program_gate = {(r["approval"], r["data"]): r for r in rows}   # what a dict alone would do: last row wins
        T.program_gate_conflicts = derpish._conflicts(rows, ("approval", "data"), None)
        return T
    return made


def conflicting_program(make=derpish.Language, key=("families served", PANTRY)):
    """A Language maker where `key` is written twice in programs.csv, once approved and once proposed."""
    def made():
        T = make()
        approved = T.programs[key]
        proposed = dict(approved, approval="proposed", origin="inferred", approved_by="")
        T.program_conflicts = derpish._conflicts([proposed, approved], ("program", "scope"), ("approval",))
        return T   # T.programs still holds the approved row, as if it came last
    return made


def gate_why(approval, data):
    for r in derpish._csv("program-gate.csv"):
        if (r["approval"], r["data"]) == (approval, data):
            return r["why"]


class ProgramGate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.v = verdicts(derpish.Language)

    def test_programs_csv_has_approval_and_origin(self):
        for where in [derpish.ROWS] + [os.path.join(derpish.PACKS, p) for p in sorted(os.listdir(derpish.PACKS))]:
            path = os.path.join(where, "programs.csv")
            if not os.path.exists(path):
                continue
            with open(path, newline="", encoding="utf-8") as f:
                head = next(csv.reader(f))
            for col in ("approval", "origin", "approved_by"):
                self.assertIn(col, head, path)
        self.assertTrue(self.v["T11"], "check T11 (approved_programs) passes on the real rows")

    def test_approved_program_runs_on_approved_rows(self):
        self.assertEqual(self.v[("direct", "approved", "approved")], ("runs", 20))
        self.assertEqual(self.v[("nested", "approved", "approved")], ("runs", False))

    def test_unapproved_program_is_held_on_approved_rows_with_the_gates_reason(self):
        for approval in ("proposed", "rejected", "unstated"):
            for kind in ("direct", "nested"):
                got = self.v[(kind, approval, "approved")]
                self.assertEqual(got[0], "held", (kind, approval))
                self.assertIn("families served", got[1])
                self.assertIn(gate_why(approval, "approved"), got[1], "the hold carries the gate row's why")

    def test_proposed_program_runs_where_nothing_is_relied_on(self):
        for data in ("sandbox", "proposed"):
            self.assertEqual(self.v[("direct", "proposed", data)], ("runs", 20), data)
        self.assertEqual(self.v[("direct", "proposed", "unstated")][0], "held", "rows nobody named are not sandbox")

    def test_rejected_program_runs_only_in_the_sandbox(self):
        for data in DATA:
            self.assertEqual(self.v[("direct", "rejected", data)][0], "runs" if data == "sandbox" else "held", data)

    def test_every_state_follows_its_gate_row(self):
        for approval in ("approved", "proposed", "rejected", "unstated"):
            for data in DATA:
                want = [r["runs"] for r in derpish._csv("program-gate.csv") if (r["approval"], r["data"]) == (approval, data)]
                self.assertEqual(len(want), 1, (approval, data))
                self.assertEqual(self.v[("direct", approval, data)][0], "runs" if want[0] == "yes" else "held", (approval, data))

    def test_conflicting_gate_rows_fail_T11_and_never_run(self):
        flip = dict(next(r for r in derpish._csv("program-gate.csv") if (r["approval"], r["data"]) == ("proposed", "approved")),
                    runs="yes")
        T = duplicating_gate(flip)()
        ok, bad = derpish.check(T, only={"T11"})[0][1:]
        self.assertFalse(ok)
        self.assertTrue(any("2 rows for a proposed program on approved rows" in x for x in bad), bad)
        with_approval(T, ("families served", PANTRY), "proposed")
        got = outcome(T, "families served", "approved")
        self.assertEqual(got[0], "held", "a last row saying yes does not win")
        self.assertIn("more than once", got[1])
        # an exact duplicate is caught too: one row per pair
        same = next(r for r in derpish._csv("program-gate.csv") if (r["approval"], r["data"]) == ("approved", "approved"))
        self.assertFalse(derpish.check(duplicating_gate(dict(same))(), only={"T11"})[0][1])

    def test_conflicting_program_approval_fails_T11_and_never_runs(self):
        T = conflicting_program()()
        ok, bad = derpish.check(T, only={"T11"})[0][1:]
        self.assertFalse(ok)
        self.assertTrue(any("disagree on approval" in x for x in bad), bad)
        for data in DATA:
            got = outcome(T, "families served", data)
            self.assertEqual(got[0], "held", data)
            self.assertIn("disagree on approval", got[1])
        # and on the shelf: the same program written twice in programs.csv with different approval
        with tempfile.TemporaryDirectory() as d:
            src = list(derpish._csv("programs.csv"))
            src.append(dict(src[0], approval="proposed", origin="inferred", approved_by=""))
            with open(os.path.join(d, "programs.csv"), "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=list(src[0]))
                w.writeheader()
                w.writerows(src)
            T = derpish.Language()
            T.rows = d
            bad = derpish.check(T, only={"T11"})[0][2]
            self.assertTrue(any("written more than once with different approval" in x for x in bad), bad)

    def test_mutants_are_caught(self):
        real = derpish.Language
        gate_rows = list(derpish._csv("program-gate.csv"))

        def dropping(i):
            def make():
                T = real()
                T.program_gate = {(r["approval"], r["data"]): r for j, r in enumerate(gate_rows) if j != i}
                return T
            return make

        def flipping(key, runs):
            def make():
                T = real()
                T.program_gate = dict(T.program_gate)
                T.program_gate[key] = dict(T.program_gate[key], runs=runs)
                return T
            return make

        def no_gate():
            T = real()
            T.gate = lambda p, data: None   # code mutant: the runner never asks the gate
            return T


        mutants = {"drop gate row %d (%s on %s)" % (i, r["approval"], r["data"]): dropping(i) for i, r in enumerate(gate_rows)}
        mutants["proposed may run on approved rows"] = flipping(("proposed", "approved"), "yes")
        mutants["approved may not run on approved rows"] = flipping(("approved", "approved"), "no")
        mutants["runner skips the gate"] = no_gate
        mutants["second gate row lets proposed run on approved rows"] = duplicating_gate(
            dict(gate_rows[[(r["approval"], r["data"]) for r in gate_rows].index(("proposed", "approved"))], runs="yes"))
        mutants["gate row said twice the same way"] = duplicating_gate(dict(gate_rows[0]))
        mutants["program written twice, approved and proposed"] = conflicting_program()
        caught = {name: verdicts(make) != self.v for name, make in mutants.items()}
        self.assertEqual([n for n, c in caught.items() if not c], [], "every mutant changes a verdict")
        for name in ("second gate row lets proposed run on approved rows", "gate row said twice the same way",
                     "program written twice, approved and proposed"):
            self.assertFalse(verdicts(mutants[name])["T11"], "check T11 itself fails on: " + name)

        # a program row on the shelf that drops its approval is caught by check T11
        with tempfile.TemporaryDirectory() as d:
            src = list(derpish._csv("programs.csv"))
            src[0]["approval"] = ""
            with open(os.path.join(d, "programs.csv"), "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=list(src[0]))
                w.writeheader()
                w.writerows(src)
            T = real()
            T.rows = d
            bad = derpish.check(T, only={"T11"})[0][2]
            self.assertTrue(any("has approval ''" in x for x in bad), bad)
        print("%d mutants, all caught" % (len(mutants) + 1))


if __name__ == "__main__":
    unittest.main(verbosity=2)
