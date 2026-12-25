"""B35 bounty b35-pair-slot-sql: SQLite SQL path for pair fits, pair slot, and common free slot.

Covers:
  - `is whole number` in SQL (matching Python `type(x) is int`, incl. Held -> False and bool expressions -> False)
  - multi-output subprogram calls (`overlap window`) and field reads in row & table SQL
  - `new row` / `with` / `held when` / `either` row construction and JSON serialization guards
  - `first of` / `last of` on row relations in `_TableSQL` (unlocking `common free slot` in one SQLite SELECT)
  - 64-bit integer extreme parity (`-2**63`, `-(2**63-1)`, `2**63-1`, wide `[-M, M]`, overflow, disjoint extremes)
"""

import csv
import hashlib
import itertools
import json
import os
from functools import lru_cache
import sqlite3
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import compile as cp
import derpish as dl

M = (1 << 63) - 1
MIN_I64 = -(1 << 63)
PAIR_COLS = ["first start", "first end", "second start", "second end", "duration"]


def _exec_standalone(T, program, scope):
    src = cp.to_python(T, program, scope)
    ns = {}
    exec(src, ns)
    return ns["answer"]


def _norm_py(v):
    if type(v).__name__ == "Held" and hasattr(v, "note") and hasattr(v, "kind"):
        return ("Held", v.note)
    if isinstance(v, bool):
        return ("bool", v)
    if isinstance(v, dict):
        return ("dict", {k: _norm_py(val) for k, val in v.items()})
    if isinstance(v, list):
        return ("list", [_norm_py(x) for x in v])
    return ("val", v)


def _json_exact_equal(a, b):
    if isinstance(a, bool) or isinstance(b, bool):
        return type(a) is type(b) and a == b
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(_json_exact_equal(a[k], b[k]) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_json_exact_equal(x, y) for x, y in zip(a, b))
    return type(a) is type(b) and a == b


@lru_cache(maxsize=8)
def _python_paths(T, program, scope):
    # The fixture program stays fixed across the input grid.
    return cp.load_python(T, program, scope), _exec_standalone(T, program, scope)


def _run_py3(T, program, scope, arg_name, value):
    interp = dl.run(T, program, scope, {arg_name: value})
    load, standalone_fn = _python_paths(T, program, scope)
    loaded, standalone = load(value), standalone_fn(value)
    assert _norm_py(interp) == _norm_py(loaded) == _norm_py(standalone), (
        f"3-way Python mismatch on {program} for {value!r}: "
        f"interp={interp!r}, loaded={loaded!r}, standalone={standalone!r}"
    )
    return interp


def _run_sql_rows(T, program, scope, cols, rows, *, ddl=None, order_col=None, schema=None, require_raw=True):
    con = sqlite3.connect(":memory:")
    try:
        table = "t_rows"
        if ddl is not None:
            con.execute(ddl)
        else:
            con.execute("CREATE TABLE %s(%s)" % (table, ", ".join('"%s"' % c for c in cols)))
        if rows:
            placeholders = ", ".join("?" for _ in cols)
            con.executemany(
                "INSERT INTO %s VALUES (%s)" % (table, placeholders),
                [[r.get(c) for c in cols] for r in rows],
            )
        return cp.run_sql_table(
            con, table, T, program, scope,
            require_raw=require_raw, order_col=order_col, schema=schema,
        )
    finally:
        con.close()


def _assert_sql_matches_py(py_val, sql_row, label=""):
    sval = sql_row[0]
    sreason = sql_row[1] if len(sql_row) > 1 else None
    if isinstance(py_val, dl.Held):
        assert sval is None, f"{label}: expected Held SQL NULL, got {sql_row!r} vs {py_val!r}"
        assert sreason == py_val.note, f"{label}: hold reason mismatch sql={sreason!r} vs py={py_val.note!r}"
    elif isinstance(py_val, bool):
        assert sreason is None, f"{label}: unexpected hold_reason {sreason!r} for {py_val!r}"
        assert sval == (1 if py_val else 0), f"{label}: bool mismatch sql={sval!r} vs py={py_val!r}"
    elif isinstance(py_val, dict):
        assert sreason is None, f"{label}: unexpected hold_reason {sreason!r} for {py_val!r}"
        assert isinstance(sval, str), f"{label}: expected JSON string, got {sval!r}"
        parsed = json.loads(sval)
        assert _json_exact_equal(parsed, py_val), f"{label}: JSON dict mismatch sql={parsed!r} vs py={py_val!r}"
    else:
        assert sreason is None, f"{label}: unexpected hold_reason {sreason!r} for {py_val!r}"
        assert sval == py_val, f"{label}: value mismatch sql={sval!r} vs py={py_val!r}"


class PairSlotSQLTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.T = dl.Language(packs=["booking"])
        cls.sc = "calendar/booking"

    def test_freeze_t1_t10_round_trip_and_bp1(self):
        words_path = os.path.join(HERE, "rows", "words.csv")
        with open(words_path, newline="", encoding="utf-8") as f:
            words = [r["word"] for r in csv.DictReader(f)]
        self.assertEqual(len(words), 132)
        bad = [(c, msg) for c, g, msg in dl.check(self.T) if not g]
        self.assertEqual(bad, [])
        for prog in ("overlap window", "pair start", "pair fits", "pair slot", "common free slot"):
            self.assertEqual(dl.round_trip(self.T, prog, self.sc), [], prog)
        # Preserve exact BP1 32-step doubling SQL size and SHA256
        t = dl.Language()
        k = ("chain", "tables")
        t.programs[k] = dict(program="chain", scope="tables", takes="row", gives="s32",
                             says="chain of {1}", about="test", source="test")
        t.steps[k] = [dict(program="chain", scope="tables", step="1", name="s0", word="field", args='row|"x"')] + [
            dict(program="chain", scope="tables", step=str(i + 1), name="s%d" % i,
                 word="plus", args="s%d|s%d" % (i - 1, i - 1))
            for i in range(1, 33)
        ]
        q = cp.to_sql(t, *k, "rows")
        self.assertEqual(len(q), 12028)
        self.assertEqual(
            hashlib.sha256(q.encode("utf-8")).hexdigest(),
            "3b102f4a0c5f9bb21d8523939200e44666215f2522818be5a6a3b29da168909b",
        )

    def test_pair_fits_and_pair_slot_grid_and_symmetry(self):
        self.assertEqual(cp.sql_kind(self.T, "pair fits", self.sc), "row")
        self.assertEqual(cp.sql_kind(self.T, "pair slot", self.sc), "row")
        pts = [540, 570, 600, 630]
        durs = [-1, 0, 1, 15, 30, 31, 60]
        rows = []
        for fs, fe, ss, se, d in itertools.product(pts, pts, pts, pts, durs):
            rows.append({
                "first start": fs, "first end": fe,
                "second start": ss, "second end": se,
                "duration": d,
            })
        self.assertEqual(len(rows), 1792)
        fits_sql = _run_sql_rows(self.T, "pair fits", self.sc, PAIR_COLS, rows)
        slot_sql = _run_sql_rows(self.T, "pair slot", self.sc, PAIR_COLS, rows)
        loaded_fits = cp.load_python(self.T, "pair fits", self.sc)
        loaded_slot = cp.load_python(self.T, "pair slot", self.sc)
        standalone_fits = _exec_standalone(self.T, "pair fits", self.sc)
        standalone_slot = _exec_standalone(self.T, "pair slot", self.sc)
        n_fit = 0
        for r, f_row, s_row in zip(rows, fits_sql, slot_sql):
            fp = dl.run(self.T, "pair fits", self.sc, {"pair": r})
            sp = dl.run(self.T, "pair slot", self.sc, {"pair": r})
            self.assertEqual(_norm_py(fp), _norm_py(loaded_fits(r)))
            self.assertEqual(_norm_py(fp), _norm_py(standalone_fits(r)))
            self.assertEqual(_norm_py(sp), _norm_py(loaded_slot(r)))
            self.assertEqual(_norm_py(sp), _norm_py(standalone_slot(r)))
            _assert_sql_matches_py(fp, f_row, f"pair fits {r}")
            _assert_sql_matches_py(sp, s_row, f"pair slot {r}")
            if fp is True:
                n_fit += 1
        self.assertGreater(n_fit, 0)
        # Calendar swap symmetry on canonical cases
        for r in [
            {"first start": 540, "first end": 600, "second start": 570, "second end": 630, "duration": 30},
            {"first start": 540, "first end": 600, "second start": 570, "second end": 630, "duration": 31},
            {"first start": -M, "first end": M, "second start": 0, "second end": 100, "duration": 100},
        ]:
            swapped = {
                "first start": r["second start"], "first end": r["second end"],
                "second start": r["first start"], "second end": r["first end"],
                "duration": r["duration"],
            }
            self.assertEqual(
                _run_sql_rows(self.T, "pair slot", self.sc, PAIR_COLS, [r]),
                _run_sql_rows(self.T, "pair slot", self.sc, PAIR_COLS, [swapped]),
            )

    def test_integer_extremes_and_malformed_types_4_engine(self):
        extreme_rows = [
            # Wide [-M, M] windows where end - start overflows 64-bit int but start + duration fits!
            {"first start": -M, "first end": M, "second start": -M, "second end": M, "duration": 10},
            {"first start": -M, "first end": M, "second start": -M, "second end": M, "duration": M},
            {"first start": -M, "first end": 0, "second start": -M, "second end": 0, "duration": M},
            {"first start": -M, "first end": -1, "second start": -M, "second end": -1, "duration": M},
            {"first start": 0, "first end": M, "second start": 0, "second end": M, "duration": M},
            {"first start": 1, "first end": M, "second start": 1, "second end": M, "duration": M},
            # Overflow at M + 1 must keep "no shared slot long enough"
            {"first start": M, "first end": M, "second start": M, "second end": M, "duration": 1},
            {"first start": M - 5, "first end": M, "second start": M - 5, "second end": M, "duration": 5},
            {"first start": M - 5, "first end": M, "second start": M - 5, "second end": M, "duration": 6},
            # Disjoint extremes where end - start underflows -2**63
            {"first start": M, "first end": M, "second start": -M, "second end": -M, "duration": 1},
            {"first start": -M, "first end": -M, "second start": M, "second end": M, "duration": 1},
            # Excluded INT64_MIN (-2**63) in each field
            {"first start": MIN_I64, "first end": 100, "second start": 0, "second end": 100, "duration": 10},
            {"first start": MIN_I64, "first end": MIN_I64, "second start": MIN_I64, "second end": MIN_I64, "duration": 1},
            {"first start": 0, "first end": 100, "second start": MIN_I64, "second end": 100, "duration": 10},
            {"first start": 0, "first end": 100, "second start": 0, "second end": MIN_I64, "duration": 10},
            {"first start": MIN_I64, "first end": 100, "second start": MIN_I64, "second end": MIN_I64, "duration": 10},
            {"first start": 0, "first end": 100, "second start": 0, "second end": 100, "duration": MIN_I64},
            {"first start": -M, "first end": -M + 10, "second start": -M, "second end": -M + 10, "duration": 10},
            {"first start": -M, "first end": -M + 10, "second start": -M, "second end": -M + 10, "duration": 11},
        ]
        # Malformed types across every one of the 5 fields
        base = {"first start": 540, "first end": 600, "second start": 570, "second end": 630, "duration": 30}
        bad_vals = [None, "0", "30", "abc", "", "   ", "1\x00a", 1.0, 1.5, float("inf"), float("-inf"), b"1", b""]
        for c in PAIR_COLS:
            for bv in bad_vals:
                r = dict(base)
                r[c] = bv
                extreme_rows.append(r)

        fits_sql = _run_sql_rows(self.T, "pair fits", self.sc, PAIR_COLS, extreme_rows)
        slot_sql = _run_sql_rows(self.T, "pair slot", self.sc, PAIR_COLS, extreme_rows)
        for idx, (r, f_row, s_row) in enumerate(zip(extreme_rows, fits_sql, slot_sql)):
            fp = _run_py3(self.T, "pair fits", self.sc, "pair", r)
            sp = _run_py3(self.T, "pair slot", self.sc, "pair", r)
            _assert_sql_matches_py(fp, f_row, f"extreme[{idx}] pair fits {r}")
            _assert_sql_matches_py(sp, s_row, f"extreme[{idx}] pair slot {r}")

        # Verify specific expected extreme outcomes
        self.assertEqual(json.loads(slot_sql[0][0]), {"start": -M, "end": -M + 10})
        self.assertEqual(json.loads(slot_sql[1][0]), {"start": -M, "end": 0})
        self.assertEqual(slot_sql[6], (None, "no shared slot long enough"))
        self.assertEqual(slot_sql[9], (None, "no shared slot long enough"))
        self.assertEqual(slot_sql[11], (None, "first start -9223372036854775808 is not a whole number"))
        self.assertEqual(slot_sql[12], (None, "first end -9223372036854775808 is not a whole number; "
                                               "first start -9223372036854775808 is not a whole number"))

        # Python 3-engine check for bool inputs (SQLite stores bool as integer)
        for c in PAIR_COLS:
            for bv in (True, False):
                r = dict(base)
                r[c] = bv
                self.assertIs(_run_py3(self.T, "pair fits", self.sc, "pair", r), False)
                self.assertEqual(
                    _run_py3(self.T, "pair slot", self.sc, "pair", r),
                    dl.Held("no shared slot long enough"),
                )

    def test_is_whole_number_held_and_bool_expressions(self):
        L = dl.Language()
        sc = "tables"
        # 1. is whole number on a Held step (whole number field / divided by / unsure as) -> False (never Held)
        L.programs[("whole of checked", sc)] = dict(
            program="whole of checked", scope=sc, takes="row", gives="answer",
            says="whole of checked of {1}", about="test", source="test",
        )
        L.steps[("whole of checked", sc)] = [
            dict(program="whole of checked", scope=sc, step="1", name="w", word="whole number field", args='row|"x"'),
            dict(program="whole of checked", scope=sc, step="2", name="answer", word="is whole number", args="w"),
        ]
        # 2. is whole number on a boolean expression (at least) -> False
        L.programs[("whole of bool", sc)] = dict(
            program="whole of bool", scope=sc, takes="row", gives="answer",
            says="whole of bool of {1}", about="test", source="test",
        )
        L.steps[("whole of bool", sc)] = [
            dict(program="whole of bool", scope=sc, step="1", name="x", word="field", args='row|"x"'),
            dict(program="whole of bool", scope=sc, step="2", name="flag", word="at least", args="x|0"),
            dict(program="whole of bool", scope=sc, step="3", name="answer", word="is whole number", args="flag"),
        ]
        # 3. is whole number on mixed either(flag, bool_expr, int_val) -> False when bool arm taken, True when int arm taken
        L.programs[("whole of mixed", sc)] = dict(
            program="whole of mixed", scope=sc, takes="row", gives="answer",
            says="whole of mixed of {1}", about="test", source="test",
        )
        L.steps[("whole of mixed", sc)] = [
            dict(program="whole of mixed", scope=sc, step="1", name="x", word="field", args='row|"x"'),
            dict(program="whole of mixed", scope=sc, step="2", name="flag", word="at least", args="x|0"),
            dict(program="whole of mixed", scope=sc, step="3", name="pick", word="either", args="flag|flag|5"),
            dict(program="whole of mixed", scope=sc, step="4", name="answer", word="is whole number", args="pick"),
        ]
        samples = [{"x": v} for v in (0, 1, -5, M, MIN_I64, 0.0, 1.0, 1.5, float("inf"), "1", "", b"1", None)]
        for prog in ("whole of checked", "whole of bool", "whole of mixed"):
            sql_out = _run_sql_rows(L, prog, sc, ["x"], samples)
            for r, srow in zip(samples, sql_out):
                if prog in ("whole of bool", "whole of mixed") and isinstance(r["x"], (str, bytes)):
                    continue  # Python raises TypeError comparing str/bytes >= 0
                py_val = _run_py3(L, prog, sc, "row", r)
                _assert_sql_matches_py(py_val, srow, f"{prog} {r}")

        # Shipped pack programs unlocked by `is whole number`: bi valid sample, paired sample size; booking has offer
        B = dl.Language(packs=["bi"])
        val_rows = [{"value": 10}, {"value": 0}, {"value": -5}, {"value": None}, {"value": "3"}, {"value": 1.5}]
        val_sql = _run_sql_rows(B, "valid sample", "business/reporting", ["value"], val_rows)
        for r, srow in zip(val_rows, val_sql):
            py_val = _run_py3(B, "valid sample", "business/reporting", "row", r)
            _assert_sql_matches_py(py_val, srow, f"bi valid sample {r}")

        bi_rows = [
            {"mean": 10, "n": 2},
            {"mean": 10, "n": 0},
            {"mean": None, "n": 2},
            {"mean": "3", "n": 2},
            {"mean": 10, "n": None},
            {"mean": 10, "n": -1},
        ]
        ps_sql = _run_sql_rows(B, "paired sample size", "business/reporting", ["mean", "n"], bi_rows)
        for r, srow in zip(bi_rows, ps_sql):
            py_val = _run_py3(B, "paired sample size", "business/reporting", "row", r)
            _assert_sql_matches_py(py_val, srow, f"bi paired sample size {r}")

        offer_rows = [{"start": 540}, {"start": 0}, {"start": None}, {"start": "540"}, {"start": 1.5}, {"start": b"x"}]
        offer_sql = _run_sql_rows(self.T, "has offer", self.sc, ["start"], offer_rows)
        for r, srow in zip(offer_rows, offer_sql):
            py_val = _run_py3(self.T, "has offer", self.sc, "offer", r)
            _assert_sql_matches_py(py_val, srow, f"has offer {r}")

    def test_row_json_guards_and_nosql_boundaries(self):
        L = dl.Language()
        # `end both ways` can return dict with Held fields -> MUST stay NoSQL
        with self.assertRaises(cp.NoSQL):
            cp.to_sql(L, "end both ways", "healthcare/heronwood/eligibility", "rows")
        # Standalone multi-output `overlap window` MUST stay NoSQL
        with self.assertRaises(cp.NoSQL):
            cp.to_sql(self.T, "overlap window", self.sc, "pairs")

        # `main route` and `room send` compile and match Python JSON exact equality
        ch_rows = [
            {"channel": "kick", "kind": "drum"},
            {"channel": "bass", "kind": "bass"},
            {"channel": "lead", "kind": "synth"},
            {"channel": None, "kind": None},
        ]
        for prog, cols in (("main route", ["channel", "kind"]), ("room send", ["channel"])):
            sql_out = _run_sql_rows(L, prog, "music/groovy", cols, ch_rows)
            for r, srow in zip(ch_rows, sql_out):
                py_val = _run_py3(L, prog, "music/groovy", "channel", r)
                _assert_sql_matches_py(py_val, srow, f"groovy {prog} {r}")

        # Blob & non-finite real guards + JSON bool formatting + either(row, row)
        T2 = dl.Language()
        sc = "tables"
        T2.programs[("pack row", sc)] = dict(
            program="pack row", scope=sc, takes="row", gives="answer",
            says="pack row of {1}", about="test", source="test",
        )
        T2.steps[("pack row", sc)] = [
            dict(program="pack row", scope=sc, step="1", name="v", word="field", args='row|"v"'),
            dict(program="pack row", scope=sc, step="2", name="ok", word="is whole number", args="v"),
            dict(program="pack row", scope=sc, step="3", name="a", word="new row", args='"val"|v'),
            dict(program="pack row", scope=sc, step="4", name="answer", word="with", args='a|"whole"|ok'),
        ]
        sql_out = _run_sql_rows(T2, "pack row", sc, ["v"], [
            {"v": 7}, {"v": "hi"}, {"v": None}, {"v": 2.5},
            {"v": b"raw"}, {"v": float("inf")}, {"v": float("-inf")},
        ])
        self.assertTrue(_json_exact_equal(json.loads(sql_out[0][0]), {"val": 7, "whole": True}))
        self.assertTrue(_json_exact_equal(json.loads(sql_out[1][0]), {"val": "hi", "whole": False}))
        self.assertTrue(_json_exact_equal(json.loads(sql_out[2][0]), {"val": None, "whole": False}))
        self.assertTrue(_json_exact_equal(json.loads(sql_out[3][0]), {"val": 2.5, "whole": False}))
        self.assertEqual(sql_out[4], (None, cp._BLOB_JSON_HOLD))
        self.assertEqual(sql_out[5], (None, cp._REAL_JSON_HOLD))
        self.assertEqual(sql_out[6], (None, cp._REAL_JSON_HOLD))

        # `either` of two constructed rows + spelling mismatch on constructed row map
        T2.programs[("choose row", sc)] = dict(
            program="choose row", scope=sc, takes="row", gives="answer",
            says="choose row of {1}", about="test", source="test",
        )
        T2.steps[("choose row", sc)] = [
            dict(program="choose row", scope=sc, step="1", name="v", word="field", args='row|"v"'),
            dict(program="choose row", scope=sc, step="2", name="ok", word="is whole number", args="v"),
            dict(program="choose row", scope=sc, step="3", name="a", word="new row", args='"kind"|"int"'),
            dict(program="choose row", scope=sc, step="4", name="b", word="new row", args='"kind"|"other"'),
            dict(program="choose row", scope=sc, step="5", name="answer", word="either", args="ok|a|b"),
        ]
        ch_sql = _run_sql_rows(T2, "choose row", sc, ["v"], [{"v": 1}, {"v": "x"}, {"v": None}])
        for r, srow in zip([{"v": 1}, {"v": "x"}, {"v": None}], ch_sql):
            _assert_sql_matches_py(_run_py3(T2, "choose row", sc, "row", r), srow, f"choose row {r}")

        T2.programs[("spell miss", sc)] = dict(
            program="spell miss", scope=sc, takes="row", gives="answer",
            says="spell miss of {1}", about="test", source="test",
        )
        T2.steps[("spell miss", sc)] = [
            dict(program="spell miss", scope=sc, step="1", name="v", word="field", args='row|"v"'),
            dict(program="spell miss", scope=sc, step="2", name="m", word="new row", args='"start"|v'),
            dict(program="spell miss", scope=sc, step="3", name="answer", word="field", args='m|"Start"'),
        ]
        sm_sql = _run_sql_rows(T2, "spell miss", sc, ["v"], [{"v": 5}])
        _assert_sql_matches_py(_run_py3(T2, "spell miss", sc, "row", {"v": 5}), sm_sql[0], "spell miss")

    def test_common_free_slot_table_sql_parity(self):
        self.assertEqual(cp.sql_kind(self.T, "common free slot", self.sc), "table")
        # 1. Empty table -> Held("no shared slot long enough")
        self.assertEqual(
            _run_sql_rows(self.T, "common free slot", self.sc, PAIR_COLS, []),
            [(None, "no shared slot long enough")],
        )
        # 2. All-invalid / all-touching / MIN_I64 table -> Held("no shared slot long enough")
        all_bad = [
            {"first start": 540, "first end": 600, "second start": 600, "second end": 660, "duration": 30},
            {"first start": 0, "first end": 30, "second start": 1, "second end": 31, "duration": "5"},
            {"first start": MIN_I64, "first end": 100, "second start": 0, "second end": 100, "duration": 10},
            {"first start": M, "first end": M, "second start": M, "second end": M, "duration": 1},
        ]
        self.assertEqual(
            _run_sql_rows(self.T, "common free slot", self.sc, PAIR_COLS, all_bad),
            [(None, "no shared slot long enough")],
        )
        self.assertEqual(
            _run_py3(self.T, "common free slot", self.sc, "pairs", all_bad),
            dl.Held("no shared slot long enough"),
        )
        # 3. All 24 permutations of 4 candidate pairs (incl. invalid, wide extreme, and start tie)
        pool = [
            {"first start": 540, "first end": 600, "second start": 600, "second end": 660, "duration": 30},
            {"first start": 720, "first end": 800, "second start": 750, "second end": 840, "duration": 30},
            {"first start": 600, "first end": 660, "second start": 615, "second end": 645, "duration": 30},
            {"first start": 615, "first end": 680, "second start": 600, "second end": 680, "duration": 45},
        ]
        for perm in itertools.permutations(pool):
            rows = list(perm)
            py_val = _run_py3(self.T, "common free slot", self.sc, "pairs", rows)
            sql_out = _run_sql_rows(self.T, "common free slot", self.sc, PAIR_COLS, rows)
            self.assertEqual(len(sql_out), 1)
            _assert_sql_matches_py(py_val, sql_out[0], f"common free slot perm")

        # 4. Wide [-M, M] extreme pair beats later valid pair
        wide_pool = [
            {"first start": 600, "first end": 660, "second start": 615, "second end": 645, "duration": 30},
            {"first start": -M, "first end": M, "second start": -M, "second end": M, "duration": 10},
            {"first start": MIN_I64, "first end": 100, "second start": 0, "second end": 100, "duration": 10},
        ]
        py_wide = _run_py3(self.T, "common free slot", self.sc, "pairs", wide_pool)
        sql_wide = _run_sql_rows(self.T, "common free slot", self.sc, PAIR_COLS, wide_pool)
        _assert_sql_matches_py(py_wide, sql_wide[0], "common free slot wide extreme")
        self.assertEqual(json.loads(sql_wide[0][0]), {"start": -M, "end": -M + 10})

        # 5. WITHOUT ROWID + order_col, STRICT ANY, require_raw=True rejection, and TEMP/main schema switch
        con = sqlite3.connect(":memory:", cached_statements=128)
        con.execute(
            'CREATE TABLE wr(ord INTEGER PRIMARY KEY, "first start" ANY, "first end" ANY, '
            '"second start" ANY, "second end" ANY, "duration" ANY) WITHOUT ROWID'
        )
        con.executemany("INSERT INTO wr VALUES (?, ?, ?, ?, ?, ?)", [
            (20, 720, 800, 750, 840, 30),
            (10, 600, 660, 615, 645, 30),
        ])
        self.assertTrue(cp.sql_table_problems(con, "wr", self.T, "common free slot", self.sc))
        got_wr = cp.run_sql_table(con, "wr", self.T, "common free slot", self.sc, order_col="ord", require_raw=False)
        self.assertEqual(json.loads(got_wr[0][0]), {"start": 615, "end": 645})

        con.execute(
            'CREATE TABLE sa(ord ANY, "first start" ANY, "first end" ANY, '
            '"second start" ANY, "second end" ANY, "duration" ANY) STRICT'
        )
        con.execute("INSERT INTO sa VALUES (1, 540, 600, 570, 630, 30)")
        self.assertEqual(cp.sql_table_problems(con, "sa", self.T, "pair slot", self.sc, order_col="ord"), [])
        self.assertEqual(
            json.loads(cp.run_sql_table(con, "sa", self.T, "pair slot", self.sc, order_col="ord")[0][0]),
            {"start": 570, "end": 600},
        )

        # Typed INTEGER table must be rejected by require_raw=True for pair fits, pair slot, common free slot
        con.execute(
            'CREATE TABLE typed("first start" INTEGER, "first end" INTEGER, '
            '"second start" INTEGER, "second end" INTEGER, "duration" INTEGER)'
        )
        for prog in ("pair fits", "pair slot", "common free slot"):
            probs = cp.sql_table_problems(con, "typed", self.T, prog, self.sc, require_raw=True)
            self.assertTrue(probs, f"{prog} must reject INTEGER-affinity table under require_raw=True")

        # Schema switch (main vs temp)
        con.execute(
            'CREATE TABLE sw("first start", "first end", "second start", "second end", "duration")'
        )
        con.execute("INSERT INTO sw VALUES (540, 600, 570, 630, 30)")
        self.assertEqual(
            json.loads(cp.run_sql_table(con, "sw", self.T, "pair slot", self.sc)[0][0]),
            {"start": 570, "end": 600},
        )
        con.execute(
            'CREATE TEMP TABLE sw("first start", "first end", "second start", "second end", "duration")'
        )
        con.execute("INSERT INTO temp.sw VALUES (100, 200, 120, 220, 15)")
        self.assertEqual(
            json.loads(cp.run_sql_table(con, "sw", self.T, "pair slot", self.sc)[0][0]),
            {"start": 120, "end": 135},
        )
        self.assertEqual(
            json.loads(cp.run_sql_table(con, "sw", self.T, "pair slot", self.sc, schema="main")[0][0]),
            {"start": 570, "end": 600},
        )
        con.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
