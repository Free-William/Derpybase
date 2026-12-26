# Team DERPY (Antigravity on DERPY, B35 tabletop-dice), 2026-12-26.
"""B35 tabletop-dice: Ironsworn dice bounds, Ironsworn negative-momentum cancellation, and Blades 0d rolls.

Verifies:
  1. Ironsworn action roll, face danger, and is a match hold with a reason whenever
     action die is outside 1..6 or either challenge die is outside 1..10 (4-engine + bit-planes).
  2. Ironsworn negative momentum cancels the action die per the Ironsworn SRD (when momentum < 0
     and action die == -momentum, action die counts as 0): all 600 canceled rolls (plus controls,
     positive/zero momentum, and out-of-range holds) match the SRD across interpreter, compiled Python,
     standalone Python, and SQLite STRICT ANY.
  3. Blades in the Dark 0d action roll (roll two d6, take lowest; [6, 6] is full success, never critical):
     all 36 pairs (plus invalid-pool holds) match the SRD across interpreter, compiled Python, and
     standalone Python.
  4. New pack programs stay proposed/inferred with a blank approver (R8), and zero new core words are added.
"""
import itertools
import os
import sqlite3
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "findings"))

import bits  # noqa: E402
import compile as cp  # noqa: E402
import derpish as dl  # noqa: E402

S_IS = "games/ironsworn"
S_TT = "games/tabletop/rules"


def srd_ironsworn_roll(die, stat, adds, c1, c2, momentum=0):
    eff_die = 0 if (momentum < 0 and die == -momentum) else die
    score = min(10, eff_die + stat + adds)
    beats = int(score > c1) + int(score > c2)
    return ("miss", "weak hit", "strong hit")[beats]


def srd_blades_0d(d1, d2):
    lo = min(d1, d2)
    if lo == 6:
        return "full success"
    if lo in (4, 5):
        return "partial success"
    return "bad outcome"


def compile_standalone(T, prog, scope):
    src = cp.to_python(T, prog, scope)
    ns = {}
    exec(compile(src, f"<derpish:{prog}>", "exec"), ns)
    return ns[cp.ident(prog)], ns["Held"]


def norm_solo(val, solo_held):
    if isinstance(val, solo_held):
        return dl.Held(val.note, val.kind)
    return val


def run_sqlite_rows(T, prog, scope, cols, rows):
    con = sqlite3.connect(":memory:")
    col_defs = ", ".join(f'"{c}" ANY' for c in cols)
    con.execute(f"CREATE TABLE items (ord INTEGER, {col_defs}) STRICT")
    placeholders = ", ".join(["?"] * (len(cols) + 1))
    for i, r in enumerate(rows, 1):
        con.execute(f"INSERT INTO items VALUES ({placeholders})", [i] + [r.get(c) for c in cols])
    con.commit()
    got = cp.run_sql_table(con, "items", T, prog, scope, order_col="ord", require_raw=True)
    con.close()
    return got


class B35TabletopDice(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.T = dl.Language(packs=["ironsworn", "tabletop"])

    def _assert_same_answer(self, a, b, msg=""):
        if isinstance(a, dl.Held) or isinstance(b, dl.Held):
            self.assertIsInstance(a, dl.Held, msg)
            self.assertIsInstance(b, dl.Held, msg)
            self.assertTrue(str(a.note).strip(), f"empty hold note: {msg}")
            self.assertTrue(str(b.note).strip(), f"empty hold note: {msg}")
        else:
            self.assertEqual(type(a), type(b), msg)
            self.assertEqual(a, b, msg)

    def _assert_sql_matches(self, expected, got, msg=""):
        ans, reason = got
        if isinstance(expected, dl.Held):
            self.assertIsNone(ans, f"SQL expected NULL for held: {msg} got={got!r}")
            self.assertTrue(reason and str(reason).strip(), f"SQL expected non-empty hold reason: {msg} got={got!r}")
        else:
            self.assertIsNone(reason, f"SQL unexpected hold reason: {msg} got={got!r}")
            if isinstance(expected, bool):
                self.assertIn(ans, (0, 1), msg)
                self.assertEqual(bool(ans), expected, msg)
            else:
                self.assertEqual(type(ans), type(expected), msg)
                self.assertEqual(ans, expected, msg)

    def test_01_core_word_freeze_and_r8_proposed_metadata(self):
        self.assertEqual(len(self.T.words), 132, "must use existing frozen core words only")
        for prog, scope in [("action roll with momentum", S_IS), ("zero die action roll", S_TT)]:
            row = self.T.program(prog, scope)
            self.assertIsNotNone(row, f"missing program {prog!r} in {scope!r}")
            self.assertEqual(row["approval"], "proposed", f"{prog!r} must stay proposed under R8")
            self.assertEqual(row["origin"], "inferred", f"{prog!r} must have origin=inferred")
            self.assertEqual(row["approved_by"], "", f"{prog!r} must have blank approved_by")

        # R8 gate must hold proposed programs on approved rows
        sample_mom = {"action die": 3, "stat": 2, "adds": 0, "challenge one": 4, "challenge two": 5, "momentum": -3}
        held_mom = dl.run(self.T, "action roll with momentum", S_IS, {"roll": sample_mom}, data="approved")
        self.assertIsInstance(held_mom, dl.Held)
        held_0d = dl.run(self.T, "zero die action roll", S_TT, {"dice": [6, 6]}, data="approved")
        self.assertIsInstance(held_0d, dl.Held)

    def test_02_ironsworn_dice_bounds_held_with_reason(self):
        roll_cols = ["action die", "stat", "adds", "challenge one", "challenge two"]
        bad_rolls = [
            {"action die": 0, "stat": 2, "adds": 0, "challenge one": 5, "challenge two": 5},
            {"action die": -1, "stat": 2, "adds": 0, "challenge one": 5, "challenge two": 5},
            {"action die": 7, "stat": 2, "adds": 0, "challenge one": 5, "challenge two": 5},
            {"action die": 99, "stat": 2, "adds": 0, "challenge one": 5, "challenge two": 5},
            {"action die": 4, "stat": 2, "adds": 0, "challenge one": 0, "challenge two": 5},
            {"action die": 4, "stat": 2, "adds": 0, "challenge one": -2, "challenge two": 5},
            {"action die": 4, "stat": 2, "adds": 0, "challenge one": 11, "challenge two": 5},
            {"action die": 4, "stat": 2, "adds": 0, "challenge one": 5, "challenge two": 0},
            {"action die": 4, "stat": 2, "adds": 0, "challenge one": 5, "challenge two": 11},
            {"action die": 4, "stat": 2, "adds": 0, "challenge one": 15, "challenge two": 15},
            {"action die": 0, "stat": 2, "adds": 0, "challenge one": 0, "challenge two": 0},
            {"action die": None, "stat": 2, "adds": 0, "challenge one": 5, "challenge two": 5},
            {"action die": 4, "stat": 2, "adds": 0, "challenge one": None, "challenge two": 5},
            {"action die": 4, "stat": 2, "adds": 0, "challenge one": 5, "challenge two": None},
        ]
        good_rolls = [
            {"action die": 1, "stat": 0, "adds": 0, "challenge one": 1, "challenge two": 1},
            {"action die": 6, "stat": 4, "adds": 0, "challenge one": 10, "challenge two": 10},
            {"action die": 6, "stat": 3, "adds": 1, "challenge one": 1, "challenge two": 9},
            {"action die": 1, "stat": 2, "adds": 0, "challenge one": 2, "challenge two": 10},
        ]
        all_rows = bad_rolls + good_rolls

        for prog in ("action roll", "face danger"):
            fn_load = cp.load_python(self.T, prog, S_IS)
            fn_solo, solo_held = compile_standalone(self.T, prog, S_IS)
            sql_got = run_sqlite_rows(self.T, prog, S_IS, roll_cols, all_rows)
            for idx, r in enumerate(all_rows):
                iv = dl.run(self.T, prog, S_IS, {"roll": r})
                pv = fn_load(r)
                sv = norm_solo(fn_solo(r), solo_held)
                if idx < len(bad_rolls):
                    self.assertIsInstance(iv, dl.Held, f"{prog} must hold out-of-range roll {r}")
                    self.assertTrue(str(iv.note).strip(), f"{prog} hold needs reason for {r}")
                else:
                    want = srd_ironsworn_roll(r["action die"], r["stat"], r["adds"], r["challenge one"], r["challenge two"])
                    if prog == "face danger":
                        want = {"strong hit": "take 1 momentum", "weak hit": "a cost", "miss": "pay the price"}[want]
                    self.assertEqual(iv, want, f"{prog} mismatch on valid roll {r}")
                self._assert_same_answer(iv, pv, f"{prog} load_python {r}")
                self._assert_same_answer(iv, sv, f"{prog} to_python {r}")
                self._assert_sql_matches(iv, sql_got[idx], f"{prog} sqlite {r}")

        # is a match must also hold out-of-range challenge dice (1..10)
        match_cols = ["challenge one", "challenge two"]
        match_bad = [
            {"challenge one": 0, "challenge two": 0},
            {"challenge one": 11, "challenge two": 11},
            {"challenge one": 15, "challenge two": 15},
            {"challenge one": -1, "challenge two": 5},
            {"challenge one": 5, "challenge two": 0},
            {"challenge one": 5, "challenge two": 11},
            {"challenge one": None, "challenge two": 5},
        ]
        match_good = [
            {"challenge one": 1, "challenge two": 1},
            {"challenge one": 10, "challenge two": 10},
            {"challenge one": 1, "challenge two": 10},
            {"challenge one": 7, "challenge two": 3},
        ]
        match_rows = match_bad + match_good
        fn_m = cp.load_python(self.T, "is a match", S_IS)
        fn_ms, m_held = compile_standalone(self.T, "is a match", S_IS)
        sql_m = run_sqlite_rows(self.T, "is a match", S_IS, match_cols, match_rows)
        for idx, r in enumerate(match_rows):
            iv = dl.run(self.T, "is a match", S_IS, {"roll": r})
            pv = fn_m(r)
            sv = norm_solo(fn_ms(r), m_held)
            if idx < len(match_bad):
                self.assertIsInstance(iv, dl.Held, f"is a match must hold {r}")
                self.assertTrue(str(iv.note).strip())
            else:
                self.assertEqual(iv, r["challenge one"] == r["challenge two"], f"is a match {r}")
            self._assert_same_answer(iv, pv, f"is a match load_python {r}")
            self._assert_same_answer(iv, sv, f"is a match to_python {r}")
            self._assert_sql_matches(iv, sql_m[idx], f"is a match sqlite {r}")

        # Bit-planes must agree 100% on action roll and is a match (including out-of-range rolls)
        r_bits = bits.check_planes(self.T, "action roll", S_IS, "roll", all_rows + bits.rolls(200, seed=19))
        self.assertEqual(r_bits["agree"], r_bits["rows"], r_bits)
        m_bits = bits.check_planes(self.T, "is a match", S_IS, "roll", match_rows)
        self.assertEqual(m_bits["agree"], m_bits["rows"], m_bits)

    def test_03_ironsworn_negative_momentum_all_600_rolls_against_srd(self):
        prog = "action roll with momentum"
        cols = ["action die", "stat", "adds", "challenge one", "challenge two", "momentum"]
        fn_load = cp.load_python(self.T, prog, S_IS)
        fn_solo, solo_held = compile_standalone(self.T, prog, S_IS)

        # 1. All 600 canceled rolls (action_die 1..6, c1 1..10, c2 1..10, momentum = -action_die) at stat=2, adds=0
        canceled_600 = [
            {"action die": d, "stat": 2, "adds": 0, "challenge one": c1, "challenge two": c2, "momentum": -d}
            for d in range(1, 7)
            for c1 in range(1, 11)
            for c2 in range(1, 11)
        ]
        self.assertEqual(len(canceled_600), 600)
        sql_600 = run_sqlite_rows(self.T, prog, S_IS, cols, canceled_600)
        changed_vs_plain = 0
        for idx, r in enumerate(canceled_600):
            want = srd_ironsworn_roll(r["action die"], r["stat"], r["adds"], r["challenge one"], r["challenge two"], r["momentum"])
            plain = srd_ironsworn_roll(r["action die"], r["stat"], r["adds"], r["challenge one"], r["challenge two"], 0)
            if want != plain:
                changed_vs_plain += 1
            iv = dl.run(self.T, prog, S_IS, {"roll": r}, data="sandbox")
            pv = fn_load(r)
            sv = norm_solo(fn_solo(r), solo_held)
            self.assertEqual(iv, want, f"SRD mismatch on canceled roll {r}")
            self._assert_same_answer(iv, pv, f"load_python {r}")
            self._assert_same_answer(iv, sv, f"to_python {r}")
            self._assert_sql_matches(iv, sql_600[idx], f"sqlite {r}")
        self.assertEqual(changed_vs_plain, 329, "SRD cancellation changes 329/600 rolls at stat=2, adds=0")

        # 2. Additional canceled rolls at stat=0/adds=0 and stat=3/adds=1 + non-canceling / positive / zero / boundary
        extra_valid = [
            # Canceled at stat=0, adds=0 -> score 0 -> always miss
            {"action die": 6, "stat": 0, "adds": 0, "challenge one": 1, "challenge two": 1, "momentum": -6},
            # Canceled at stat=3, adds=1 -> score 4 -> beats (2,3) strong hit, ties (4,2) weak hit
            {"action die": 5, "stat": 3, "adds": 1, "challenge one": 2, "challenge two": 3, "momentum": -5},
            {"action die": 5, "stat": 3, "adds": 1, "challenge one": 4, "challenge two": 2, "momentum": -5},
            # Negative momentum that does NOT match action die -> does NOT cancel
            {"action die": 4, "stat": 2, "adds": 0, "challenge one": 5, "challenge two": 5, "momentum": -3},
            {"action die": 1, "stat": 2, "adds": 0, "challenge one": 2, "challenge two": 2, "momentum": -6},
            # Positive momentum matching action die -> NEVER cancels
            {"action die": 4, "stat": 2, "adds": 0, "challenge one": 5, "challenge two": 5, "momentum": 4},
            {"action die": 6, "stat": 3, "adds": 2, "challenge one": 9, "challenge two": 9, "momentum": 10},
            # Zero momentum -> NEVER cancels
            {"action die": 3, "stat": 2, "adds": 0, "challenge one": 4, "challenge two": 4, "momentum": 0},
        ]
        extra_bad = [
            # Out-of-range dice
            {"action die": 0, "stat": 2, "adds": 0, "challenge one": 5, "challenge two": 5, "momentum": 0},
            {"action die": 7, "stat": 2, "adds": 0, "challenge one": 5, "challenge two": 5, "momentum": -6},
            {"action die": 3, "stat": 2, "adds": 0, "challenge one": 0, "challenge two": 5, "momentum": -3},
            {"action die": 3, "stat": 2, "adds": 0, "challenge one": 5, "challenge two": 11, "momentum": -3},
            # Out-of-range momentum (SRD track is -6..+10)
            {"action die": 3, "stat": 2, "adds": 0, "challenge one": 5, "challenge two": 5, "momentum": -7},
            {"action die": 3, "stat": 2, "adds": 0, "challenge one": 5, "challenge two": 5, "momentum": 11},
            # Missing momentum
            {"action die": 3, "stat": 2, "adds": 0, "challenge one": 5, "challenge two": 5, "momentum": None},
        ]
        extra_all = extra_valid + extra_bad
        sql_extra = run_sqlite_rows(self.T, prog, S_IS, cols, extra_all)
        for idx, r in enumerate(extra_all):
            iv = dl.run(self.T, prog, S_IS, {"roll": r}, data="sandbox")
            pv = fn_load(r)
            sv = norm_solo(fn_solo(r), solo_held)
            if idx < len(extra_valid):
                want = srd_ironsworn_roll(r["action die"], r["stat"], r["adds"], r["challenge one"], r["challenge two"], r["momentum"])
                self.assertEqual(iv, want, f"SRD mismatch on extra valid roll {r}")
            else:
                self.assertIsInstance(iv, dl.Held, f"must hold invalid roll {r}")
                self.assertTrue(str(iv.note).strip())
            self._assert_same_answer(iv, pv, f"load_python {r}")
            self._assert_same_answer(iv, sv, f"to_python {r}")
            self._assert_sql_matches(iv, sql_extra[idx], f"sqlite {r}")

    def test_04_blades_0d_all_36_pairs_and_invalid_pools(self):
        prog = "zero die action roll"
        fn_load = cp.load_python(self.T, prog, S_TT)
        fn_solo, solo_held = compile_standalone(self.T, prog, S_TT)

        counts = {"full success": 0, "partial success": 0, "bad outcome": 0}
        diff_vs_2d = 0
        for d1, d2 in itertools.product(range(1, 7), repeat=2):
            dice = [d1, d2]
            want = srd_blades_0d(d1, d2)
            counts[want] += 1
            iv = dl.run(self.T, prog, S_TT, {"dice": dice}, data="sandbox")
            pv = fn_load(dice)
            sv = norm_solo(fn_solo(dice), solo_held)
            self.assertEqual(iv, want, f"Blades 0d mismatch on {dice}")
            self._assert_same_answer(iv, pv, f"Blades 0d load_python {dice}")
            self._assert_same_answer(iv, sv, f"Blades 0d to_python {dice}")
            plain_2d = dl.run(self.T, "action roll", S_TT, {"dice": dice})
            if iv != plain_2d:
                diff_vs_2d += 1

        self.assertEqual(counts, {"full success": 1, "partial success": 8, "bad outcome": 27})
        self.assertEqual(diff_vs_2d, 23, "0d disadvantage differs from 2d on 23/36 pairs (incl. [6,6])")
        self.assertEqual(dl.run(self.T, prog, S_TT, {"dice": [6, 6]}, data="sandbox"), "full success")

        bad_pools = [
            [],
            [6],
            [6, 6, 6],
            [0, 6],
            [6, 7],
            [-1, 5],
            [1.5, 6],
            [True, 6],
            [False, 6],
            ["6", 6],
            [None, 6],
            [dl.Held("cocked"), 6],
        ]
        for bad in bad_pools:
            iv = dl.run(self.T, prog, S_TT, {"dice": bad}, data="sandbox")
            pv = fn_load(bad)
            sv = norm_solo(fn_solo(bad), solo_held)
            self.assertIsInstance(iv, dl.Held, f"Blades 0d must hold invalid pool {bad!r}")
            self.assertTrue(str(iv.note).strip())
            self._assert_same_answer(iv, pv, f"Blades 0d bad load_python {bad!r}")
            self._assert_same_answer(iv, sv, f"Blades 0d bad to_python {bad!r}")


if __name__ == "__main__":
    unittest.main()
