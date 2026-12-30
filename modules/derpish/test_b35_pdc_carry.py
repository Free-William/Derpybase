# SPDX-License-Identifier: Apache-2.0
"""B35: PQA shift-forward medication adherence (PDC) carryover companion programs.

Verifies arbitrary-length N-fill shift-forward carryover using strictly the 132 frozen
core words (via the exact max-plus closed form over sorted paid fills), R8 program-gate
enforcement, 3-engine Python parity (interpreter, load_python, standalone to_python),
named SQL refusal, input-hold boundaries, and the post-freeze record for `carry over`.

Run: python3 modules/derpish/test_b35_pdc_carry.py
"""
import csv
import datetime as dt
from fractions import Fraction
import itertools
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import compile as cp  # noqa: E402
import derpish as dl  # noqa: E402
from testkit import norm_held as _norm  # noqa: E402

SCOPE = "healthcare/population health/pharmacy"
NEW_PROGRAMS = (
    "fill supply",
    "fill status",
    "fill start",
    "fill checked",
    "is paid fill",
    "fill offset",
    "fill carry base",
    "fill shifted end",
    "fill shifted days",
    "pdc shifted end dates",
    "pdc shifted days",
    "pdc shifted ratio",
    "pdc shifted adherent",
)


def _exec_standalone(T, program, scope):
    src = cp.to_python(T, program, scope, data="sandbox")
    ns = {}
    exec(compile(src, f"<derpish:{program}>", "exec"), ns, ns)
    return ns[cp.ident(program)]


def _ref_pqa_shift(fills, w_start, w_end, max_sup=100, pct=80):
    """Independent iterative CMS/PQA shift-forward carryover reference for arbitrary N."""
    if w_end < w_start:
        return dl.Held("window end before window start")
    paid = []
    for fill in fills:
        if not isinstance(fill, dict):
            return dl.Held("bad fill")
        raw_d = fill.get("fill_date")
        if not isinstance(raw_d, str) or not raw_d.strip():
            return dl.Held("missing fill date")
        try:
            start = dt.date.fromisoformat(raw_d.strip())
        except ValueError:
            return dl.Held("bad fill date")
        sup = fill.get("days_supply")
        if isinstance(sup, bool) or not isinstance(sup, int):
            return dl.Held("not whole")
        if sup < 1:
            return dl.Held("days supply must be positive")
        if sup > max_sup:
            return dl.Held("days supply exceeds limit")
        st = fill.get("status")
        if st not in ("paid", "reversed"):
            return dl.Held("unknown fill status")
        if st == "paid":
            paid.append((start, sup))
    paid.sort(key=lambda pair: pair[0])
    prev_end = None
    ends = []
    covered = 0
    for start, sup in paid:
        adj_s = start if prev_end is None else max(start, prev_end + dt.timedelta(days=1))
        adj_e = adj_s + dt.timedelta(days=sup - 1)
        prev_end = adj_e
        ends.append(adj_e)
        cs = max(adj_s, w_start)
        ce = min(adj_e, w_end)
        if ce >= cs:
            covered += (ce - cs).days + 1
    win_days = (w_end - w_start).days + 1
    return {
        "ends": ends,
        "days": covered,
        "ratio": Fraction(covered, win_days),
        "adherent": covered * 100 >= pct * win_days,
    }


def _ref_union_days(fills, w_start, w_end):
    """Unshifted calendar-union covered days (for quantifying carryover under-classification)."""
    days = set()
    for fill in fills:
        if fill["status"] != "paid":
            continue
        s = dt.date.fromisoformat(fill["fill_date"])
        e = s + dt.timedelta(days=fill["days_supply"] - 1)
        cs, ce = max(s, w_start), min(e, w_end)
        d = cs
        while d <= ce:
            days.add(d)
            d += dt.timedelta(days=1)
    return len(days)


def _with_window(T, start_iso, end_iso):
    """Return a copy of T with overridden pharmacy window bounds in a child scope."""
    L = dl.Language(packs=["population-health"])
    child = SCOPE + "/custom"
    L.scopes[child] = {"scope": child, "uses": "calendar", "says": "Custom PDC window.", "source": "test"}
    L.context[(child, "window start")] = {"scope": child, "key": "window start", "kind": "day", "value": start_iso, "source": "test"}
    L.context[(child, "window end")] = {"scope": child, "key": "window end", "kind": "day", "value": end_iso, "source": "test"}
    return L, child


def _same(a, b):
    if isinstance(a, dl.Held) and isinstance(b, dl.Held):
        return True
    return _norm(a) == _norm(b)


class PdcCarryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.T = dl.Language(packs=["population-health"])

    def _compile_three(self, T, scope, program):
        loaded = cp.load_python(T, program, scope, data="sandbox")
        standalone = _exec_standalone(T, program, scope)
        return loaded, standalone

    def _assert_three(self, T, scope, program, fills, want, loaded, standalone):
        interp = dl.run(T, program, scope, {"fills": fills}, data="sandbox")
        got_l = loaded(fills)
        got_s = standalone(fills)
        self.assertTrue(_same(interp, want), f"{program} interp={interp!r} want={want!r} fills={fills!r}")
        self.assertTrue(_same(got_l, want), f"{program} loaded={got_l!r} want={want!r} fills={fills!r}")
        self.assertTrue(_same(got_s, want), f"{program} standalone={got_s!r} want={want!r} fills={fills!r}")
        return interp

    def test_word_freeze_and_post_freeze_list(self):
        with open(os.path.join(HERE, "rows", "words.csv"), newline="", encoding="utf-8") as f:
            words = [r["word"] for r in csv.DictReader(f)]
        self.assertEqual(len(words), 132, "core word list stays frozen at 132 words")

        pf_path = os.path.join(HERE, "rows", "post-freeze-words.csv")
        self.assertTrue(os.path.isfile(pf_path), "rows/post-freeze-words.csv must exist")
        with open(pf_path, newline="", encoding="utf-8") as f:
            pf_rows = list(csv.DictReader(f))
        pf_words = {r["word"]: r for r in pf_rows}
        for parked in ("day field", "text field", "line up", "running total", "carry over"):
            self.assertIn(parked, pf_words, f"{parked!r} must be listed in rows/post-freeze-words.csv")
            self.assertNotIn(parked, words, f"post-freeze word {parked!r} must not be in rows/words.csv")
        carry = pf_words["carry over"]
        self.assertIn("62/406", carry["evidence"])
        self.assertIn("18/27", carry["evidence"])
        self.assertTrue(carry["why"].strip())

    def test_pack_checks_round_trip_and_r8_gate(self):
        bad = [(cid, msg) for cid, ok, msg in dl.check(self.T) if not ok]
        self.assertEqual(bad, [], f"dl.check(population-health) failed: {bad}")
        for name in NEW_PROGRAMS:
            self.assertIn((name, SCOPE), self.T.programs, f"missing program {name!r}")
            row = self.T.programs[(name, SCOPE)]
            self.assertEqual(row["approval"], "proposed", name)
            self.assertEqual(row["origin"], "inferred", name)
            self.assertEqual(row["approved_by"], "", name)
            self.assertEqual(dl.round_trip(self.T, name, SCOPE), [], f"round_trip failed on {name}")
        for state in ("approved", "unstated"):
            got = dl.run(self.T, "pdc shifted days", SCOPE, {"fills": []}, data=state)
            self.assertIsInstance(got, dl.Held, f"proposed program must hold on data={state!r}")
        for state in ("sandbox", "proposed"):
            self.assertEqual(dl.run(self.T, "pdc shifted days", SCOPE, {"fills": []}, data=state), 0)

    def test_exhaustive_two_fill_and_three_fill_grids(self):
        T, sc = _with_window(self.T, "2026-01-01", "2026-01-15")
        w_s, w_e = dt.date(2026, 1, 1), dt.date(2026, 1, 15)
        days_l, days_s = self._compile_three(T, sc, "pdc shifted days")
        adh_l, adh_s = self._compile_three(T, sc, "pdc shifted adherent")

        # Exhaustive 2-fill grid: 406 unordered pairs (offsets in {-3,0,2,4,6,8,10}, supplies in {4,6,8,10})
        singles = [
            ((w_s + dt.timedelta(days=off)).isoformat(), sup)
            for off in (-3, 0, 2, 4, 6, 8, 10)
            for sup in (4, 6, 8, 10)
        ]
        n2 = union_under_2 = 0
        for idx, ((d1, s1), (d2, s2)) in enumerate(itertools.combinations_with_replacement(singles, 2)):
            f1 = {"fill_date": d1, "days_supply": s1, "status": "paid"}
            f2 = {"fill_date": d2, "days_supply": s2, "status": "paid"}
            fills = [f2, f1] if idx % 2 == 1 else [f1, f2]
            want = _ref_pqa_shift(fills, w_s, w_e)
            self._assert_three(T, sc, "pdc shifted days", fills, want["days"], days_l, days_s)
            self._assert_three(T, sc, "pdc shifted adherent", fills, want["adherent"], adh_l, adh_s)
            if want["adherent"] and _ref_union_days(fills, w_s, w_e) * 100 < 80 * 15:
                union_under_2 += 1
            n2 += 1
        self.assertEqual((n2, union_under_2), (406, 62))

        # Exhaustive 3-fill grid: 120 triples (offsets in {0,3,6,9}, supplies in {4,6})
        t_singles = [
            ((w_s + dt.timedelta(days=off)).isoformat(), sup)
            for off in (0, 3, 6, 9)
            for sup in (4, 6)
        ]
        n3 = union_under_3 = 0
        for idx, ((d1, s1), (d2, s2), (d3, s3)) in enumerate(itertools.combinations_with_replacement(t_singles, 3)):
            f1 = {"fill_date": d1, "days_supply": s1, "status": "paid"}
            f2 = {"fill_date": d2, "days_supply": s2, "status": "paid"}
            f3 = {"fill_date": d3, "days_supply": s3, "status": "paid"}
            fills = [f3, f1, f2] if idx % 2 == 1 else [f1, f2, f3]
            want = _ref_pqa_shift(fills, w_s, w_e)
            self._assert_three(T, sc, "pdc shifted days", fills, want["days"], days_l, days_s)
            self._assert_three(T, sc, "pdc shifted adherent", fills, want["adherent"], adh_l, adh_s)
            if want["adherent"] and _ref_union_days(fills, w_s, w_e) * 100 < 80 * 15:
                union_under_3 += 1
            n3 += 1
        self.assertEqual((n3, union_under_3), (120, 62))

    def test_four_fill_and_longer_cascades_beyond_fixed_unrolling(self):
        T, sc = _with_window(self.T, "2026-01-01", "2026-01-30")
        w_s, w_e = dt.date(2026, 1, 1), dt.date(2026, 1, 30)
        days_l, days_s = self._compile_three(T, sc, "pdc shifted days")
        ratio_l, ratio_s = self._compile_three(T, sc, "pdc shifted ratio")
        adh_l, adh_s = self._compile_three(T, sc, "pdc shifted adherent")
        ends_l, ends_s = self._compile_three(T, sc, "pdc shifted end dates")

        # 27 4-fill cascades (sup in {6,7,8}, step in {3,4,5}, extra in {0,1,2})
        n4 = fixed3_missed = union_missed = 0
        for sup, step, extra in itertools.product((6, 7, 8), (3, 4, 5), (0, 1, 2)):
            starts = [0, step, 2 * step + extra, 3 * step + 2 * extra]
            fills = [
                {"fill_date": (w_s + dt.timedelta(days=st)).isoformat(), "days_supply": sup, "status": "paid"}
                for st in starts
            ]
            want = _ref_pqa_shift(fills, w_s, w_e)
            self._assert_three(T, sc, "pdc shifted days", fills, want["days"], days_l, days_s)
            self._assert_three(T, sc, "pdc shifted ratio", fills, want["ratio"], ratio_l, ratio_s)
            self._assert_three(T, sc, "pdc shifted adherent", fills, want["adherent"], adh_l, adh_s)
            self._assert_three(T, sc, "pdc shifted end dates", fills, want["ends"], ends_l, ends_s)
            want3 = _ref_pqa_shift(fills[:3], w_s, w_e)
            if want["adherent"] and not want3["adherent"]:
                fixed3_missed += 1
            if want["adherent"] and _ref_union_days(fills, w_s, w_e) * 100 < 80 * 30:
                union_missed += 1
            n4 += 1
        self.assertEqual((n4, fixed3_missed, union_missed), (27, 18, 22))

        # All 24 input permutations of the canonical 4-fill cascade (days 1,4,7,10; 6d each -> 24/30 = 4/5)
        canonical = [
            {"fill_date": "2026-01-01", "days_supply": 6, "status": "paid"},
            {"fill_date": "2026-01-04", "days_supply": 6, "status": "paid"},
            {"fill_date": "2026-01-07", "days_supply": 6, "status": "paid"},
            {"fill_date": "2026-01-10", "days_supply": 6, "status": "paid"},
        ]
        want_ends = [dt.date(2026, 1, 6), dt.date(2026, 1, 12), dt.date(2026, 1, 18), dt.date(2026, 1, 24)]
        for perm in itertools.permutations(canonical):
            seq = list(perm)
            self._assert_three(T, sc, "pdc shifted days", seq, 24, days_l, days_s)
            self._assert_three(T, sc, "pdc shifted ratio", seq, Fraction(4, 5), ratio_l, ratio_s)
            self._assert_three(T, sc, "pdc shifted adherent", seq, True, adh_l, adh_s)
            self._assert_three(T, sc, "pdc shifted end dates", seq, want_ends, ends_l, ends_s)

        # Longer arbitrary-N sequences: 6 fills with gaps + early refills + same-day ties + reversed fills
        mixed8 = [
            {"fill_date": "2025-12-28", "days_supply": 5, "status": "paid"},   # carries Jan 1..1 (1d)
            {"fill_date": "2026-01-01", "days_supply": 4, "status": "paid"},   # shifts to Jan 2..5 (4d)
            {"fill_date": "2026-01-01", "days_supply": 3, "status": "paid"},   # same-day tie: Jan 6..8 (3d)
            {"fill_date": "2026-01-02", "days_supply": 10, "status": "reversed"},
            {"fill_date": "2026-01-15", "days_supply": 5, "status": "paid"},   # after gap: Jan 15..19 (5d)
            {"fill_date": "2026-01-16", "days_supply": 4, "status": "paid"},   # shifts to Jan 20..23 (4d)
            {"fill_date": "2026-01-17", "days_supply": 4, "status": "paid"},   # shifts to Jan 24..27 (4d)
            {"fill_date": "2026-01-18", "days_supply": 10, "status": "paid"},  # shifts to Jan 28..Feb 6 -> clamped 3d
        ]
        want8 = _ref_pqa_shift(mixed8, w_s, w_e)
        self.assertEqual(want8["days"], 24)
        self._assert_three(T, sc, "pdc shifted days", mixed8, want8["days"], days_l, days_s)
        self._assert_three(T, sc, "pdc shifted ratio", mixed8, want8["ratio"], ratio_l, ratio_s)
        self._assert_three(T, sc, "pdc shifted adherent", mixed8, want8["adherent"], adh_l, adh_s)
        self._assert_three(T, sc, "pdc shifted end dates", mixed8, want8["ends"], ends_l, ends_s)

    def test_exact_q1_90d_and_q2_91d_boundaries_and_holds(self):
        # Default Q1 90-day window (2026-01-01..2026-03-31): 72/90 = 4/5 adherent, 71/90 not
        ends_l, ends_s = self._compile_three(self.T, SCOPE, "pdc shifted end dates")
        days_l, days_s = self._compile_three(self.T, SCOPE, "pdc shifted days")
        ratio_l, ratio_s = self._compile_three(self.T, SCOPE, "pdc shifted ratio")
        adh_l, adh_s = self._compile_three(self.T, SCOPE, "pdc shifted adherent")
        # Empty history [] must remain valid across all four outputs
        self._assert_three(self.T, SCOPE, "pdc shifted end dates", [], [], ends_l, ends_s)
        self._assert_three(self.T, SCOPE, "pdc shifted days", [], 0, days_l, days_s)
        self._assert_three(self.T, SCOPE, "pdc shifted ratio", [], Fraction(0, 90), ratio_l, ratio_s)
        self._assert_three(self.T, SCOPE, "pdc shifted adherent", [], False, adh_l, adh_s)
        for sup, want_adh in ((72, True), (71, False)):
            fills = [{"fill_date": "2026-01-01", "days_supply": sup, "status": "paid"}]
            self._assert_three(self.T, SCOPE, "pdc shifted days", fills, sup, days_l, days_s)
            self._assert_three(self.T, SCOPE, "pdc shifted ratio", fills, Fraction(sup, 90), ratio_l, ratio_s)
            self._assert_three(self.T, SCOPE, "pdc shifted adherent", fills, want_adh, adh_l, adh_s)

        # Pre-window carry-in (Dec 20 + 30d -> Jan 1..18 = 18d) + all-reversed -> 0
        pre = [{"fill_date": "2025-12-20", "days_supply": 30, "status": "paid"}]
        self._assert_three(self.T, SCOPE, "pdc shifted days", pre, 18, days_l, days_s)
        all_rev = [{"fill_date": "2026-01-10", "days_supply": 30, "status": "reversed"}]
        self._assert_three(self.T, SCOPE, "pdc shifted end dates", all_rev, [], ends_l, ends_s)
        self._assert_three(self.T, SCOPE, "pdc shifted days", all_rev, 0, days_l, days_s)
        self._assert_three(self.T, SCOPE, "pdc shifted adherent", all_rev, False, adh_l, adh_s)

        # Q2 91-day window (2026-04-01..2026-06-30): 72/91 = 79.12% -> False, 73/91 = 80.22% -> True
        T2, sc2 = _with_window(self.T, "2026-04-01", "2026-06-30")
        d2_l, d2_s = self._compile_three(T2, sc2, "pdc shifted days")
        r2_l, r2_s = self._compile_three(T2, sc2, "pdc shifted ratio")
        a2_l, a2_s = self._compile_three(T2, sc2, "pdc shifted adherent")
        for sup, want_adh in ((72, False), (73, True)):
            fills = [{"fill_date": "2026-04-01", "days_supply": sup, "status": "paid"}]
            self._assert_three(T2, sc2, "pdc shifted days", fills, sup, d2_l, d2_s)
            self._assert_three(T2, sc2, "pdc shifted ratio", fills, Fraction(sup, 91), r2_l, r2_s)
            self._assert_three(T2, sc2, "pdc shifted adherent", fills, want_adh, a2_l, a2_s)

        # Bad fills MUST hold across all 4 outputs and all 3 Python engines (including non-dict entries and bad reversed fills)
        bad_cases = [
            [None],                                                                     # non-record None
            [42],                                                                       # non-record int
            ["status"],                                                                 # non-record str
            [[]],                                                                       # non-record list
            [True],                                                                     # non-record bool
            [None, {"fill_date": "2026-01-01", "days_supply": 30, "status": "paid"}],  # mixed non-record + valid
            [{"fill_date": "2026-02-29", "days_supply": 30, "status": "paid"}],        # non-leap date
            [{"fill_date": "", "days_supply": 30, "status": "paid"}],                  # blank date
            [{"fill_date": None, "days_supply": 30, "status": "paid"}],                # None date
            [{"fill_date": 20260101, "days_supply": 30, "status": "paid"}],            # int date
            [{"days_supply": 30, "status": "paid"}],                                   # missing fill_date
            [{"fill_date": "2026-01-01", "days_supply": 0, "status": "paid"}],         # zero supply
            [{"fill_date": "2026-01-01", "days_supply": -5, "status": "paid"}],        # negative supply
            [{"fill_date": "2026-01-01", "days_supply": 101, "status": "paid"}],       # exceeds max_days_supply
            [{"fill_date": "2026-01-01", "days_supply": 30.5, "status": "paid"}],      # float supply
            [{"fill_date": "2026-01-01", "days_supply": True, "status": "paid"}],      # bool supply
            [{"fill_date": "2026-01-01", "days_supply": 30, "status": "pending"}],     # unknown status
            [{"fill_date": "2026-01-01", "days_supply": 30, "status": None}],          # None status
            [{"fill_date": "2026-01-01", "days_supply": 30}],                          # missing status key
            [
                {"fill_date": "2026-01-01", "days_supply": 30, "status": "paid"},
                {"fill_date": "2026-02-29", "days_supply": 30, "status": "reversed"},  # bad reversed fill!
            ],
        ]
        q1_s, q1_e = dt.date(2026, 1, 1), dt.date(2026, 3, 31)
        for bad_fills in bad_cases:
            want_ref = _ref_pqa_shift(bad_fills, q1_s, q1_e)
            self.assertIsInstance(want_ref, dl.Held, bad_fills)
            for prog, l_fn, s_fn in (
                ("pdc shifted end dates", ends_l, ends_s),
                ("pdc shifted days", days_l, days_s),
                ("pdc shifted ratio", ratio_l, ratio_s),
                ("pdc shifted adherent", adh_l, adh_s),
            ):
                got = self._assert_three(self.T, SCOPE, prog, bad_fills, want_ref, l_fn, s_fn)
                self.assertIsInstance(got, dl.Held, (prog, bad_fills))

        # Inverted window (@window end < @window start) must hold
        Ti, sci = _with_window(self.T, "2026-03-31", "2026-01-01")
        di_l, di_s = self._compile_three(Ti, sci, "pdc shifted days")
        ri_l, ri_s = self._compile_three(Ti, sci, "pdc shifted ratio")
        ai_l, ai_s = self._compile_three(Ti, sci, "pdc shifted adherent")
        good_fill = [{"fill_date": "2026-01-10", "days_supply": 10, "status": "paid"}]
        self._assert_three(Ti, sci, "pdc shifted days", good_fill, dl.Held("win"), di_l, di_s)
        self._assert_three(Ti, sci, "pdc shifted ratio", good_fill, dl.Held("win"), ri_l, ri_s)
        self._assert_three(Ti, sci, "pdc shifted adherent", good_fill, dl.Held("win"), ai_l, ai_s)

    def test_sql_refuses_by_name(self):
        for prog in ("pdc shifted days", "pdc shifted ratio", "pdc shifted adherent", "pdc shifted end dates"):
            with self.assertRaises(cp.NoSQL, msg=f"{prog} must refuse SQL by name"):
                cp.to_sql(self.T, prog, SCOPE, "fills")


if __name__ == "__main__":
    unittest.main()
