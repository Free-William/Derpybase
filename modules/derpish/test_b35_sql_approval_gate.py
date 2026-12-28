# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""B35 / R8 SQLite program approval gate: compiled SQLite must refuse unapproved programs
and dependencies according to rows/program-gate.csv (closing the R8 bypass in compile.py)."""
import csv
import os
import sqlite3
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import compile as cp  # noqa: E402
import derpish as dl  # noqa: E402

TANK_SCOPE = "business/rain tank"
TANK_APPROVED = "water over full"
TANK_PROPOSED = "check tank report"
TANK_FIELDS = ("capacity", "opening", "rain", "demand", "spill", "miss", "closing")
TANK_CASES = [
    # Case 1: returns True in sandbox; must still be withheld at the gate on unstated/approved
    {"capacity": 5, "opening": 5, "rain": 3, "demand": 4, "spill": 3, "miss": 0, "closing": 1},
    # Case 2: impossible report (too little rain for spill)
    {"capacity": 2, "opening": 0, "rain": 2, "demand": 2, "spill": 1, "miss": 1, "closing": 0},
    # Case 3: int64 boundary valid report
    {"capacity": 2**63 - 1, "opening": 2**63 - 1, "rain": 2**63 - 1, "demand": 0,
     "spill": 2**63 - 1, "miss": 0, "closing": 2**63 - 1},
    # Case 4: blank rain -> data hold
    {"capacity": 5, "opening": 0, "rain": None, "demand": 1, "spill": 0, "miss": 1, "closing": 0},
]


def _gate_rows():
    with open(os.path.join(HERE, "rows", "program-gate.csv"), newline="", encoding="utf-8") as f:
        return {(r["approval"], r["data"]): (r["runs"], r["why"]) for r in csv.DictReader(f)}


def _with_approval(T, key, approval, origin="inferred"):
    row = dict(T.programs[key])
    if approval == "unstated":
        row.pop("approval", None)
        row["approved_by"] = ""
    else:
        row["approval"] = approval
        row["approved_by"] = row.get("approved_by", "merged to master") if approval == "approved" else ""
    row["origin"] = origin
    T.programs[key] = row
    return T


def _make_tank_db():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE raw (%s)" % ", ".join('"%s"' % c for c in TANK_FIELDS))
    con.executemany(
        "INSERT INTO raw VALUES (%s)" % ", ".join("?" for _ in TANK_FIELDS),
        [[r[c] for c in TANK_FIELDS] for r in TANK_CASES],
    )
    return con


class SqlApprovalGateTests(unittest.TestCase):
    def test_proposed_rain_tank_refuses_every_sql_entrypoint_by_default_and_on_approved(self):
        """Offline-tank R8 bypass: check tank report (proposed) must refuse across all SQLite entry points
        on default (unstated) and approved rows, even though case 1 returns True in sandbox."""
        T = dl.Language(packs=["rain-tank"])
        gate = _gate_rows()
        con = _make_tank_db()
        self.addCleanup(con.close)

        for data_kw in ({}, {"data": "unstated"}, {"data": "approved"}):
            data = data_kw.get("data", "unstated")
            why = gate[("proposed", data)][1]

            with self.assertRaises(cp.ProgramGateError) as ctx:
                cp.to_sql(T, TANK_PROPOSED, TANK_SCOPE, "raw", **data_kw)
            self.assertIsInstance(ctx.exception, cp.NoSQL)
            self.assertIn(TANK_PROPOSED, str(ctx.exception))
            self.assertIn(why, str(ctx.exception))

            with self.assertRaises(cp.ProgramGateError):
                cp.checked_sql(con, "raw", T, TANK_PROPOSED, TANK_SCOPE, **data_kw)
            with self.assertRaises(cp.ProgramGateError):
                cp.run_sql_table(con, "raw", T, TANK_PROPOSED, TANK_SCOPE, **data_kw)
            with self.assertRaises(cp.ProgramGateError):
                cp.run_sql_rows(T, TANK_PROPOSED, TANK_SCOPE, [TANK_CASES[0]], **data_kw)
            with self.assertRaises(cp.ProgramGateError):
                cp.stage_sql_rows(T, TANK_PROPOSED, TANK_SCOPE, [TANK_CASES[0]], **data_kw)
            with self.assertRaises(cp.ProgramGateError):
                cp.load_sql(con, T, TANK_PROPOSED, TANK_SCOPE, "raw", **data_kw)
            with self.assertRaises(cp.ProgramGateError):
                cp.sql_fields(T, TANK_PROPOSED, TANK_SCOPE, **data_kw)
            with self.assertRaises(cp.ProgramGateError):
                cp.check_sql_table(con, "raw", T, TANK_PROPOSED, TANK_SCOPE, **data_kw)
            with self.assertRaises(cp.ProgramGateError):
                cp.sql_table_problems(con, "raw", T, TANK_PROPOSED, TANK_SCOPE, **data_kw)
            self.assertIsNone(cp.sql_kind(T, TANK_PROPOSED, TANK_SCOPE, **data_kw))

            # Approved sibling in the same pack still compiles and executes cleanly.
            sql_ok = cp.checked_sql(con, "raw", T, TANK_APPROVED, TANK_SCOPE, **data_kw)
            self.assertEqual(con.execute(sql_ok).fetchone(), (3, None))

    def test_proposed_rain_tank_allowed_on_sandbox_and_proposed_data(self):
        """Explicit sandbox/proposed data lets proposed check tank report compile and match the interpreter."""
        T = dl.Language(packs=["rain-tank"])
        con = _make_tank_db()
        self.addCleanup(con.close)

        for data in ("sandbox", "proposed"):
            self.assertEqual(cp.sql_kind(T, TANK_PROPOSED, TANK_SCOPE, data=data), "row")
            sql = cp.checked_sql(con, "raw", T, TANK_PROPOSED, TANK_SCOPE, data=data)
            got = con.execute(sql).fetchall()
            self.assertEqual(len(got), 4)
            # Case 1 and 3 are True (1, None); Case 2 and 4 are data holds (None, note)
            self.assertEqual(got[0], (1, None))
            self.assertIsNone(got[1][0])
            self.assertIn("too little rain", got[1][1])
            self.assertEqual(got[2], (1, None))
            self.assertIsNone(got[3][0])
            self.assertIn("rain", got[3][1])
            for row, (val, note) in zip(TANK_CASES, got):
                iv = dl.run(T, TANK_PROPOSED, TANK_SCOPE, {"line": row}, data=data)
                if isinstance(iv, dl.Held):
                    self.assertIsNone(val)
                    self.assertEqual(note, iv.note)
                else:
                    self.assertEqual((val, note), (1 if iv is True else iv, None))

            # load_sql, run_sql_rows, and stage_sql_rows also honor explicit data=
            self.assertIsInstance(cp.load_sql(con, T, TANK_PROPOSED, TANK_SCOPE, "raw", data=data), str)
            self.assertEqual(cp.run_sql_rows(T, TANK_PROPOSED, TANK_SCOPE, [TANK_CASES[0]], data=data), [(1, None)])
            self.assertEqual(cp.stage_sql_rows(T, TANK_PROPOSED, TANK_SCOPE, [TANK_CASES[0]], data=data), [(1, None)])

    def test_full_program_gate_csv_matrix_parity(self):
        """Every (approval, data) cell in rows/program-gate.csv matches derpish.run in compiled SQLite."""
        gate = _gate_rows()
        con = _make_tank_db()
        self.addCleanup(con.close)

        for (approval, data), (runs, why) in sorted(gate.items()):
            T = dl.Language(packs=["rain-tank"])
            _with_approval(T, (TANK_APPROVED, TANK_SCOPE), approval)
            with self.subTest(approval=approval, data=data, runs=runs):
                iv = dl.run(T, TANK_APPROVED, TANK_SCOPE, {"line": TANK_CASES[0]}, data=data)
                if runs == "yes":
                    self.assertEqual(iv, 3)
                    got = cp.run_sql_table(con, "raw", T, TANK_APPROVED, TANK_SCOPE, data=data)
                    self.assertEqual(got[0], (3, None))
                else:
                    self.assertIsInstance(iv, dl.Waits)
                    with self.assertRaises(cp.ProgramGateError) as ctx:
                        cp.run_sql_table(con, "raw", T, TANK_APPROVED, TANK_SCOPE, data=data)
                    self.assertIn(why, str(ctx.exception))
                    self.assertEqual(ctx.exception.waits.note, iv.note)

        # Unknown / empty / None / case-or-space-varied data states fail closed.
        T = dl.Language(packs=["rain-tank"])
        for bad_data in ("live", "", None, "SANDBOX", "sandbox ", " approved"):
            with self.assertRaises(cp.ProgramGateError):
                cp.to_sql(T, TANK_APPROVED, TANK_SCOPE, "raw", data=bad_data)
            with self.assertRaises(cp.ProgramGateError):
                cp.to_sql(T, TANK_PROPOSED, TANK_SCOPE, "raw", data=bad_data)

        # Gate refuses before table lookup or schema errors on load_sql / checked_sql.
        with self.assertRaises(cp.ProgramGateError):
            cp.load_sql(con, T, TANK_PROPOSED, TANK_SCOPE, "nonexistent_table")
        with self.assertRaises(cp.ProgramGateError):
            cp.checked_sql(con, "nonexistent_table", T, TANK_PROPOSED, TANK_SCOPE, schema="")

    def test_transitive_row_dependency_including_untaken_branch_refuses(self):
        """An approved outer row program calling a proposed inner helper (directly, 2-hop, or in an
        untaken either branch) must refuse at SQL compile time."""
        T = dl.Language()
        sc = "tables"
        # helper -> leaf (proposed); outer -> approved, calls helper inside an untaken either branch
        T.programs[("leaf helper", sc)] = {
            "program": "leaf helper", "scope": sc, "takes": "row", "gives": "answer",
            "says": "leaf helper of {1}", "about": "test", "source": "test",
            "approval": "proposed", "origin": "inferred", "approved_by": "",
        }
        T.steps[("leaf helper", sc)] = [
            {"program": "leaf helper", "scope": sc, "step": "1", "name": "answer", "word": "field", "args": 'row|"x"'},
        ]
        T.programs[("mid helper", sc)] = {
            "program": "mid helper", "scope": sc, "takes": "row", "gives": "answer",
            "says": "mid helper of {1}", "about": "test", "source": "test",
            "approval": "approved", "origin": "supplied", "approved_by": "test",
        }
        T.steps[("mid helper", sc)] = [
            {"program": "mid helper", "scope": sc, "step": "1", "name": "answer", "word": "leaf helper", "args": "row"},
        ]
        T.programs[("outer approved", sc)] = {
            "program": "outer approved", "scope": sc, "takes": "row", "gives": "answer",
            "says": "outer approved of {1}", "about": "test", "source": "test",
            "approval": "approved", "origin": "supplied", "approved_by": "test",
        }
        T.steps[("outer approved", sc)] = [
            {"program": "outer approved", "scope": sc, "step": "1", "name": "flag", "word": "is", "args": "1|1"},
            {"program": "outer approved", "scope": sc, "step": "2", "name": "alt", "word": "mid helper", "args": "row"},
            {"program": "outer approved", "scope": sc, "step": "3", "name": "answer", "word": "either", "args": "flag|1|alt"},
        ]

        for data in ("unstated", "approved"):
            with self.assertRaises(cp.ProgramGateError) as ctx:
                cp.to_sql(T, "outer approved", sc, "items", data=data)
            self.assertIn("leaf helper", str(ctx.exception))

        # Allowed in sandbox
        sql = cp.to_sql(T, "outer approved", sc, "items", data="sandbox")
        self.assertIn("SELECT", sql)

        # Self-recursive proposed program refuses cleanly without infinite recursion
        T.programs[("self loop", sc)] = {
            "program": "self loop", "scope": sc, "takes": "row", "gives": "answer",
            "says": "self loop of {1}", "about": "test", "source": "test",
            "approval": "proposed", "origin": "inferred", "approved_by": "",
        }
        T.steps[("self loop", sc)] = [
            {"program": "self loop", "scope": sc, "step": "1", "name": "answer", "word": "self loop", "args": "row"},
        ]
        with self.assertRaises(cp.ProgramGateError):
            cp.to_sql(T, "self loop", sc, "items")

    def test_table_program_slot_dependency_refuses(self):
        """An approved table-level program passing a proposed helper to a program-slot word (keep/each/etc.)
        must refuse in compiled SQLite, both via inherited scope and direct scope override."""
        T = dl.Language()
        sc = "healthcare/bluebonnet/eligibility"   # inherits ("counts as cover", "calendar")
        _with_approval(T, ("counts as cover", "calendar"), "proposed")
        T.programs[("approved cover count", sc)] = {
            "program": "approved cover count", "scope": sc, "takes": "rows", "gives": "answer",
            "says": "approved cover count of {1}", "about": "test", "source": "test",
            "approval": "approved", "origin": "supplied", "approved_by": "test",
        }
        T.steps[("approved cover count", sc)] = [
            {"program": "approved cover count", "scope": sc, "step": "1", "name": "kept", "word": "keep", "args": "rows|counts as cover"},
            {"program": "approved cover count", "scope": sc, "step": "2", "name": "answer", "word": "count", "args": "kept"},
        ]

        for data in ("unstated", "approved"):
            with self.assertRaises(cp.ProgramGateError) as ctx:
                cp.to_sql(T, "approved cover count", sc, "elig", data=data)
            self.assertIn("counts as cover", str(ctx.exception))

        # Allowed in sandbox
        self.assertIn("SELECT", cp.to_sql(T, "approved cover count", sc, "elig", data="sandbox"))

        # Also verify a direct table-level proposed pack program refuses across SQLite entry points
        Tj = dl.Language(packs=["judged-events"])
        for data in ("unstated", "approved"):
            with self.assertRaises(cp.ProgramGateError):
                cp.to_sql(Tj, "verify panel", "games/judged events", "marks", data=data)
            self.assertIsNone(cp.sql_kind(Tj, "verify panel", "games/judged events", data=data))
        self.assertEqual(cp.sql_kind(Tj, "verify panel", "games/judged events", data="sandbox"), "table")

    def test_conflicting_program_and_gate_rows_fail_closed_even_in_sandbox(self):
        """Duplicate program rows disagreeing on approval or duplicate program-gate.csv rows must fail closed
        even on data='sandbox'."""
        T = dl.Language(packs=["rain-tank"])
        key = (TANK_APPROVED, TANK_SCOPE)
        approved = T.programs[key]
        proposed = dict(approved, approval="proposed", origin="inferred", approved_by="")
        T.program_conflicts = dl._conflicts([proposed, approved], ("program", "scope"), ("approval",))
        for data in ("unstated", "approved", "sandbox"):
            with self.assertRaises(cp.ProgramGateError) as ctx:
                cp.to_sql(T, TANK_APPROVED, TANK_SCOPE, "raw", data=data)
            self.assertIn("disagree on approval", str(ctx.exception))

        T2 = dl.Language(packs=["rain-tank"])
        rows = list(dl._csv("program-gate.csv")) + [
            {"approval": "proposed", "data": "approved", "runs": "yes", "why": "duplicate permissive row"}
        ]
        T2.program_gate = {(r["approval"], r["data"]): r for r in rows}
        T2.program_gate_conflicts = dl._conflicts(rows, ("approval", "data"), None)
        with self.assertRaises(cp.ProgramGateError) as ctx:
            cp.to_sql(T2, TANK_PROPOSED, TANK_SCOPE, "raw", data="approved")
        self.assertIn("more than once", str(ctx.exception))

        # Missing gate row fails closed
        T3 = dl.Language(packs=["rain-tank"])
        del T3.program_gate[("approved", "approved")]
        with self.assertRaises(cp.ProgramGateError):
            cp.to_sql(T3, TANK_APPROVED, TANK_SCOPE, "raw", data="approved")

    def test_all_proposed_pack_programs_refuse_default_and_approved_sql(self):
        """Zero proposed or rejected programs across all packs may compile to SQLite on unstated/approved."""
        all_packs = sorted(p for p in os.listdir(dl.PACKS) if os.path.isdir(os.path.join(dl.PACKS, p)))
        T = dl.Language(packs=all_packs)
        checked = 0
        for (prog, scope), row in sorted(T.programs.items()):
            if row.get("approval") in ("proposed", "rejected"):
                checked += 1
                for data in ("unstated", "approved"):
                    self.assertIsNone(
                        cp.sql_kind(T, prog, scope, data=data),
                        f"unapproved program {prog!r} @ {scope!r} ({row.get('approval')}) compiled on data={data!r}",
                    )
                    with self.assertRaises(cp.ProgramGateError):
                        cp.to_sql(T, prog, scope, "rows", data=data)
        self.assertGreater(checked, 0)

    def test_cli_sql_enforces_gate_and_supports_data_flag(self):
        """CLI `compile.py sql` enforces the gate by default and accepts `--data sandbox`."""
        script = os.path.join(HERE, "compile.py")
        # Core approved program succeeds by default
        ok_res = subprocess.run(
            [sys.executable, script, "sql", "day of row", "--scope", "tables", "--table", "dates"],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(ok_res.returncode, 0, ok_res.stderr)
        self.assertIn("SELECT", ok_res.stdout)

        # Pack proposed program refuses by default and on --data approved, succeeds with --data sandbox
        ref_res = subprocess.run(
            [sys.executable, script, "sql", TANK_PROPOSED, "--scope", TANK_SCOPE, "--table", "raw", "--pack", "rain-tank"],
            capture_output=True, text=True, check=False,
        )
        self.assertNotEqual(ref_res.returncode, 0)
        self.assertIn("waits at the gate", ref_res.stdout + ref_res.stderr)

        sb_res = subprocess.run(
            [sys.executable, script, "sql", TANK_PROPOSED, "--scope", TANK_SCOPE, "--table", "raw",
             "--pack", "rain-tank", "--data", "sandbox"],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(sb_res.returncode, 0, sb_res.stderr)
        self.assertIn("SELECT", sb_res.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
