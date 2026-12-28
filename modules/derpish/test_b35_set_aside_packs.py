"""Regression, 4-engine parity, R8 gate, mutant, and pack-wide guard tests for
B35 Held-swallow synthesis Section 1 + held-pop-health (cloud 560 Rule 0: Held is never a value).

Covers:
- `set_aside` routing: Held input list travels as Held; Held row or Held predicate
  verdict lands in `split["holds"]` as `{"row": row, "reason": held}`, never in
  `split["set aside"]` or `split["rest"]`, while ordinary negative (`False`) stays in
  `split["rest"]`.
- Positive predicates & `holds` output across `population-health`, `healthcare`, `bi`,
  and `studio-suite` checked `set aside` programs.
- `is unclassified year` and `is classified year` on a missing `risk_tier` column:
  returns `Held("missing column risk_tier", "missing")` across all 4 engines, never an error.
- HFRS & order comparisons (`less than`, `more than`, `at least`, `is before`,
  `smaller of`, `larger of`, `earlier of`, `later of`): NULL side carries a non-NULL
  `hold_reason` in SQLite; mismatched types (e.g. `""` or `"N/A"` vs `15`) hold across
  all 4 engines instead of crashing in Python or returning `"high"` in SQLite.
"""

import csv
from decimal import Decimal
import os
import sqlite3
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
import sys
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import compile as cp
import derpish as dl
from testkit import norm_held


def _exec_standalone(T, program, scope):
    src = cp.to_python(T, program, scope)
    ns = {}
    exec(src, ns)
    return ns["answer"], ns["Held"]


def _rebind_held(obj, held_cls):
    if isinstance(obj, dl.Held):
        return held_cls(obj.note, obj.kind)
    if isinstance(obj, list):
        return [_rebind_held(x, held_cls) for x in obj]
    if isinstance(obj, dict):
        return {k: _rebind_held(v, held_cls) for k, v in obj.items()}
    return obj


def _run_py3_inputs(T, program, scope, inputs, *, data="sandbox"):
    takes = T.program(program, scope)["takes"].split("|")
    ordered = [inputs[k] for k in takes]
    interp = dl.run(T, program, scope, inputs, data=data)
    loaded = cp.load_python(T, program, scope)(*ordered)
    st_fn, st_held = _exec_standalone(T, program, scope)
    standalone = st_fn(*(_rebind_held(v, st_held) for v in ordered))
    assert norm_held(interp) == norm_held(loaded) == norm_held(standalone), (
        f"3-way mismatch on {program} ({scope}) for {inputs!r}: "
        f"interp={interp!r}, loaded={loaded!r}, standalone={standalone!r}"
    )
    return interp


def _run_py3(T, program, scope, arg_name, value, *, data="sandbox"):
    return _run_py3_inputs(T, program, scope, {arg_name: value}, data=data)


def _sql_pair(row):
    return (row[0], row[1] if len(row) > 1 else None)


def _run_sql_pred(T, program, scope, cols, rows):
    con = sqlite3.connect(":memory:")
    try:
        con.execute("CREATE TABLE t_rows(%s)" % ", ".join('"%s"' % c for c in cols))
        placeholders = ", ".join("?" for _ in cols)
        con.executemany(
            "INSERT INTO t_rows VALUES (%s)" % placeholders,
            [[r.get(c) for c in cols] for r in rows],
        )
        via_table = [_sql_pair(r) for r in cp.run_sql_table(con, "t_rows", T, program, scope, require_raw=True, data="sandbox")]
        sql = cp.to_sql(T, program, scope, "t_rows", cols=cols, data="sandbox")
        via_to_sql = [_sql_pair(r) for r in con.execute(sql).fetchall()]
        assert via_table == via_to_sql, f"run_sql_table != to_sql(cols): {via_table!r} vs {via_to_sql!r}"
        return via_table
    finally:
        con.close()


def _parse_pipe(args_str):
    return [a.strip() for a in args_str.split("|")]


def _unquote(s):
    s = s.strip()
    if len(s) >= 2 and s[0] == '"' and s[-1] == '"':
        return s[1:-1]
    return s


# Unchecked helper explicitly wrapped by `checked leave out` in studio-suite.
UNCHECKED_SET_ASIDE_ALLOWLIST = {
    ("studio-suite", "leave out", "studio/suite/answers"),
}


def _add_hfrs_program(T, scope="healthcare/population health"):
    key = ("hfrs band from score", scope)
    T.programs[key] = {
        "program": key[0], "scope": scope, "takes": "year", "gives": "answer",
        "says": "the hfrs frailty band of {1}", "about": "Test-only HFRS band program (B35)",
        "source": "B35 held-pop-health", "approval": "proposed", "origin": "inferred", "approved_by": "",
    }
    T.steps[key] = [
        {"program": key[0], "scope": scope, "step": "1", "name": "score", "word": "field", "args": 'year|"hfrs"'},
        {"program": key[0], "scope": scope, "step": "2", "name": "neg", "word": "less than", "args": "score|0"},
        {"program": key[0], "scope": scope, "step": "3", "name": "is hi", "word": "more than", "args": "score|15"},
        {"program": key[0], "scope": scope, "step": "4", "name": "is mid", "word": "at least", "args": "score|5"},
        {"program": key[0], "scope": scope, "step": "5", "name": "mid or low", "word": "either", "args": 'is mid|"intermediate"|"low"'},
        {"program": key[0], "scope": scope, "step": "6", "name": "band", "word": "either", "args": 'is hi|"high"|mid or low'},
        {"program": key[0], "scope": scope, "step": "7", "name": "answer", "word": "held when", "args": 'neg|band|"negative hfrs score"'},
    ]
    return key


class TestB35SetAsidePacks(unittest.TestCase):
    def test_rule_row_exists_and_names_subjects(self):
        path = os.path.join(HERE, "rows", "held-pop-health.csv")
        with open(path, newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        self.assertGreaterEqual(len(rows), 10)
        self.assertTrue(all(r["rule"] == "held is never a value" for r in rows))
        subjects = {r["subject"] for r in rows}
        self.assertIn("set aside", subjects)
        self.assertIn("keep|each|in order of", subjects)
        self.assertIn("is unclassified year|is classified year", subjects)
        self.assertIn("has score fields|checked score order", subjects)
        self.assertIn(
            "less than|more than|at least|is before|smaller of|larger of|earlier of|later of",
            subjects,
        )
        cases = {r["input_case"] for r in rows}
        self.assertIn("NaN side", cases)
        self.assertIn("NaN side (SQLite boundary)", cases)
        self.assertIn("null and upstream Held", cases)
        self.assertIn("present Held wins or points", cases)
        nan_row = next(r for r in rows if r["input_case"] == "NaN side")
        self.assertEqual(nan_row["reason_pattern"], "not a number")

    def test_core_set_aside_holds_contract_all_three_python_paths(self):
        T = dl.Language()
        sc = "tables"
        T.programs[("probe pred", sc)] = {
            "program": "probe pred", "scope": sc, "takes": "row", "gives": "answer",
            "says": "whether {1} passes", "about": "Test predicate", "source": "B35",
            "approval": "proposed", "origin": "inferred", "approved_by": "",
        }
        T.steps[("probe pred", sc)] = [
            {"program": "probe pred", "scope": sc, "step": "1", "name": "v", "word": "field", "args": 'row|"v"'},
            {"program": "probe pred", "scope": sc, "step": "2", "name": "answer", "word": "more than", "args": "v|5"},
        ]
        T.programs[("probe aside", sc)] = {
            "program": "probe aside", "scope": sc, "takes": "rows", "gives": "answer",
            "says": "probe aside of {1}", "about": "Test set aside", "source": "B35",
            "approval": "proposed", "origin": "inferred", "approved_by": "",
        }
        T.steps[("probe aside", sc)] = [
            {"program": "probe aside", "scope": sc, "step": "1", "name": "answer", "word": "set aside", "args": "rows|probe pred"},
        ]

        # 1. Held input list travels as the exact original Held without TypeError.
        h_list = dl.Held("upstream list failure", "cannot judge")
        got_list = _run_py3(T, "probe aside", sc, "rows", h_list)
        self.assertIs(got_list, h_list)

        # 2. Mixed rows: True -> set aside, False -> rest, Held row / Held predicate -> holds.
        h_row = dl.Held("corrupt entry", "missing")
        h_val = dl.Held("bad metric", "cannot judge")
        rows = [
            {"id": 1, "v": 10},
            {"id": 2, "v": 2},
            {"id": 3, "v": None},
            {"id": 4, "v": h_val},
            {"id": 5, "v": "N/A"},
            h_row,
        ]
        got = _run_py3(T, "probe aside", sc, "rows", rows)
        self.assertEqual(got["set aside"], [{"id": 1, "v": 10}])
        self.assertEqual(got["rest"], [{"id": 2, "v": 2}])
        self.assertEqual(len(got["holds"]), 4)
        self.assertEqual(got["holds"][0]["row"], {"id": 3, "v": None})
        self.assertEqual(got["holds"][0]["reason"], dl.Held("nothing on one side of more than", "missing"))
        self.assertEqual(got["holds"][1]["row"], {"id": 4, "v": h_val})
        self.assertIs(got["holds"][1]["reason"], h_val)
        self.assertEqual(got["holds"][2]["row"], {"id": 5, "v": "N/A"})
        self.assertIsInstance(got["holds"][2]["reason"], dl.Held)
        self.assertIn("cannot compare", got["holds"][2]["reason"].note)
        self.assertIs(got["holds"][3]["row"], h_row)
        self.assertIs(got["holds"][3]["reason"], h_row)

    def test_population_health_holds_and_unclassified_kept_separate(self):
        T = dl.Language(packs=["population-health"])
        sc = "healthcare/population health"
        h = dl.Held("corrupt tier", "cannot judge")
        years = [
            {"member_id": "M_INT", "risk_tier": 4},
            {"member_id": "M_BOOL", "risk_tier": True},
            {"member_id": "M_HELD", "risk_tier": h},
            {"member_id": "M_OK", "risk_tier": "4 top 5%"},
            {"member_id": "M_LOW", "risk_tier": "1 low"},
            {"member_id": "M_MISS"},
            {"member_id": "M_NULL", "risk_tier": None},
            {"member_id": "M_BLANK", "risk_tier": ""},
            {"member_id": "M_SPACE", "risk_tier": "   "},
        ]
        got = _run_py3(T, "checked high risk members", sc, "years", years)
        self.assertEqual(got["high risk"], [{"member_id": "M_OK", "risk_tier": "4 top 5%"}])
        # Ordinary negative rows (present null/blank/space) stay in unclassified.
        self.assertEqual(
            got["unclassified"],
            [
                {"member_id": "M_NULL", "risk_tier": None},
                {"member_id": "M_BLANK", "risk_tier": ""},
                {"member_id": "M_SPACE", "risk_tier": "   "},
            ],
        )
        # Held rows (non-text, upstream Held, missing risk_tier column) stay in holds with exact reasons.
        self.assertEqual(
            got["holds"],
            [
                {"row": {"member_id": "M_INT", "risk_tier": 4}, "reason": dl.Held("4 is not text", "cannot judge")},
                {"row": {"member_id": "M_BOOL", "risk_tier": True}, "reason": dl.Held("True is not text", "cannot judge")},
                {"row": {"member_id": "M_HELD", "risk_tier": h}, "reason": h},
                {"row": {"member_id": "M_MISS"}, "reason": dl.Held("missing column risk_tier", "missing")},
            ],
        )

    def test_healthcare_holds_and_rejected_kept_separate(self):
        T = dl.Language(packs=["healthcare"])
        sc = "healthcare/gearwell/stays"
        h = dl.Held("corrupt kind", "cannot judge")
        stays = [
            {"id": 1, "clm_type_cd": 60},
            {"id": 2, "clm_type_cd": True},
            {"id": 3, "clm_type_cd": h},
            {"id": 4, "clm_type_cd": "60"},
            {"id": 5, "clm_type_cd": "20"},
            {"id": 6},
            {"id": 7, "clm_type_cd": None},
            {"id": 8, "clm_type_cd": ""},
        ]
        got = _run_py3(T, "checked hospital stays", sc, "stays", stays)
        self.assertEqual(got["kept"], [{"id": 4, "clm_type_cd": "60"}])
        self.assertEqual(
            got["rejected"],
            [
                {"stay": {"id": 6}, "reason": "missing clm_type_cd"},
                {"stay": {"id": 7, "clm_type_cd": None}, "reason": "missing clm_type_cd"},
                {"stay": {"id": 8, "clm_type_cd": ""}, "reason": "missing clm_type_cd"},
            ],
        )
        self.assertEqual(
            got["holds"],
            [
                {"row": {"id": 1, "clm_type_cd": 60}, "reason": dl.Held("60 is not text", "cannot judge")},
                {"row": {"id": 2, "clm_type_cd": True}, "reason": dl.Held("True is not text", "cannot judge")},
                {"row": {"id": 3, "clm_type_cd": h}, "reason": h},
            ],
        )

    def test_bi_checked_score_order_holds_and_absent_kept_separate(self):
        T = dl.Language(packs=["bi"])
        sc = "business/reporting"
        rows = [
            {"wins": 2, "points": 1},
            {"wins": 3, "points": 0},
            {"wins": 4, "points": None},
            {"wins": 5},
            {"points": 2},
        ]
        got = _run_py3(T, "checked score order", sc, "rows", rows)
        self.assertEqual(
            got,
            {
                "ordered": [
                    {"wins": 3, "points": 0},
                    {"wins": 2, "points": 1},
                    {"wins": 4, "points": None},
                ],
                "absent": [{"wins": 5}, {"points": 2}],
                "holds": [],
            },
        )
        self.assertIs(_run_py3(T, "has score fields", sc, "line", {"wins": 2, "points": 1}), True)
        self.assertIs(_run_py3(T, "has score fields", sc, "line", {"wins": 4, "points": None}), True)
        self.assertIs(_run_py3(T, "has score fields", sc, "line", {"wins": 0, "points": 0}), True)
        self.assertIs(_run_py3(T, "has score fields", sc, "line", {"wins": float("nan"), "points": 9}), True)
        self.assertIs(_run_py3(T, "has score fields", sc, "line", {"wins": 5}), False)
        self.assertIs(_run_py3(T, "has score fields", sc, "line", {"points": 2}), False)

        # Present `wins` or `points` containing Held lands in `holds` with exact row + reason,
        # while present null stays in `ordered` as an explicit control.
        h_wins = dl.Held("source unavailable", "missing")
        h_pts = dl.Held("corrupt points", "cannot judge")
        held_rows = [
            {"wins": 4, "points": None},
            {"wins": h_wins, "points": 9},
            {"wins": 9, "points": h_pts},
            {"wins": h_wins, "points": h_pts},
            {"wins": 5},
        ]
        got_hv = _run_py3(T, "checked score order", sc, "rows", held_rows)
        self.assertEqual(got_hv["ordered"], [{"wins": 4, "points": None}])
        self.assertEqual(got_hv["absent"], [{"wins": 5}])
        self.assertEqual(len(got_hv["holds"]), 3)
        self.assertEqual(got_hv["holds"][0], {"row": {"wins": h_wins, "points": 9}, "reason": h_wins})
        self.assertEqual(got_hv["holds"][1], {"row": {"wins": 9, "points": h_pts}, "reason": h_pts})
        self.assertEqual(got_hv["holds"][2]["row"], {"wins": h_wins, "points": h_pts})
        self.assertEqual(got_hv["holds"][2]["reason"], dl.Held.join([h_wins, h_pts]))
        self.assertEqual(_run_py3(T, "has score fields", sc, "line", {"wins": h_wins, "points": 9}), h_wins)
        self.assertEqual(_run_py3(T, "has score fields", sc, "line", {"wins": 9, "points": h_pts}), h_pts)

        # When the predicate holds with "corrupt row", the original row AND exact reason land in `holds`,
        # never disappearing into `absent` or `ordered`.
        T_held = dl.Language(packs=["bi"])
        T_held.steps[("has score fields", sc)] = [
            {"program": "has score fields", "scope": sc, "step": "1", "name": "answer",
             "word": "held when", "args": '1|1|"corrupt row"'},
        ]
        probe = {"wins": 9, "points": 9}
        got_held = _run_py3(T_held, "checked score order", sc, "rows", [probe])
        self.assertEqual(
            got_held,
            {
                "ordered": [],
                "absent": [],
                "holds": [{"row": probe, "reason": dl.Held("corrupt row")}],
            },
        )

    def test_studio_suite_checked_actions_preserve_holds_with_reasons(self):
        T = dl.Language(packs=["studio-suite"])
        T.context["studio/suite", "picked field"]["value"] = "x"
        T.context["studio/suite", "picked value"].update(kind="number", value="1")
        h = dl.Held("source", "missing")
        rows = [
            {"id": 0, "x": 1},
            {"id": 1, "x": True},
            {"id": 2, "x": 0},
            {"id": 3},
            {"id": 4, "x": h},
        ]
        keep_got = _run_py3(T, "checked keep only", "studio/suite/answers", "rows", rows)
        self.assertEqual(keep_got["kept"], [{"id": 0, "x": 1}])
        self.assertEqual(keep_got["unresolved"], [{"id": 3}])
        self.assertEqual([e["row"] for e in keep_got["holds"]], [{"id": 1, "x": True}, {"id": 4, "x": h}])
        self.assertIn("yes/no flag", keep_got["holds"][0]["reason"].note)
        self.assertEqual(keep_got["holds"][1]["reason"], h)

        leave_got = _run_py3(T, "checked leave out", "studio/suite/answers", "rows", rows)
        self.assertEqual(leave_got["kept"], [{"id": 2, "x": 0}])
        self.assertEqual(leave_got["unresolved"], [{"id": 3}])
        self.assertEqual(leave_got["holds"], keep_got["holds"])

    def test_positive_predicates_and_missing_column_four_engine_sqlite_parity(self):
        # 1. population-health: is classified year & is unclassified year
        T_ph = dl.Language(packs=["population-health"])
        sc_ph = "healthcare/population health"
        ph_rows = [
            {"id": 1, "risk_tier": "4 top 5%"},
            {"id": 2, "risk_tier": "1 low"},
            {"id": 3, "risk_tier": None},
            {"id": 4, "risk_tier": ""},
            {"id": 5, "risk_tier": "   "},
            {"id": 6, "risk_tier": 4},
        ]
        for pred in ("is classified year", "is unclassified year"):
            sql_ph = _run_sql_pred(T_ph, pred, sc_ph, ["id", "risk_tier"], ph_rows)
            for row, (val, reason) in zip(ph_rows, sql_ph):
                py_val = _run_py3(T_ph, pred, sc_ph, "year", row)
                if isinstance(py_val, dl.Held):
                    self.assertIsNone(val, (pred, row))
                    self.assertEqual(reason, py_val.note, (pred, row))
                else:
                    self.assertIsNone(reason, (pred, row))
                    self.assertEqual(bool(val), py_val, (pred, row))
            # Missing risk_tier column: Held "missing column risk_tier" across all 4 engines, never an error.
            sql_miss = _run_sql_pred(T_ph, pred, sc_ph, ["id"], [{"id": 9}])
            self.assertEqual(sql_miss, [(None, "missing column risk_tier")], pred)
            py_miss = _run_py3(T_ph, pred, sc_ph, "year", {"id": 9})
            self.assertEqual(py_miss, dl.Held("missing column risk_tier", "missing"), pred)

        # 2. healthcare: has stay kind
        T_hc = dl.Language(packs=["healthcare"])
        sc_hc = "healthcare/gearwell/stays"
        hc_rows = [
            {"id": 1, "clm_type_cd": "60"},
            {"id": 2, "clm_type_cd": "20"},
            {"id": 3, "clm_type_cd": None},
            {"id": 4, "clm_type_cd": ""},
            {"id": 5, "clm_type_cd": "  "},
            {"id": 6, "clm_type_cd": 60},
        ]
        sql_hc = _run_sql_pred(T_hc, "has stay kind", sc_hc, ["id", "clm_type_cd"], hc_rows)
        for row, (val, reason) in zip(hc_rows, sql_hc):
            py_val = _run_py3(T_hc, "has stay kind", sc_hc, "stay", row)
            if isinstance(py_val, dl.Held):
                self.assertIsNone(val, row)
                self.assertEqual(reason, py_val.note, row)
            else:
                self.assertIsNone(reason, row)
                self.assertEqual(bool(val), py_val, row)
        sql_hc_miss = _run_sql_pred(T_hc, "has stay kind", sc_hc, ["id"], [{"id": 9}])
        self.assertEqual(sql_hc_miss, [(0, None)])
        self.assertIs(_run_py3(T_hc, "has stay kind", sc_hc, "stay", {"id": 9}), False)

        # 3. bi: has score fields
        T_bi = dl.Language(packs=["bi"])
        sc_bi = "business/reporting"
        sql_bi_both = _run_sql_pred(
            T_bi, "has score fields", sc_bi, ["wins", "points"],
            [{"wins": 2, "points": 1}, {"wins": 4, "points": None}],
        )
        self.assertEqual(sql_bi_both, [(1, None), (1, None)])
        sql_bi_miss = _run_sql_pred(
            T_bi, "has score fields", sc_bi, ["wins"],
            [{"wins": 5}],
        )
        self.assertEqual(sql_bi_miss, [(0, None)])

    def test_hfrs_and_order_comparisons_hold_null_and_mismatched_types_four_engines(self):
        T = dl.Language(packs=["population-health"])
        prog, sc = _add_hfrs_program(T)
        self.assertEqual(dl.round_trip(T, prog, sc), [])

        cases = [
            ({"hfrs": 0}, "low"),
            ({"hfrs": 4.9}, "low"),
            ({"hfrs": 5}, "intermediate"),
            ({"hfrs": 15}, "intermediate"),
            ({"hfrs": 15.1}, "high"),
            ({"hfrs": 20}, "high"),
            ({"hfrs": -0.1}, ("held", "negative hfrs score")),
            ({"hfrs": -1}, ("held", "negative hfrs score")),
            ({"hfrs": None}, ("held", "nothing on one side of")),
            ({"hfrs": ""}, ("held", "cannot compare")),
            ({"hfrs": "N/A"}, ("held", "cannot compare")),
        ]
        sql_rows = _run_sql_pred(T, prog, sc, ["hfrs"], [r for r, _ in cases])
        for (row, want), (sval, sreason) in zip(cases, sql_rows):
            py_val = _run_py3(T, prog, sc, "year", row)
            if isinstance(want, tuple):
                self.assertIsInstance(py_val, dl.Held, row)
                self.assertIn(want[1], py_val.note, row)
                self.assertIsNone(sval, (row, sval, sreason))
                self.assertIsNotNone(sreason, (row, sval, sreason))
                self.assertIn(want[1], sreason, (row, sreason))
            else:
                self.assertEqual(py_val, want, row)
                self.assertEqual((sval, sreason), (want, None), row)

        # Pin HFRS on NaN (float, Decimal NaN, Decimal sNaN): Python holds with 'not a number'
        # (cloud/570 ruling 4, never misclassified as 'low'); run_sql_rows refuses NaN before
        # SQLite binding (SQLTableError); direct sqlite3 INSERT coerces float NaN to NULL
        # (SQLite has no NaN storage class), so raw SQL holds with 'nothing on one side of less than'.
        for nan_val in (float("nan"), Decimal("NaN"), Decimal("sNaN")):
            py_nan = _run_py3(T, prog, sc, "year", {"hfrs": nan_val})
            self.assertEqual(py_nan, dl.Held("not a number", "cannot judge"), nan_val)
            with self.assertRaisesRegex(cp.SQLTableError, "hfrs"):
                cp.run_sql_rows(T, prog, sc, [{"hfrs": nan_val}], data="sandbox")
        sql_nan = _run_sql_pred(T, prog, sc, ["hfrs"], [{"hfrs": float("nan")}])
        self.assertEqual(sql_nan, [(None, "nothing on one side of less than")])

        # Sweep all 8 order comparison/pick words across all 4 engines on NULL and mismatched types.
        T2 = dl.Language()
        sc2 = "tables"
        order_words = [
            "less than", "more than", "at least", "is before",
            "smaller of", "larger of", "earlier of", "later of",
        ]
        probe_rows = [
            {"a": None, "b": 15},
            {"a": 15, "b": None},
            {"a": "", "b": 15},
            {"a": "N/A", "b": 15},
            {"a": 15, "b": "N/A"},
            {"a": b"1", "b": "1"},
            {"a": 5, "b": 15},
            {"a": 15.5, "b": 15},
            {"a": "2024-01-01", "b": "2024-01-02"},
        ]
        for w in order_words:
            pname = "order_" + w.replace(" ", "_")
            T2.programs[(pname, sc2)] = {
                "program": pname, "scope": sc2, "takes": "row", "gives": "answer",
                "says": pname + " of {1}", "about": "Test order word", "source": "B35",
                "approval": "proposed", "origin": "inferred", "approved_by": "",
            }
            T2.steps[(pname, sc2)] = [
                {"program": pname, "scope": sc2, "step": "1", "name": "a", "word": "field", "args": 'row|"a"'},
                {"program": pname, "scope": sc2, "step": "2", "name": "b", "word": "field", "args": 'row|"b"'},
                {"program": pname, "scope": sc2, "step": "3", "name": "answer", "word": w, "args": "a|b"},
            ]
            sql_out = _run_sql_pred(T2, pname, sc2, ["a", "b"], probe_rows)
            for row, (sval, sreason) in zip(probe_rows, sql_out):
                py_val = _run_py3(T2, pname, sc2, "row", row)
                if isinstance(py_val, dl.Held):
                    self.assertIsNone(sval, (w, row, sval, sreason))
                    self.assertEqual(sreason, py_val.note, (w, row, sreason, py_val))
                else:
                    self.assertIsNone(sreason, (w, row, sreason))
                    if isinstance(py_val, bool):
                        self.assertEqual(bool(sval), py_val, (w, row))
                    else:
                        self.assertEqual(sval, py_val, (w, row))

    def test_order_words_nan_and_held_vs_null_both_orientations(self):
        """All 8 order words:
        1) hold float NaN, Decimal('NaN'), Decimal('sNaN') symmetrically in both operand orders across
           all 3 Python paths (and SQLite holds float NaN via NULL binding, never returning a value),
        2) preserve an upstream Held on either side over a plain None on the other side across all
           4 engines (retaining left priority among two upstream Holds),
        3) preserve upstream Held over NaN in both orders, and keep +/-inf numeric ordering as control."""
        order_words = [
            "less than", "more than", "at least", "is before",
            "smaller of", "larger of", "earlier of", "later of",
        ]
        T = dl.Language()
        sc = "tables"
        h_src = dl.Held("source withheld", "missing")
        h_left = dl.Held("left hold", "missing")
        h_right = dl.Held("right hold", "cannot judge")

        for w in order_words:
            # Plain two-field program
            pname = "ord_nan_" + w.replace(" ", "_")
            T.programs[(pname, sc)] = {
                "program": pname, "scope": sc, "takes": "row", "gives": "answer",
                "says": pname + " of {1}", "about": "Order NaN/Held probe", "source": "B35",
                "approval": "proposed", "origin": "inferred", "approved_by": "",
            }
            T.steps[(pname, sc)] = [
                {"program": pname, "scope": sc, "step": "1", "name": "x", "word": "field", "args": 'row|"x"'},
                {"program": pname, "scope": sc, "step": "2", "name": "y", "word": "field", "args": 'row|"y"'},
                {"program": pname, "scope": sc, "step": "3", "name": "answer", "word": w, "args": "x|y"},
            ]
            want_nan = dl.Held("not a number", "cannot judge")
            for nan_v in (float("nan"), Decimal("NaN"), Decimal("sNaN")):
                for pair in ((nan_v, 2), (2, nan_v), (nan_v, nan_v)):
                    got = _run_py3(T, pname, sc, "row", {"x": pair[0], "y": pair[1]})
                    self.assertEqual(got, want_nan, (w, pair))
                # Safe Python-to-SQLite bridge refuses NaN before SQLite can erase it to NULL.
                with self.assertRaisesRegex(cp.SQLTableError, "x"):
                    cp.run_sql_rows(T, pname, sc, [{"x": nan_v, "y": 2}], data="sandbox")
                with self.assertRaisesRegex(cp.SQLTableError, "y"):
                    cp.run_sql_rows(T, pname, sc, [{"x": 2, "y": nan_v}], data="sandbox")
                # Upstream Held wins over NaN in both orders.
                for pair in ((h_src, nan_v), (nan_v, h_src)):
                    got = _run_py3(T, pname, sc, "row", {"x": pair[0], "y": pair[1]})
                    self.assertEqual(got, h_src, (w, pair))
            # Direct sqlite3 INSERT coerces float NaN to SQL NULL (SQLite has no NaN storage class),
            # so raw SQLite holds with 'nothing on one side of <w>' (hold-decision match, different reason).
            sql_nan = _run_sql_pred(T, pname, sc, ["x", "y"], [{"x": float("nan"), "y": 2}, {"x": 2, "y": float("nan")}])
            self.assertEqual(sql_nan, [(None, f"nothing on one side of {w}"), (None, f"nothing on one side of {w}")], w)

            # Infinity keeps normal numeric ordering (control).
            inf_rows = [{"x": float("inf"), "y": 2}, {"x": 2, "y": float("inf")}]
            for row in inf_rows:
                got = _run_py3(T, pname, sc, "row", row)
                self.assertNotIsInstance(got, dl.Held, (w, row))

            # Left-held, right-held, and both-held programs across all 4 engines (both None/2 orientations).
            for mode in ("left held", "right held", "both held"):
                mname = f"ord_{mode.replace(' ', '_')}_{w.replace(' ', '_')}"
                T.programs[(mname, sc)] = {
                    "program": mname, "scope": sc, "takes": "row", "gives": "answer",
                    "says": mname + " of {1}", "about": "Order Held priority probe", "source": "B35",
                    "approval": "proposed", "origin": "inferred", "approved_by": "",
                }
                steps = [
                    {"program": mname, "scope": sc, "step": "1", "name": "x", "word": "field", "args": 'row|"x"'},
                    {"program": mname, "scope": sc, "step": "2", "name": "y", "word": "field", "args": 'row|"y"'},
                    {"program": mname, "scope": sc, "step": "3", "name": "answer", "word": w, "args": "x|y"},
                ]
                if mode == "left held":
                    steps[0].update(word="unsure as", args='"missing"|"source withheld"')
                    want_h = h_src
                elif mode == "right held":
                    steps[1].update(word="unsure as", args='"missing"|"source withheld"')
                    want_h = h_src
                else:
                    steps[0].update(word="unsure as", args='"missing"|"left hold"')
                    steps[1].update(word="unsure as", args='"cannot judge"|"right hold"')
                    want_h = h_left
                T.steps[(mname, sc)] = steps
                pair_rows = [{"x": None, "y": 2}, {"x": 2, "y": None}]
                sql_out = _run_sql_pred(T, mname, sc, ["x", "y"], pair_rows)
                for row, (sval, sreason) in zip(pair_rows, sql_out):
                    py_val = _run_py3(T, mname, sc, "row", row)
                    self.assertEqual(py_val, want_h, (w, mode, row))
                    self.assertEqual((sval, sreason), (None, want_h.note), (w, mode, row))
            # Direct Python Held objects with None in both orders + two Holds left priority.
            for pair, want in [
                ((None, h_src), h_src),
                ((h_src, None), h_src),
                ((h_left, h_right), h_left),
            ]:
                got = _run_py3(T, pname, sc, "row", {"x": pair[0], "y": pair[1]})
                self.assertEqual(got, want, (w, pair))

    def test_old_negative_predicates_preserved_and_missing_column_held(self):
        T_ph = dl.Language(packs=["population-health"])
        self.assertEqual(
            dl.run(T_ph, "is unclassified year", "healthcare/population health", {"year": {"id": 1}}, data="sandbox"),
            dl.Held("missing column risk_tier", "missing"),
        )
        self.assertIs(
            dl.run(T_ph, "is unclassified year", "healthcare/population health", {"year": {"risk_tier": ""}}, data="sandbox"),
            True,
        )
        self.assertIs(
            dl.run(T_ph, "is unclassified year", "healthcare/population health", {"year": {"risk_tier": "4 top 5%"}}, data="sandbox"),
            False,
        )
        T_hc = dl.Language(packs=["healthcare"])
        self.assertIs(
            dl.run(T_hc, "missing stay kind", "healthcare/gearwell/stays", {"stay": {"id": 1}}),
            True,
        )
        self.assertIs(
            dl.run(T_hc, "missing stay kind", "healthcare/gearwell/stays", {"stay": {"clm_type_cd": "60"}}),
            False,
        )
        T_bi = dl.Language(packs=["bi"])
        self.assertIs(
            dl.run(T_bi, "missing score field", "business/reporting", {"line": {"wins": 5}}),
            True,
        )
        self.assertIs(
            dl.run(T_bi, "missing score field", "business/reporting", {"line": {"wins": 2, "points": 1}}),
            False,
        )

    def test_r8_gate_holds_proposed_programs_on_approved_and_unstated(self):
        cases = [
            ("population-health", "is unclassified year", "healthcare/population health", {"year": {"risk_tier": "4 top 5%"}}),
            ("population-health", "is classified year", "healthcare/population health", {"year": {"risk_tier": "4 top 5%"}}),
            ("population-health", "checked high risk members", "healthcare/population health", {"years": [{"risk_tier": "4 top 5%"}]}),
            ("healthcare", "has stay kind", "healthcare/gearwell/stays", {"stay": {"clm_type_cd": "60"}}),
            ("healthcare", "checked hospital stays", "healthcare/gearwell/stays", {"stays": [{"clm_type_cd": "60"}]}),
            ("bi", "has score fields", "business/reporting", {"line": {"wins": 2, "points": 1}}),
            ("bi", "checked score order", "business/reporting", {"rows": [{"wins": 2, "points": 1}]}),
            ("studio-suite", "checked keep only", "studio/suite/answers", {"rows": [{"town": "A"}]}),
            ("studio-suite", "checked leave out", "studio/suite/answers", {"rows": [{"town": "A"}]}),
        ]
        for pack, prog, scope, inputs in cases:
            T = dl.Language(packs=[pack])
            row = T.program(prog, scope)
            self.assertEqual(row["approval"], "proposed", (pack, prog))
            self.assertEqual(row["origin"], "inferred", (pack, prog))
            self.assertEqual(row["approved_by"], "", (pack, prog))
            for data_state in ("approved", "unstated"):
                got = dl.run(T, prog, scope, inputs, data=data_state)
                self.assertIsInstance(got, dl.Waits, (pack, prog, data_state))
            for data_state in ("sandbox", "proposed"):
                got = dl.run(T, prog, scope, inputs, data=data_state)
                self.assertNotIsInstance(got, dl.Waits, (pack, prog, data_state))

    def test_guard_all_pack_set_aside_programs_separate_rest_and_holds(self):
        """Pack-wide guard: every `set aside` step in every pack program (outside the explicit
        unchecked allowlist) must:
        1) ask a positive predicate (never return True on an empty row `{}`),
        2) extract `split["set aside"]`, `split["rest"]`, AND `split["holds"]` and expose them
           (either as top-level `gives` outputs or as keys added into a single dict output via `with`),
        3) route an ordinary negative (`False`) probe ONLY to its rest-side output (never `holds` or positive),
        4) route a Held predicate probe ONLY to its holds output with exact row and exact Held reason
           (never to rest-side or positive outputs),
        5) preserve whole-list Held inputs across all 3 Python paths without raising TypeError."""
        seen = []
        for pk in sorted(os.listdir(dl.PACKS)):
            steps_path = os.path.join(dl.PACKS, pk, "steps.csv")
            if not os.path.exists(steps_path):
                continue
            with open(steps_path, newline="", encoding="utf-8") as f:
                all_steps = list(csv.DictReader(f))
            by_prog = {}
            for s in all_steps:
                by_prog.setdefault((s["program"], s["scope"]), []).append(s)

            for (prog, scope), psteps in sorted(by_prog.items()):
                sa_steps = [s for s in psteps if s["word"] == "set aside"]
                if not sa_steps:
                    continue
                key = (pk, prog, scope)
                seen.append(key)
                if key in UNCHECKED_SET_ASIDE_ALLOWLIST:
                    continue

                T = dl.Language(packs=[pk])
                p_row = T.program(prog, scope)
                takes = p_row["takes"].split("|")
                gives = p_row["gives"].split("|")
                step_by_name = {s["name"]: s for s in psteps}

                def _trace_inputs(var_name):
                    found, stack, visited = set(), [var_name], set()
                    while stack:
                        cur = stack.pop()
                        if cur in visited:
                            continue
                        visited.add(cur)
                        if cur in takes:
                            found.add(cur)
                        elif cur in step_by_name:
                            stack.extend(_parse_pipe(step_by_name[cur]["args"]))
                    return sorted(found)

                # For single-dict `gives == ["answer"]` programs built with `with`, map output dict keys to source vars.
                dict_fields = {}
                if len(gives) == 1:
                    cur = gives[0]
                    while cur in step_by_name and step_by_name[cur]["word"] == "with":
                        wargs = _parse_pipe(step_by_name[cur]["args"])
                        self.assertEqual(len(wargs), 3, f"{key}: with step {cur!r} expects 3 args")
                        dict_fields[_unquote(wargs[1])] = wargs[2]
                        cur = wargs[0]

                for sa in sa_steps:
                    split_var = sa["name"]
                    args = _parse_pipe(sa["args"])
                    self.assertEqual(len(args), 2, f"{key}/{split_var}: set aside expects 2 args")
                    src_var, pred_prog = args
                    sa_inputs = _trace_inputs(src_var)
                    self.assertEqual(len(sa_inputs), 1, f"{key}/{split_var}: expected 1 feeding input, got {sa_inputs}")
                    sa_input = sa_inputs[0]

                    set_aside_vars, rest_vars, holds_vars = set(), set(), set()
                    for s in psteps:
                        if s["word"] == "field":
                            fargs = _parse_pipe(s["args"])
                            if len(fargs) == 2 and fargs[0] == split_var:
                                pile = _unquote(fargs[1])
                                if pile == "set aside":
                                    set_aside_vars.add(s["name"])
                                elif pile == "rest":
                                    rest_vars.add(s["name"])
                                elif pile == "holds":
                                    holds_vars.add(s["name"])
                    self.assertTrue(set_aside_vars, f"{key}/{split_var}: must extract split['set aside'] for ready/usable rows")
                    self.assertTrue(rest_vars, f"{key}/{split_var}: must extract split['rest'] for ordinary negative rows")
                    self.assertTrue(holds_vars, f"{key}/{split_var}: must extract split['holds'] for Held predicate rows")

                    # Behavioral check 1 (positive polarity): on `{}`, predicate must NOT return True.
                    pred_row = T.program(pred_prog, scope)
                    self.assertIsNotNone(pred_row, f"{key}/{split_var}: predicate {pred_prog!r} not found")
                    pred_takes = pred_row["takes"].split("|")
                    self.assertEqual(len(pred_takes), 1, f"{key}/{split_var}: predicate {pred_prog!r} takes 1 row")
                    empty_pred = dl.run(T, pred_prog, scope, {pred_takes[0]: {}}, data="sandbox")
                    self.assertIsNot(empty_pred, True, f"{key}/{split_var}: predicate {pred_prog!r} returned True on {{}}")
                    pred_key = (pred_row["program"], pred_row["scope"])

                    rest_outputs = set(rest_vars)
                    holds_outputs = set(holds_vars)
                    for s in psteps:
                        if s["word"] == "with":
                            continue
                        sargs = _parse_pipe(s["args"])
                        if any(v in rest_outputs for v in sargs):
                            rest_outputs.add(s["name"])
                        if any(v in holds_outputs for v in sargs):
                            holds_outputs.add(s["name"])

                    if len(gives) > 1:
                        self.assertIn("holds", gives, f"{key}/{split_var}: multi-output set aside program must expose 'holds' in gives")
                        rest_keys = [g for g in gives if g in rest_outputs]
                        holds_keys = [g for g in gives if g in holds_outputs]
                        pos_keys = [g for g in gives if g not in rest_outputs and g not in holds_outputs]
                    else:
                        rest_keys = [k for k, v in dict_fields.items() if v in rest_outputs]
                        holds_keys = [k for k, v in dict_fields.items() if v in holds_outputs]
                        pos_keys = None  # non-rest, non-holds keys checked dynamically from returned dict

                    self.assertTrue(rest_keys, f"{key}/{split_var}: no output carries split['rest']")
                    self.assertTrue(holds_keys, f"{key}/{split_var}: no output carries split['holds']")
                    if pos_keys is not None:
                        self.assertTrue(pos_keys, f"{key}/{split_var}: no output carries split['set aside']")

                    # Behavioral check 2 (ordinary negative -> rest ONLY, holds empty, positive empty).
                    T_false = dl.Language(packs=[pk])
                    T_false.steps[pred_key] = [
                        {"program": pred_row["program"], "scope": pred_row["scope"], "step": "1",
                         "name": "answer", "word": "is", "args": "1|0"},
                    ]
                    neg_row = {"_guard_probe": "ordinary_false", "entry": "guard_probe"}
                    false_inputs = {t: ([neg_row] if t == sa_input else []) for t in takes}
                    res_false = dl.run(T_false, prog, scope, false_inputs, data="sandbox")
                    for rk in rest_keys:
                        self.assertEqual(len(res_false[rk]), 1, f"{key}/{split_var}: False probe missed rest output {rk!r}: {res_false!r}")
                    for hk in holds_keys:
                        self.assertEqual(res_false[hk], [], f"{key}/{split_var}: False probe leaked into holds {hk!r}: {res_false!r}")
                    check_pos = pos_keys if pos_keys is not None else [
                        k for k in res_false if k not in rest_keys and k not in holds_keys
                    ]
                    for pk_ in check_pos:
                        self.assertFalse(res_false[pk_], f"{key}/{split_var}: False probe leaked into positive {pk_!r}: {res_false!r}")

                    # Behavioral check 3 (Held predicate -> holds ONLY with exact row + reason, rest/pos empty).
                    T_held = dl.Language(packs=[pk])
                    T_held.steps[pred_key] = [
                        {"program": pred_row["program"], "scope": pred_row["scope"], "step": "1",
                         "name": "answer", "word": "held when", "args": '1|1|"guard probe held"'},
                    ]
                    held_row = {"_guard_probe": "sentinel", "entry": "guard_probe"}
                    held_inputs = {t: ([held_row] if t == sa_input else []) for t in takes}
                    res_held = dl.run(T_held, prog, scope, held_inputs, data="sandbox")
                    for hk in holds_keys:
                        self.assertEqual(
                            res_held[hk],
                            [{"row": held_row, "reason": dl.Held("guard probe held")}],
                            f"{key}/{split_var}: Held probe did not preserve row+reason in {hk!r}: {res_held!r}",
                        )
                    for rk in rest_keys:
                        self.assertEqual(res_held[rk], [], f"{key}/{split_var}: Held probe leaked into rest {rk!r}: {res_held!r}")
                    for pk_ in check_pos:
                        self.assertFalse(res_held[pk_], f"{key}/{split_var}: Held probe leaked into positive {pk_!r}: {res_held!r}")

                    # Behavioral check 4 (whole-list Held input across all 3 Python paths):
                    # Passing Held for this step's input must never raise TypeError and must preserve
                    # the exact Held note and kind on this step's rest and holds outputs.
                    h_list = dl.Held("source unavailable", "missing")
                    one_held_inputs = {t: (h_list if t == sa_input else []) for t in takes}
                    res_one = _run_py3_inputs(T, prog, scope, one_held_inputs)
                    self.assertIsInstance(res_one, dict, f"{key}/{split_var}: expected output dict on Held list: {res_one!r}")
                    for out_k in rest_keys + holds_keys:
                        self.assertIsInstance(res_one[out_k], dl.Held, f"{key}/{split_var}: output {out_k!r} lost Held")
                        self.assertEqual(res_one[out_k].note, h_list.note, f"{key}/{split_var}: output {out_k!r} changed note")
                        self.assertEqual(res_one[out_k].kind, h_list.kind, f"{key}/{split_var}: output {out_k!r} changed kind")

                # When every input list is Held, every output key must preserve the exact original Held note and kind.
                h_all = dl.Held("source unavailable", "missing")
                res_all = _run_py3_inputs(T, prog, scope, {t: h_all for t in takes})
                self.assertIsInstance(res_all, dict, f"{key}: expected output dict on all-Held lists: {res_all!r}")
                if len(gives) > 1:
                    self.assertEqual(set(res_all.keys()), set(gives), f"{key}: output keys changed on Held list")
                for g, val in res_all.items():
                    self.assertIsInstance(val, dl.Held, f"{key}: output {g!r} lost Held on Held list")
                    self.assertEqual(val.note, h_all.note, f"{key}: output {g!r} changed note")
                    self.assertEqual(val.kind, h_all.kind, f"{key}: output {g!r} changed kind")

        self.assertEqual(
            set(seen),
            {
                ("bi", "checked score order", "business/reporting"),
                ("healthcare", "checked hospital stays", "healthcare/gearwell/stays"),
                ("judged-events", "desk audit", "games/judged events"),
                ("population-health", "checked high risk members", "healthcare/population health"),
                ("studio-suite", "checked keep only", "studio/suite/answers"),
                ("studio-suite", "checked leave out", "studio/suite/answers"),
                ("studio-suite", "leave out", "studio/suite/answers"),
            },
        )

    def test_judged_events_desk_audit_preserves_reviews_and_separates_holds(self):
        """PR 1302 desk audit preserves both review lists (including missing-entry, blank, non-text,
        and held-entry rows in original order) while routing Held rows to roster/marks holds across
        all 3 Python paths."""
        T = dl.Language(packs=["judged-events"])
        sc = "games/judged events"
        bad = [dict(entry=x) for x in (" ", None, False, 1, dl.Held("pending"))]
        missing = [dict(name="Rae"), {}]
        held_roster_row = dl.Held("corrupt roster row", "cannot judge")
        held_mark_row = dl.Held("corrupt mark row", "cannot judge")
        panel_b = [dict(entry="B", judge=j, mark=i) for i, j in enumerate("abcde")]
        roster = [dict(entry="B"), held_roster_row] + bad + missing
        marks = panel_b + [held_mark_row] + bad + missing + [dict(entry="X", judge="a")]
        res = _run_py3_inputs(T, "desk audit", sc, {"roster": roster, "rows": marks})
        self.assertEqual(res["scores"], {"B": 6})
        self.assertEqual(res["absent"], [])
        self.assertEqual(res["duplicates"], [])
        self.assertEqual(res["unexpected"], [])
        self.assertEqual(res["roster holds"], [{"row": held_roster_row, "reason": held_roster_row}])
        self.assertEqual(res["marks holds"], [{"row": held_mark_row, "reason": held_mark_row}])
        self.assertEqual(res["review roster"][:5], bad)
        self.assertEqual(res["review roster"][5]["entry"], dl.Held("missing entry Rae", "missing"))
        self.assertEqual(res["review roster"][6]["entry"], dl.Held("missing entry <name>", "missing"))
        self.assertEqual(res["review marks"][:5], bad)
        self.assertEqual(res["review marks"][5]["entry"], dl.Held("missing entry Rae", "missing"))
        self.assertEqual(res["review marks"][6]["entry"], dl.Held("missing entry <name>", "missing"))
        self.assertEqual(res["review marks"][7], dict(entry="X", judge="a"))

    def test_mutants_negative_predicates_and_held_to_rest_caught(self):
        """Mutant checks:
        1-3) restoring old negative predicates + split wiring fails the positive-polarity checks,
        4) a `set_aside` mutant that routes Held predicates to `rest` instead of `holds` is caught."""
        # Mutant 1: population-health reverted to `is unclassified year` on clean/ordinary negative vs missing
        T_ph = dl.Language(packs=["population-health"])
        sc_ph = "healthcare/population health"
        T_ph.steps[("checked high risk members", sc_ph)] = [
            {"program": "checked high risk members", "scope": sc_ph, "step": "1", "name": "split",
             "word": "set aside", "args": "years|is unclassified year"},
            {"program": "checked high risk members", "scope": sc_ph, "step": "2", "name": "unclassified",
             "word": "field", "args": 'split|"set aside"'},
            {"program": "checked high risk members", "scope": sc_ph, "step": "3", "name": "classified",
             "word": "field", "args": 'split|"rest"'},
            {"program": "checked high risk members", "scope": sc_ph, "step": "4", "name": "holds",
             "word": "field", "args": 'split|"holds"'},
            {"program": "checked high risk members", "scope": sc_ph, "step": "5", "name": "high risk",
             "word": "high risk members", "args": "classified"},
        ]
        # Negative predicate returns True on blank risk_tier -> fails empty-row positivity check.
        self.assertIs(
            dl.run(T_ph, "is unclassified year", sc_ph, {"year": {"risk_tier": ""}}, data="sandbox"),
            True,
        )

        # Mutant 2: healthcare reverted to `missing stay kind` -> returns True on empty row `{}` (fails guard).
        T_hc = dl.Language(packs=["healthcare"])
        self.assertIs(
            dl.run(T_hc, "missing stay kind", "healthcare/gearwell/stays", {"stay": {}}, data="sandbox"),
            True,
        )

        # Mutant 3: bi reverted to `missing score field` -> returns True on empty row `{}` (fails guard).
        T_bi = dl.Language(packs=["bi"])
        self.assertIs(
            dl.run(T_bi, "missing score field", "business/reporting", {"line": {}}, data="sandbox"),
            True,
        )

        # Mutant 4: `set_aside` routes Held predicate verdicts to `rest` instead of `holds` -> caught!
        orig_sa = dl.set_aside
        try:
            def mutant_set_aside(xs, test):
                out = {"set aside": [], "rest": [], "holds": []}
                for x in xs:
                    out["set aside" if test(x) is True else "rest"].append(x)
                return out

            dl.set_aside = mutant_set_aside
            T_m = dl.Language(packs=["bi"])
            sc_m = "business/reporting"
            T_m.steps[("has score fields", sc_m)] = [
                {"program": "has score fields", "scope": sc_m, "step": "1", "name": "answer",
                 "word": "held when", "args": '1|1|"corrupt row"'},
            ]
            res = dl.run(T_m, "checked score order", sc_m, {"rows": [{"wins": 9, "points": 9}]}, data="sandbox")
            self.assertEqual(res["holds"], [], "mutant must drop row from holds")
            self.assertEqual(res["absent"], [{"wins": 9, "points": 9}], "mutant must leak Held row to rest/absent")
        finally:
            dl.set_aside = orig_sa

        # Mutant 5: `_held2` without NaN guard misclassifies HFRS float('nan') as 'low'.
        def mutant_no_nan(f, what):
            def g(r, a, b):
                for x in (a, b):
                    if isinstance(x, dl.Held):
                        return x
                if a is None or b is None:
                    return dl.Held("nothing on one side of %s" % what, "missing")
                try:
                    return f(a, b)
                except TypeError:
                    return dl.Held("cannot compare mismatched types in %s" % what, "cannot judge")
            return g

        self.assertIs(mutant_no_nan(lambda a, b: a < b, "less than")(None, float("nan"), 0), False)
        self.assertIsInstance(dl.OPS["less_than"](None, float("nan"), 0), dl.Held)

        # Mutant 6: `_held2` checking None before Held loses right-hand Held reason.
        def mutant_none_first(f, what):
            def g(r, a, b):
                for x in (a, b):
                    if isinstance(x, dl.Held):
                        return x
                    if x is None:
                        return dl.Held("nothing on one side of %s" % what, "missing")
                return f(a, b)
            return g

        h_rhs = dl.Held("source withheld", "missing")
        self.assertEqual(
            mutant_none_first(lambda a, b: a < b, "less than")(None, None, h_rhs).note,
            "nothing on one side of less than",
        )
        self.assertEqual(dl.OPS["less_than"](None, None, h_rhs), h_rhs)


if __name__ == "__main__":
    unittest.main()
