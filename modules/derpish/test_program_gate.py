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


# ---------------------------------------------------------------------------------------------------- a held test row
# Antigravity on PR 1202: keep and the every, any, count and first where words asked `if r.one(p, x)`, and a hold is
# falsy, so a per-row test that waits at the gate dropped the row instead of holding the answer. Reproduced on
# bluebonnet 'months covered': with 'counts as cover' only proposed, every row dropped and the months came back empty.
BLUEBONNET = "healthcare/bluebonnet/eligibility"
SPAN = [{"span_start": "2024-01-03", "span_end": "2024-03-20", "status": "A", "span_end_exclusive": "2024-03-21"}]
PER_ROW = {   # core word: its values (the per-row program is 'counts as cover' wherever it says program)
    "keep": [SPAN, "counts as cover"], "count where": [SPAN, "counts as cover"], "any where": [SPAN, "counts as cover"],
    "every where": [SPAN, "counts as cover"], "share where": [SPAN, "counts as cover"],
    "first where": [SPAN, "counts as cover"], "set aside": [SPAN, "counts as cover"],
    "split at": [SPAN, "counts as cover", True], "pair up": [SPAN + SPAN, "counts as cover"],
    "each": [SPAN, "counts as cover"], "group": [SPAN, "counts as cover"], "count by": [SPAN, "counts as cover"],
    "in order of": [SPAN, "counts as cover"], "nearest of": [SPAN, "counts as cover"],
    "oldest of": [SPAN, "counts as cover"], "newest of": [SPAN, "counts as cover"],
    "each pile": [{"a": SPAN[0]}, "counts as cover"], "add up each": [{"a": SPAN}, "counts as cover"],
    "up to n tries": ["counts as cover", SPAN[0], 2], "try each": [["counts as cover"], SPAN[0], "counts as cover"],
}


def held_test_verdicts(make):
    """What a run gives when a per-row test is proposed and the rows are approved: the bluebonnet months, and each
    core word that is handed a program, called on its own."""
    def proposed():
        return with_approval(make(), ("counts as cover", "calendar"), "proposed")
    out = {}
    for data in ("approved", "proposed"):
        for prog in ("months covered", "member months"):
            try:
                got = derpish.run(proposed(), prog, BLUEBONNET, {"rows": SPAN}, data=data)
            except Exception as e:   # what reading a hold as a list does
                out[(prog, data)] = "raised %s" % type(e).__name__
                continue
            out[(prog, data)] = {k: ("held", v.note) if isinstance(v, derpish.Held) else ("runs", v) for k, v in got.items()} \
                if isinstance(got, dict) else got
    T = proposed()
    for w, vals in PER_ROW.items():
        r = derpish.Run(T, BLUEBONNET, data="approved")
        try:
            v = r.op(T.words[w]["op"], list(vals), T.slots(w, BLUEBONNET)[0])
        except Exception as e:   # what reading a hold as a list does
            v = "raised %s" % type(e).__name__
        out[("word", w)] = ("held", v.note) if isinstance(v, derpish.Held) else ("runs", repr(v))
    return out


class HeldPerRowTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.v = held_test_verdicts(derpish.Language)
        cls.why = gate_why("proposed", "approved")

    def test_bluebonnet_months_covered_waits_instead_of_coming_back_empty(self):
        for prog in ("months covered", "member months"):
            got = self.v[(prog, "approved")]
            for k in ("months touched", "middle months", "days per month"):
                self.assertEqual(got[k][0], "held", (prog, k, got[k]))
                self.assertIn("counts as cover", got[k][1])
                self.assertIn(self.why, got[k][1], "the hold carries the gate row's why")
        # where the gate lets a proposed program run, the months are the real ones
        self.assertEqual(self.v[("months covered", "proposed")]["months touched"], ("runs", ["2024-01", "2024-02", "2024-03"]))

    def test_every_word_handed_a_program_holds_with_the_gates_reason(self):
        for w in PER_ROW:
            got = self.v[("word", w)]
            self.assertEqual(got[0], "held", (w, got))
            self.assertIn(self.why, got[1], w)

    def test_per_row_data_holds(self):
        """Every per-row word preserves data holds as well as gate holds (gap Q10, 12-31; keep, count where and any
        where used to count a data hold as no, PR 493, kept as a decision fork)."""
        r = derpish.Run(derpish.Language(), BLUEBONNET, data="approved")
        r.call = lambda name, vals, parent=None: derpish.Held("no status", "missing")   # every row's test holds on data
        for op in ("count_where", "keep", "any_where", "every_where"):
            got = r.op(op, [SPAN, "counts as cover"], ["list", "program"])
            self.assertEqual(got, derpish.Held("no status", "missing"), op)

    def test_mutants_are_caught(self):
        real_op = derpish.Run.op

        def coercing(self, op, vals, slots):   # the old runner: a held test is a no, and the row drops
            return derpish.OPS[op](self, *vals)

        def per_row_only(self, op, vals, slots):   # catches the per-row hold but reads a held list as a list
            self.waiting.append([])
            try:
                out = derpish.OPS[op](self, *vals)
            finally:
                waits = self.waiting.pop()
            return waits[0] if waits and "program" in slots else out

        def plain_gate_hold():   # the gate's hold is a plain Held, so nothing tells it from a data hold
            T = derpish.Language()
            gate = T.gate
            T.gate = lambda p, data: (lambda w: w if w is None else derpish.Held(w.note, w.kind))(gate(p, data))
            return T

        caught = []
        for name, op in (("coercing runner", coercing), ("per-row hold only", per_row_only)):
            derpish.Run.op = op
            try:
                caught.append((name, held_test_verdicts(derpish.Language) != self.v))
            finally:
                derpish.Run.op = real_op
        caught.append(("gate hold is a plain hold", held_test_verdicts(plain_gate_hold) != self.v))
        self.assertEqual([n for n, c in caught if not c], [], "every mutant changes a verdict")
        print("%d held-test mutants, all caught" % len(caught))


if __name__ == "__main__":
    unittest.main(verbosity=2)
