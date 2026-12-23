#!/usr/bin/env python3
"""Verification suite for the B35 Derpish asks (2026-12-22 / 2026-12-23):
  1. line up: ordered concatenation for lists of rows (b35-batches)
  2. day field: non-raising date field reader with 4-way Python/SQL parity (b35-circulation)
  3. packs/library-circulation: per-loan date isolation, due-before-checkout guard, and chronology across 300 permutations + SQLite scan-due probes
  4. packs/service-hours: newest of + non-negative meter hour guard + group/look up/count different across 2,955 histories + scalar/adversarial probes
  5. packs/total-carry: final-sum whole-number carry-forward check + paged receipt batches
  6. packs/bi: exact checked-fraction pooled mean (site pooled means) with whole-number input guards
"""
import datetime as dt
import itertools
import json
import os
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import compile as cp
import derpish as d


def engines(lang, program, scope, arg_name):
    """Return [interpreter, loaded_python, standalone_emitted_python] for (program, scope)."""
    loaded = cp.load_python(lang, program, scope)
    ns = {}
    exec(cp.to_python(lang, program, scope), ns)
    emitted = ns["answer"]
    local_held = ns["Held"]

    def adapt(v):
        if isinstance(v, d.Held):
            return local_held(v.note, v.kind)
        if isinstance(v, list):
            return [adapt(x) for x in v]
        if isinstance(v, dict):
            return {adapt(k): adapt(val) for k, val in v.items()}
        return v

    return [lambda x: d.run(lang, program, scope, {arg_name: x}), loaded, lambda x: emitted(adapt(x))]


def norm(v):
    """Normalize outputs across interpreter/loaded (dl.Held) and standalone emitted (local Held)."""
    if type(v).__name__ == "Held" and hasattr(v, "note") and hasattr(v, "kind"):
        return ("Held", v.kind, v.note)
    if isinstance(v, dt.date):
        return ("date", v.isoformat())
    if isinstance(v, dict):
        return {norm(k): norm(val) for k, val in v.items()}
    if isinstance(v, list):
        return [norm(x) for x in v]
    return v


def test_pack_checks():
    for pack in ("bi", "library-circulation", "service-hours", "total-carry", "rain-tank", "ledger"):
        lang = d.Language(packs=[pack])
        res = d.check(lang)
        bad = [(cid, msgs) for cid, ok, msgs in res if not ok]
        assert not bad, (pack, bad)
    print("ok  T1-T10 pack checks pass for bi, library-circulation, service-hours, total-carry, rain-tank, ledger")


def test_line_up_core():
    lang = d.Language()
    key = ("concat pages", "tables")
    lang.programs[key] = dict(
        program="concat pages", scope="tables", takes="pages", gives="answer",
        says="concat pages {1}", about="test line up", source="B35",
    )
    lang.steps[key] = [
        dict(program="concat pages", scope="tables", step="1", name="answer", word="line up", args="pages"),
    ]
    fns = engines(lang, "concat pages", "tables", "pages")
    r1 = {"order": 1, "receipt": 7, "revision": 1, "units": 3}
    r2 = {"order": 1, "receipt": 7, "revision": 2, "units": 0}
    cases = [
        ([], []),
        ([[], []], []),
        ([[r1], [r2]], [r1, r2]),
        ([[r1, r1], [], [r2, r1]], [r1, r1, r2, r1]),
        ([[d.Held("row note", "missing")], [r1]], [d.Held("row note", "missing"), r1]),
        (d.Held("outer hold", "missing"), d.Held("outer hold", "missing")),
        ([[r1], d.Held("bad page", "cannot judge")], d.Held("bad page", "cannot judge")),
        (None, d.Held("no lists to line up", "missing")),
        ([[r1], None], d.Held("a missing list in line up", "missing")),
    ]
    for inp, want in cases:
        for i, fn in enumerate(fns):
            got = fn(inp)
            if i < 2:
                assert got == want, (i, inp, got, want)
            else:
                assert norm(got) == norm(want), (i, inp, got, want)
    # Confirm put together keeps its set/dedup semantics unchanged
    assert d.OPS["put_together"](None, [["b", "a"], ["a", "c"]]) == ["a", "b", "c"]
    print("ok  line up preserves order, duplicates, dicts, empty pages and holds (put together unchanged)")


def test_day_field_4way():
    lang = d.Language()
    key = ("read scan day", "tables")
    lang.programs[key] = dict(
        program="read scan day", scope="tables", takes="row", gives="answer",
        says="read scan day {1}", about="test day field", source="B35",
    )
    lang.steps[key] = [
        dict(program="read scan day", scope="tables", step="1", name="answer",
             word="day field", args='row|"day"|"iso"'),
    ]
    fns = engines(lang, "read scan day", "tables", "row")
    sql = cp.to_sql(lang, "read scan day", "tables", "scans")

    vals = [
        None, "", "   ", "2024-02-29", "  2024-02-29  ", "2024-02-30", "0300-02-29",
        "0000-01-01", 123, 2024.5, "2024-02-29\x00a", "2024-02-29\x00b", "2024-2-9",
        "03/04/2024", "9999-12-31", "0001-01-01",
    ]
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE scans (day)")
    con.executemany("INSERT INTO scans VALUES (?)", [(v,) for v in vals])
    srows = con.execute(sql).fetchall()
    assert len(srows) == len(vals)

    for v, (sa, sr) in zip(vals, srows):
        row = {"day": v}
        ri, rl, re_ = [fn(row) for fn in fns]
        assert ri == rl and norm(ri) == norm(re_), (v, ri, rl, re_)
        if isinstance(ri, d.Held):
            assert sa is None and sr, (v, ri, sa, sr)
            if isinstance(v, str) and "\x00" in v:
                assert "text hex " in sr, (v, sr)
            else:
                assert sr == ri.note, (v, ri.note, sr)
        else:
            assert sa == ri.isoformat() and sr is None, (v, ri, sa, sr)

    # Distinct NUL-bearing invalid strings remain distinguishable in SQL reasons
    nul_reasons = [sr for v, (_, sr) in zip(vals, srows) if isinstance(v, str) and "\x00" in v]
    assert len(set(nul_reasons)) == 2, nul_reasons

    # Non-SQL Python-only checks: missing key, bool, dt.date, dt.datetime, Held row, US form
    assert fns[0]({}) == d.Held("day is blank", "missing")
    assert fns[0]({"day": True}) == d.Held("day True is not a day written iso", "cannot judge")
    assert fns[0]({"day": dt.date(2024, 3, 1)}) == dt.date(2024, 3, 1)
    assert isinstance(fns[0]({"day": dt.datetime(2024, 3, 1, 9, 0)}), d.Held)
    assert fns[0](d.Held("row missing", "missing")) == d.Held("row missing", "missing")
    assert d.day_field({"day": "03/04/2024"}, "day", "iso or us") == dt.date(2024, 3, 4)

    # Non-ISO form in SQL: blank holds as missing, non-blank holds with explicit unsupported-form reason
    key_us = ("read us day", "tables")
    lang.programs[key_us] = dict(
        program="read us day", scope="tables", takes="row", gives="answer",
        says="read us day {1}", about="test us form in sql", source="B35",
    )
    lang.steps[key_us] = [
        dict(program="read us day", scope="tables", step="1", name="answer",
             word="day field", args='row|"day"|"us"'),
    ]
    sql_us = cp.to_sql(lang, "read us day", "tables", "scans")
    us_rows = con.execute(sql_us).fetchall()
    for v, (sa, sr) in zip(vals, us_rows):
        assert sa is None
        if v is None or (isinstance(v, str) and "\x00" not in v and not v.strip()):
            assert sr == "day is blank", (v, sr)
        else:
            assert sr == "SQL cannot read date form us", (v, sr)

    # SQL consumer check: either / is before over day field
    key2 = ("before cut", "tables")
    lang.programs[key2] = dict(
        program="before cut", scope="tables", takes="row", gives="answer",
        says="before cut {1}", about="test day field consumer", source="B35",
    )
    lang.steps[key2] = [
        dict(program="before cut", scope="tables", step="1", name="d", word="day field", args='row|"day"|"iso"'),
        dict(program="before cut", scope="tables", step="2", name="c", word="read date", args='"2024-03-01"|"iso"'),
        dict(program="before cut", scope="tables", step="3", name="lt", word="is before", args="d|c"),
        dict(program="before cut", scope="tables", step="4", name="answer", word="either", args='lt|"early"|"on_or_after"'),
    ]
    fn2 = cp.load_python(lang, "before cut", "tables")
    sql2 = cp.to_sql(lang, "before cut", "tables", "scans")
    for v, (sa, sr) in zip(vals, con.execute(sql2).fetchall()):
        rp = fn2({"day": v})
        if isinstance(rp, d.Held):
            assert sa is None and sr, (v, rp, sa, sr)
        else:
            assert sa == rp and sr is None, (v, rp, sa, sr)
    print(f"ok  day field 4-way parity (interpreter/loaded/emitted/SQL) passed on {len(vals)} cases + consumers")


def test_library_circulation():
    lang = d.Language(packs=["library-circulation"])
    scope = "business/library circulation"
    for name in (
        "scan loan", "scan kind", "scan is out", "scan is back", "scan day",
        "scan due", "scan visible", "loan status", "circulation report",
    ):
        assert not d.round_trip(lang, name, scope), (name, d.round_trip(lang, name, scope))
    fns = engines(lang, "circulation report", scope, "rows")

    def ev(loan, kind, day, due=""):
        return {"loan": loan, "copy": "X", "kind": kind, "day": "2024-" + day, "due": "2024-" + due if due else ""}

    a = ev("A", "out", "02-23", "02-27")
    b = ev("A", "back", "02-28")
    x = ev("B", "out", "02-29", "02-29")
    y = ev("B", "back", "03-01")
    z = ev("B", "back", "03-02")

    fixtures = [
        ("reloan", [a, b, x], "late"),
        ("due_today", [a, b, dict(x, due="2024-03-01")], "open"),
        ("back_today", [a, b, x, y], "closed"),
        ("future", [a, b, x, z], "late"),
        ("retry", [a, b, x, x], "late"),
        ("conflict", [a, b, x, dict(x, due="2024-03-03")], d.Held("conflicting due dates", "disagree")),
        ("orphan", [a, b, y], d.Held("return without checkout", "missing")),
        ("bad_day", [a, b, x, dict(y, day="2024-02-30")], d.Held("day '2024-02-30' is not a day written iso", "cannot judge")),
        ("early_back", [a, b, x, dict(y, day="2024-02-28")], d.Held("return before checkout", "cannot judge")),
    ]
    total = 0
    for name, events, want_b in fixtures:
        want = {"A": "closed", "B": want_b}
        seen = sorted(set(itertools.permutations(json.dumps(e, sort_keys=True) for e in events)))
        for perm in seen:
            rows = [json.loads(s) for s in perm]
            for i, fn in enumerate(fns):
                got = fn(rows)
                if i < 2:
                    assert got == want, (name, i, rows, got, want)
                else:
                    assert norm(got) == norm(want), (name, i, rows, got, want)
            total += 1
    assert total == 150, total

    # Due-before-checkout matrix (b35-due-order): 5 due variants x (outstanding [6] + returned [24]) = 150 orders
    due_matrix = [
        ("2024-02-28", d.Held("due before checkout", "cannot judge"), d.Held("due before checkout", "cannot judge")),
        ("2024-02-29", "late", "closed"),
        ("2024-03-01", "open", "closed"),
        ("2024-02-30", d.Held("due '2024-02-30' is not a day written iso", "cannot judge"),
         d.Held("due '2024-02-30' is not a day written iso", "cannot judge")),
        ("", d.Held("due is blank", "missing"), d.Held("due is blank", "missing")),
    ]
    due_orders = 0
    for due_val, want_out, want_ret in due_matrix:
        for returned, want_b in ((False, want_out), (True, want_ret)):
            events = [a, b, dict(x, due=due_val)] + ([y] if returned else [])
            want = {"A": "closed", "B": want_b}
            for perm in itertools.permutations(events):
                rows = list(perm)
                for i, fn in enumerate(fns):
                    got = fn(rows)
                    if i < 2:
                        assert got == want, (due_val, returned, i, rows, got, want)
                    else:
                        assert norm(got) == norm(want), (due_val, returned, i, rows, got, want)
                due_orders += 1
    assert due_orders == 150, due_orders

    # Additional adversarial edge cases beyond the 300 permutation orders
    due_early_hold = d.Held("due before checkout", "cannot judge")
    extra = [
        ("empty", [], {}),
        ("bad_due_isolated", [a, b, dict(x, due="2024-02-30")],
         {"A": "closed", "B": d.Held("due '2024-02-30' is not a day written iso", "cannot judge")}),
        ("blank_day_isolated", [a, b, x, dict(y, day="")],
         {"A": "closed", "B": d.Held("day is blank", "missing")}),
        ("conflicting_issue_same_due", [a, b, x, dict(x, day="2024-02-28")],
         {"A": "closed", "B": d.Held("conflicting checkout dates", "disagree")}),
        ("future_only_loan", [a, b, ev("C", "out", "03-02", "03-05")],
         {"A": "closed", "C": "future"}),
        ("due_early_retry", [a, b, dict(x, due="2024-02-28"), dict(x, due="2024-02-28")],
         {"A": "closed", "B": due_early_hold}),
        ("due_early_future_return", [a, b, dict(x, due="2024-02-28"), z],
         {"A": "closed", "B": due_early_hold}),
        ("due_early_and_early_back", [a, b, dict(x, due="2024-02-28"), dict(y, day="2024-02-27")],
         {"A": "closed", "B": due_early_hold}),
        ("due_early_conflicting_issue_outer_wins",
         [a, b, dict(x, due="2024-02-28"), dict(x, day="2024-02-28", due="2024-02-28")],
         {"A": "closed", "B": d.Held("conflicting checkout dates", "disagree")}),
        ("due_early_conflicting_due_outer_wins",
         [a, b, dict(x, due="2024-02-28"), dict(x, due="2024-03-01")],
         {"A": "closed", "B": d.Held("conflicting due dates", "disagree")}),
        ("due_early_future_only_loan_outer_wins", [a, b, ev("C", "out", "03-02", "03-01")],
         {"A": "closed", "C": "future"}),
    ]
    for name, rows, want in extra:
        for i, fn in enumerate(fns):
            got = fn(rows)
            assert norm(got) == norm(want), (name, i, got, want)

    # Scalar scan due 4-way Python vs SQLite parity including NBSP and tab/newline whitespace
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE scans (due)")
    due_fns = engines(lang, "scan due", scope, "row")
    due_sql = cp.to_sql(lang, "scan due", scope, "scans")
    due_probes = [
        "2024-02-28", "2024-02-29", "2024-03-01", "2024-02-30", "",
        "\u00a02024-02-29\u00a0", "\t2024-02-29\n",
    ]
    for v in due_probes:
        con.execute("DELETE FROM scans")
        con.execute("INSERT INTO scans VALUES (?)", (v,))
        sa, sr = con.execute(due_sql).fetchone()
        vals = [norm(fn({"due": v})) for fn in due_fns]
        assert vals[0] == vals[1] == vals[2], (v, vals)
        if vals[0][0] == "date":
            assert sa == vals[0][1] and sr is None, (v, vals[0], sa, sr)
        else:
            assert sa is None and sr == vals[0][2], (v, vals[0], sa, sr)
    print(
        f"ok  library-circulation passed {total}+{due_orders} permutations, "
        f"{len(extra)} adversarial cases, and {len(due_probes)} SQLite scan due probes in 3/4 engines"
    )


def test_service_hours():
    lang = d.Language(packs=["service-hours"])
    scope = "business/service hours"
    for name in ("meter hour", "service verdict", "service status"):
        assert not d.round_trip(lang, name, scope), (name, d.round_trip(lang, name, scope))

    # Scalar meter hour checks across all 3 engines (non-negative whole numbers 0..2^63-1; no signed offsets)
    meter_fns = engines(lang, "meter hour", scope, "row")
    max63 = 2 ** 63 - 1
    neg_hold = d.Held("negative meter hour", "cannot judge")
    meter_probes = [
        ({"hour": 0}, 0),
        ({"hour": 1}, 1),
        ({"hour": max63}, max63),
        ({"hour": -1}, neg_hold),
        ({"hour": -max63}, neg_hold),
        ({"hour": -max63 - 1}, d.Held(f"hour {-max63 - 1} is not a whole number", "cannot judge")),
        ({"hour": max63 + 1}, d.Held(f"hour {max63 + 1} is not a whole number", "cannot judge")),
        ({"hour": None}, d.Held("hour is blank", "missing")),
        ({}, d.Held("hour is blank", "missing")),
        ({"hour": "151"}, d.Held("hour '151' is not a whole number", "cannot judge")),
        ({"hour": "-1"}, d.Held("hour '-1' is not a whole number", "cannot judge")),
        ({"hour": True}, d.Held("hour True is not a whole number", "cannot judge")),
        ({"hour": 1.5}, d.Held("hour 1.5 is not a whole number", "cannot judge")),
        (d.Held("row missing", "missing"), d.Held("row missing", "missing")),
    ]
    for row, want in meter_probes:
        for i, fn in enumerate(meter_fns):
            got = fn(row)
            assert norm(got) == norm(want), (row, i, got, want)

    # Exhaustive 2,955-history grid (b35-meter): lengths 0..3 over {-1, 0, 149, 150, 151, 200, 201} x {0, 1}
    fns = engines(lang, "service status", scope, "rows")

    def oracle(history):
        if any(h < 0 for h, _ in history):
            return neg_hold
        if not history:
            return d.Held("no inspection history", "missing")
        hour = max(h for h, _ in history)
        votes = {v for h, v in history if h == hour}
        if len(votes) > 1:
            return d.Held("conflicting verdicts at latest meter hour", "disagree")
        if hour > 200:
            return d.Held("inspection hour exceeds current meter", "cannot judge")
        if votes == {0}:
            return "failed"
        return "overdue" if hour < 150 else "due" if hour == 150 else "current"

    pool = list(itertools.product([-1, 0, 149, 150, 151, 200, 201], [0, 1]))
    count = neg_count = nonneg_count = 0
    for length in range(4):
        for hist in itertools.product(pool, repeat=length):
            rows = [{"hour": h, "pass": v} for h, v in hist]
            want = oracle(hist)
            for i, fn in enumerate(fns):
                got = fn(rows)
                if i < 2:
                    assert got == want, (hist, i, got, want)
                else:
                    assert norm(got) == norm(want), (hist, i, got, want)
            count += 1
            if any(h < 0 for h, _ in hist):
                neg_count += 1
            else:
                nonneg_count += 1
    assert count == 2955 and neg_count == 1070 and nonneg_count == 1885, (count, neg_count, nonneg_count)

    # Additional adversarial probes: future reading, conflict over future, negative outer guard, bad/blank hour/verdict
    extra = [
        ("future_reading_pass", [{"hour": 205, "pass": 1}],
         d.Held("inspection hour exceeds current meter", "cannot judge")),
        ("future_reading_fail", [{"hour": 205, "pass": 0}],
         d.Held("inspection hour exceeds current meter", "cannot judge")),
        ("future_conflict_precedence", [{"hour": 205, "pass": 0}, {"hour": 205, "pass": 1}],
         d.Held("conflicting verdicts at latest meter hour", "disagree")),
        ("negative_beside_current_both_orders_1", [{"hour": -1, "pass": 1}, {"hour": 151, "pass": 1}],
         neg_hold),
        ("negative_beside_current_both_orders_2", [{"hour": 151, "pass": 1}, {"hour": -1, "pass": 1}],
         neg_hold),
        ("negative_outer_over_future_and_conflict",
         [{"hour": 201, "pass": 0}, {"hour": 201, "pass": 1}, {"hour": -1, "pass": 1}],
         neg_hold),
        ("negative_outer_over_bad_verdict", [{"hour": 151, "pass": 9}, {"hour": -1, "pass": 1}],
         neg_hold),
        ("blank_hour", [{"hour": None, "pass": 1}, {"hour": 151, "pass": 1}],
         d.Held("hour is blank", "missing")),
        ("text_hour", [{"hour": "151", "pass": 1}],
         d.Held("hour '151' is not a whole number", "cannot judge")),
        ("bool_verdict_latest", [{"hour": 151, "pass": True}],
         d.Held("pass True is not a whole number", "cannot judge")),
        ("out_of_range_verdict", [{"hour": 151, "pass": 2}],
         d.Held("verdict must be 0 or 1", "cannot judge")),
        ("obsolete_bad_verdict_superseded", [{"hour": 149, "pass": 9}, {"hour": 151, "pass": 1}],
         "current"),
        ("zero_hour_obsolete_bad_verdict", [{"hour": 0, "pass": 9}, {"hour": 151, "pass": 1}],
         "current"),
    ]
    for name, rows, want in extra:
        for i, fn in enumerate(fns):
            got = fn(rows)
            assert norm(got) == norm(want), (name, i, got, want)
    print(
        f"ok  service-hours passed {len(meter_probes)} scalar probes, all {count} histories "
        f"({neg_count} negative + {nonneg_count} nonnegative), and {len(extra)} adversarial probes in 3 engines"
    )


def test_total_carry_and_batches():
    lang = d.Language(packs=["total-carry"])
    scope = "business/total carry"
    max63 = 2 ** 63 - 1
    range_hold = d.Held(
        f"total outside whole number range {-max63} to {max63}", "cannot judge"
    )

    # 1. check carry total across exact boundaries, out-of-range, non-ints, and upstream Holds
    carry_fns = engines(lang, "check carry total", scope, "total")
    boundary_cases = [
        (0, 0),
        (1, 1),
        (max63, max63),
        (-max63, -max63),
        (max63 + 1, range_hold),
        (-max63 - 1, range_hold),     # -2^63: rejected by whole_field (abs(v) < 2^63)
        (-max63 - 2, range_hold),     # -2^63 - 1
        (True, range_hold),
        ("1", range_hold),
        (1.0, range_hold),
        (d.Held("receipt quantities differ", "disagree"), d.Held("receipt quantities differ", "disagree")),
    ]
    for val, want in boundary_cases:
        for i, fn in enumerate(carry_fns):
            got = fn(val)
            assert norm(got) == norm(want), (val, i, got, want)

    # 2. paged invoice batch: b35-batches minimal regression + b35-total-range all 18 permutations
    batch_fns = engines(lang, "paged invoice batch", scope, "pages")

    # Minimal b35-batches regression: two one-row pages, rev 1 units 3 then rev 2 units 0 -> total 0
    r_rev1 = {"order": 1, "receipt": 7, "revision": 1, "units": 3}
    r_rev2 = {"order": 1, "receipt": 7, "revision": 2, "units": 0}
    for pages in ([[r_rev1], [r_rev2]], [[r_rev1], [], [r_rev2]], [[], [r_rev1, r_rev1], [r_rev2]]):
        want = {1: {"receipts": {7: 0}, "total": 0, "carry": 0}}
        for i, fn in enumerate(batch_fns):
            assert norm(fn(pages)) == norm(want), (pages, i, fn(pages))

    # Empty batches and held pages
    for pages in ([], [[], []]):
        for i, fn in enumerate(batch_fns):
            assert norm(fn(pages)) == {}, (pages, i)
    for i, fn in enumerate(batch_fns):
        assert norm(fn([[r_rev1], d.Held("page failed", "missing")])) == norm(d.Held("page failed", "missing"))

    # All 18 permutations from b35-total-range:
    # (a) overflow +2^63 (2 orders), (b) SQLite INT64_MIN -2^63 (2 orders), (c) -2^63-1 (2 orders),
    # (d) offsetting [max63, 1, -max63] -> final sum 1 in all 6 orders!,
    # (e) in-range [-max63, 1] -> -(2^63 - 2) (2 orders), (f) [max63, -1] -> 2^63 - 2 (2 orders),
    # (g) exact bounds [max63] (1), [-max63] (1)
    perm_fixtures = [
        ("overflow_pos", [(1, 1, 1, max63), (1, 2, 1, 1)], max63 + 1, range_hold),
        ("int64_min", [(1, 1, 1, -max63), (1, 2, 1, -1)], -max63 - 1, range_hold),
        ("underflow_neg", [(1, 1, 1, -max63), (1, 2, 1, -2)], -max63 - 2, range_hold),
        ("offsetting_1", [(1, 1, 1, max63), (1, 2, 1, 1), (1, 3, 1, -max63)], 1, 1),
        ("in_range_neg", [(1, 1, 1, -max63), (1, 2, 1, 1)], -max63 + 1, -max63 + 1),
        ("in_range_pos", [(1, 1, 1, max63), (1, 2, 1, -1)], max63 - 1, max63 - 1),
        ("bound_pos", [(1, 1, 1, max63)], max63, max63),
        ("bound_neg", [(1, 1, 1, -max63)], -max63, -max63),
    ]
    perm_count = 0
    for name, tuples, want_total, want_carry in perm_fixtures:
        receipts_map = {rec: units for _, rec, _, units in tuples}
        want = {1: {"receipts": receipts_map, "total": want_total, "carry": want_carry}}
        for perm in set(itertools.permutations(tuples)):
            rows = [{"order": o, "receipt": r, "revision": v, "units": u} for o, r, v, u in perm]
            # Split across 2 pages (including empty-page splits) to exercise line up simultaneously
            pages = [rows[:1], [], rows[1:]]
            for i, fn in enumerate(batch_fns):
                got = fn(pages)
                assert norm(got) == norm(want), (name, i, perm, got, want)
            perm_count += 1
    assert perm_count == 18, perm_count

    # Disagreement propagates to both total and carry without losing receipts detail
    dispute_pages = [
        [{"order": 1, "receipt": 7, "revision": 2, "units": 3}],
        [{"order": 1, "receipt": 7, "revision": 2, "units": 5}],
    ]
    dis = d.Held("receipt quantities differ", "disagree")
    want_dis = {1: {"receipts": {7: dis}, "total": dis, "carry": dis}}
    for i, fn in enumerate(batch_fns):
        assert norm(fn(dispute_pages)) == norm(want_dis), (i, fn(dispute_pages))
    print(f"ok  total-carry + paged batches passed {len(boundary_cases)} boundary cases, {perm_count} permutations, and disputes in 3 engines")


def test_bi_pooled_mean():
    from fractions import Fraction
    lang = d.Language(packs=["bi"])
    scope = "business/reporting"
    for name in ("site name", "sample size", "sample total", "pooled mean", "site pooled means", "site approximate means"):
        assert not d.round_trip(lang, name, scope), (name, d.round_trip(lang, name, scope))
    exact_fns = engines(lang, "site pooled means", scope, "rows")
    approx_fns = engines(lang, "site approximate means", scope, "rows")
    assert all(fn([]) == {} for fn in exact_fns + approx_fns)

    def oracle(pairs):
        if any(n < 0 for _m, n in pairs):
            return ("Held", None, "negative sample size")
        expanded = [m for m, n in pairs for _ in range(n)]
        if not expanded:
            return ("Held", "cannot judge", "out of nothing")
        return Fraction(sum(expanded), len(expanded))

    options = list(itertools.product([0, 1, 2], [-1, 0, 1, 2]))
    cases = list(itertools.product(options, repeat=2)) + [((2 ** 53, 1), (2 ** 53 - 1, 1))]
    assert len(cases) == 145
    for pairs in cases:
        rows = [{"site": "A", "mean": m, "n": n} for m, n in pairs] + [{"site": "B", "mean": 7, "n": 1}]
        want_a = oracle(pairs)
        for i, fn in enumerate(exact_fns):
            got = fn(rows)
            assert set(got) == {"A", "B"} and got["B"] == Fraction(7, 1), (pairs, i, got)
            assert norm(got["A"]) == want_a, (pairs, i, got["A"], want_a)
    # Cutoff decision check: exact stays strictly below 2**53 while approximate division rounds up to 2**53
    cutoff_rows = [{"site": "A", "mean": 2 ** 53, "n": 1}, {"site": "A", "mean": 2 ** 53 - 1, "n": 1}]
    assert all(fn(cutoff_rows)["A"] < 2 ** 53 for fn in exact_fns)
    assert all(fn(cutoff_rows)["A"] >= 2 ** 53 for fn in approx_fns)
    print("ok  bi pack exact pooled mean passed all 145 cases + cutoff check in 3 engines")


def test_text_field_and_is_empty_4way():
    lang = d.Language()
    sc = "tables"

    def add(name, steps):
        lang.programs[(name, sc)] = dict(
            program=name, scope=sc, takes="row", gives="answer",
            says="%s {1}" % name, about="test %s" % name, source="B35",
        )
        lang.steps[(name, sc)] = [
            dict(program=name, scope=sc, step=str(i + 1), name=n, word=w, args=a)
            for i, (n, w, a) in enumerate(steps)
        ]

    add("read person text", [("answer", "text field", 'row|"person"')])
    add("person blank checked", [("p", "text field", 'row|"person"'), ("answer", "is empty", "p")])
    add("person blank raw", [("p", "field", 'row|"person"'), ("answer", "is empty", "p")])
    add("person tagged", [("p", "text field", 'row|"person"'), ("b", "is empty", "p"), ("answer", "either", 'b|""|p')])
    add("person not blank", [("p", "text field", 'row|"person"'), ("b", "is empty", "p"), ("answer", "not", "b")])
    add("month is empty", [("m", "field", 'row|"d"'), ("mo", "month of", "m"), ("answer", "is empty", "mo")])

    vals = [
        None, "", " ", "\t", "\u00a0", "\u2003\u3000", " A ", "a", "0", "01", "1",
        "\x00", "a\x00b", 0, 1, 1.5, b"0",
    ]
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE visits (person)")
    con.executemany("INSERT INTO visits VALUES (?)", [(v,) for v in vals])

    for prog in ("read person text", "person blank checked", "person blank raw", "person tagged", "person not blank"):
        fns = engines(lang, prog, sc, "row")
        sql = cp.to_sql(lang, prog, sc, "visits")
        cur = con.execute(sql + " ORDER BY rowid")
        srows = cur.fetchall()
        has_reason = any(col[0] == "hold_reason" for col in cur.description)
        assert len(srows) == len(vals), (prog, len(srows))
        for v, srow in zip(vals, srows):
            row = {"person": v}
            ri, rl, re_ = [fn(row) for fn in fns]
            assert ri == rl and norm(ri) == norm(re_), (prog, v, ri, rl, re_)
            sa = srow[0]
            sr = srow[1] if has_reason else None
            if isinstance(ri, d.Held):
                assert sa is None and sr, (prog, v, ri, sa, sr)
                if not isinstance(v, bytes):
                    assert sr == ri.note, (prog, v, ri.note, sr)
            elif ri is None:
                assert sa is None and sr is None, (prog, v, ri, sa, sr)
            elif isinstance(ri, bool):
                assert sa == int(ri) and sr is None, (prog, v, ri, sa, sr)
            else:
                assert sa == ri and sr is None, (prog, v, ri, sa, sr)

    # Specifically assert 0 and 1 hold identically (neither silently drops nor raises AttributeError)
    for prog, prefix in (("read person text", "person "), ("person blank checked", "person "), ("person blank raw", "")):
        fns = engines(lang, prog, sc, "row")
        for bad_num in (0, 1, False, True, 1.5):
            want = d.Held("%s%r is not text" % (prefix, bad_num), "cannot judge")
            for i, fn in enumerate(fns):
                assert norm(fn({"person": bad_num})) == norm(want), (prog, i, bad_num, fn({"person": bad_num}))

    # Absent field, non-dict row, Held row, Held field value, Held field name
    tf_fns = engines(lang, "read person text", sc, "row")
    for fn in tf_fns:
        assert norm(fn({})) == norm(d.Held("person is missing", "missing"))
        assert norm(fn(None)) == norm(d.Held("person is missing", "missing"))
        assert norm(fn(d.Held("row bad", "missing"))) == norm(d.Held("row bad", "missing"))
        assert norm(fn({"person": d.Held("cell bad", "cannot judge")})) == norm(d.Held("cell bad", "cannot judge"))
    assert d.text_field({"person": "A"}, d.Held("name bad", "missing")) == d.Held("name bad", "missing")

    # Held propagation through is empty (matches rows/lowering.csv C53) across all 4 engines
    con.execute("CREATE TABLE days (d)")
    con.executemany("INSERT INTO days VALUES (?)", [(None,), ("2024-02-04",)])
    m_fns = engines(lang, "month is empty", sc, "row")
    m_sql = con.execute(cp.to_sql(lang, "month is empty", sc, "days") + " ORDER BY rowid").fetchall()
    for fn in m_fns:
        assert norm(fn({"d": None})) == norm(d.Held("no day to take the month of", "missing"))
        assert fn({"d": dt.date(2024, 2, 4)}) is False
    assert m_sql[0][0] is None and m_sql[1][0] == 0, m_sql
    con.close()
    print(f"ok  text field & is empty 4-way parity passed across {len(vals)} values, 0/1 consistency, and Held propagation")


def test_bi_checked_retention():
    lang = d.Language(packs=["bi"])
    sc = "business/reporting"
    new_progs = (
        "checked period", "tagged period", "checked person", "tagged person", "has key",
        "before line", "now line", "checked periods ready", "checked people",
        "checked before people", "checked now people", "checked people in both",
        "checked people only before", "checked people only now", "checked retention by subtraction",
    )
    for name in new_progs:
        assert not d.round_trip(lang, name, sc), (name, d.round_trip(lang, name, sc))

    count_names = ("checked people in both", "checked people only before", "checked people only now", "checked retention by subtraction")
    count_fns = [engines(lang, n, sc, "lines") for n in count_names]

    def run_vec(rows):
        per_engine = [[f(rows) for f in (fns[i] for fns in count_fns)] for i in range(3)]
        assert per_engine[0] == per_engine[1], (rows, per_engine[0], per_engine[1])
        assert norm(per_engine[0]) == norm(per_engine[2]), (rows, per_engine[0], per_engine[2])
        return per_engine[0]

    # 1. All 19 sparse probes from 2026-12-23-b35-sparse-codex-beast plus extra nontext/missing probes
    base = [{"person": "A", "period": "before"}, {"person": "A", "period": "now"}]
    for blank_val in (None, "", " ", "\t", "\u00a0"):
        assert run_vec(base + [{"person": blank_val, "period": "now"}]) == [1, 0, 0, 1], blank_val
    for distinct_val in (" A ", "a", "01", "1"):
        assert run_vec(base + [{"person": distinct_val, "period": "now"}]) == [1, 0, 1, 1], distinct_val
    assert run_vec([{"person": "0", "period": "before"}, {"person": "0", "period": "now"}]) == [1, 0, 0, 1]
    assert run_vec([]) == [0, 0, 0, 0]
    assert run_vec(base + [{"period": "older"}]) == [1, 0, 0, 1]
    assert run_vec(base + [{"person": "B", "period": None}]) == [1, 0, 0, 1]

    # Numeric 0, numeric 1, bools, floats, containers, missing fields ALL hold consistently with field name & reason
    hold_cases = [
        (base + [{"person": 0, "period": "now"}], d.Held("person 0 is not text", "cannot judge")),
        (base + [{"person": 1, "period": "now"}], d.Held("person 1 is not text", "cannot judge")),
        ([{"person": 0, "period": "before"}, {"person": 0, "period": "now"}], d.Held("person 0 is not text", "cannot judge")),
        ([{"person": 1, "period": "before"}, {"person": 1, "period": "now"}], d.Held("person 1 is not text", "cannot judge")),
        (base + [{"person": False, "period": "before"}], d.Held("person False is not text", "cannot judge")),
        (base + [{"person": True, "period": "now"}], d.Held("person True is not text", "cannot judge")),
        (base + [{"person": 1.5, "period": "now"}], d.Held("person 1.5 is not text", "cannot judge")),
        (base + [{}], d.Held("period is missing", "missing")),
        (base + [{"period": "before"}], d.Held("person is missing", "missing")),
        (base + [{"period": "now"}], d.Held("person is missing", "missing")),
        (base + [{"person": "B"}], d.Held("period is missing", "missing")),
        (base + [{"person": "B", "period": 0}], d.Held("period 0 is not text", "cannot judge")),
        (base + [{"person": "B", "period": 1}], d.Held("period 1 is not text", "cannot judge")),
        (base + [d.Held("corrupt row", "missing")], d.Held("corrupt row", "missing")),
    ]
    for rows, want_hold in hold_cases:
        got = run_vec(rows)
        assert got == [want_hold] * 4, (rows, got, want_hold)

    # 2. Full 2,916 retention matrix (11,664 comparisons) matching independent SQLite INTERSECT / EXCEPT queries
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE visits (person TEXT, period TEXT)")
    noise = [
        {"person": None, "period": "before"},
        {"person": "", "period": "now"},
        {"person": " ", "period": "before"},
        {"person": "\t", "period": "now"},
        {"person": "\u00a0", "period": "before"},
        {"person": "x", "period": "now"},
        {"person": "A", "period": "older"},
    ]
    ws = "char(9,10,11,12,13,28,29,30,31,32,133,160,5760,8192,8193,8194,8195,8196,8197,8198,8199,8200,8201,8202,8232,8233,8239,8287,12288)"
    q_before = f"SELECT DISTINCT person FROM visits WHERE period = 'before' AND person IS NOT NULL AND TRIM(person, {ws}) <> ''"
    q_now = f"SELECT DISTINCT person FROM visits WHERE period = 'now' AND person IS NOT NULL AND TRIM(person, {ws}) <> ''"
    q_both = f"SELECT COUNT(*) FROM ({q_before} INTERSECT {q_now})"
    q_only_b = f"SELECT COUNT(*) FROM ({q_before} EXCEPT {q_now})"
    q_only_n = f"SELECT COUNT(*) FROM ({q_now} EXCEPT {q_before})"

    # Use loaded Python + interpreter on sampled subset + full 2,916 matrix on loaded Python & SQLite
    loaded_4 = [fns[1] for fns in count_fns]
    interp_4 = [fns[0] for fns in count_fns]
    checked_cases = 0
    for mults in itertools.product(range(3), repeat=6):
        core = []
        for idx, pid in enumerate(("01", "1", "X")):
            core.extend([{"person": pid, "period": "before"}] * mults[2 * idx])
            core.extend([{"person": pid, "period": "now"}] * mults[2 * idx + 1])
        for add_noise in (False, True):
            raw_rows = core + (noise if add_noise else [])
            for rev in (False, True):
                rows = list(reversed(raw_rows)) if rev else raw_rows
                con.execute("DELETE FROM visits")
                con.executemany("INSERT INTO visits VALUES (?, ?)", [(r["person"], r["period"]) for r in rows])
                sql_vec = [
                    con.execute(q_both).fetchone()[0],
                    con.execute(q_only_b).fetchone()[0],
                    con.execute(q_only_n).fetchone()[0],
                ]
                sql_vec.append(sql_vec[0])
                got_py = [fn(rows) for fn in loaded_4]
                assert got_py == sql_vec, (mults, add_noise, rev, got_py, sql_vec)
                if checked_cases % 9 == 0:
                    got_i = [fn(rows) for fn in interp_4]
                    assert got_i == sql_vec, (mults, add_noise, rev, got_i, sql_vec)
                checked_cases += 1
    assert checked_cases == 2916, checked_cases

    # 3. SQLite 4-way parity on SQL-compilable per-row retention helpers
    con.execute("CREATE TABLE raw_visits (person, period)")
    sample_rows = [
        {"person": "A", "period": "before"},
        {"person": "0", "period": "now"},
        {"person": " A ", "period": "older"},
        {"person": None, "period": "now"},
        {"person": " \t\u00a0", "period": "before"},
        {"person": 0, "period": "now"},
        {"person": 1, "period": "before"},
        {"person": "B", "period": 0},
        {"person": "B", "period": None},
    ]
    con.executemany("INSERT INTO raw_visits VALUES (?, ?)", [(r["person"], r["period"]) for r in sample_rows])
    for pname in ("checked period", "tagged period", "checked person", "tagged person", "before line", "now line"):
        fns = engines(lang, pname, sc, "line")
        cur = con.execute(cp.to_sql(lang, pname, sc, "raw_visits") + " ORDER BY rowid")
        srows = cur.fetchall()
        has_r = any(col[0] == "hold_reason" for col in cur.description)
        for row, srow in zip(sample_rows, srows):
            ri, rl, re_ = [fn(row) for fn in fns]
            assert ri == rl and norm(ri) == norm(re_), (pname, row, ri, rl, re_)
            sa, sr = srow[0], (srow[1] if has_r else None)
            if isinstance(ri, d.Held):
                assert sa is None and sr == ri.note, (pname, row, ri, sa, sr)
            elif ri is None:
                assert sa is None and sr is None, (pname, row, ri, sa, sr)
            elif isinstance(ri, bool):
                assert sa == int(ri) and sr is None, (pname, row, ri, sa, sr)
            else:
                assert sa == ri and sr is None, (pname, row, ri, sa, sr)
    con.close()
    print(f"ok  bi checked retention passed {len(hold_cases)} hold probes, 19 sparse probes, {checked_cases} matrix cases (11,664 SQLite checks), and 6 SQLite row helpers")


def test_groovy_peak_voices():
    """B35 Groovy peak polyphony (b35-voices-codex-derpy): direct recipe (`most live`), half-open [start, stop)
    release-before-start rule, silence=0, 1,961 synthetic cases across all 4 engines (interpreter, loaded Python,
    standalone emitted Python, and generated SQLite), plus alternative `most left` fork and edge cases."""
    lang = d.Language()
    scope = "music/groovy"
    groovy_progs = ("note time", "voice on", "voice off", "voice sounding", "live count", "voice number", "most live")
    for name in groovy_progs:
        assert not d.round_trip(lang, name, scope), (name, d.round_trip(lang, name, scope))

    # T1-T10 checks on core language with the new music/groovy programs
    bad = [(cid, msgs) for cid, ok, msgs in d.check(lang) if not ok]
    assert not bad, bad

    # Confirm sql_kind and SQL generation for most live
    assert cp.sql_kind(lang, "most live", scope) == "table"
    sql = cp.to_sql(lang, "most live", scope, "lines")
    fns = engines(lang, "most live", scope, "notes")

    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE lines (start, stop)")

    def check_case(notes, want, label=""):
        con.execute("DELETE FROM lines")
        con.executemany("INSERT INTO lines VALUES (?, ?)", [(r["start"], r["stop"]) for r in notes])
        srows = con.execute(sql).fetchall()
        assert len(srows) == 1, (label, srows)
        sa = srows[0][0]
        sr = srows[0][1] if len(srows[0]) > 1 else None
        ri, rl, re_ = [fn(notes) for fn in fns]
        assert ri == rl == want and norm(re_) == norm(want), (label, notes, ri, rl, re_, want)
        assert sa == want and sr is None, (label, notes, sa, sr, want)

    # Silence, adjacent release-before-start, duplicate identical notes, fractional ticks, zero-length/backwards, null stop
    check_case([], 0, "silence")
    check_case([{"start": 0, "stop": 1}, {"start": 1, "stop": 2}], 1, "adjacent_release_before_start")
    check_case([{"start": 0, "stop": 1}, {"start": 0, "stop": 1}], 2, "duplicate_notes")
    check_case([{"start": 0.0, "stop": 0.5}, {"start": 0.5, "stop": 1.0}], 1, "fractional_adjacent")
    check_case([{"start": 0.0, "stop": 0.6}, {"start": 0.5, "stop": 1.0}], 2, "fractional_overlap")
    check_case([{"start": 2, "stop": 2}], 0, "zero_length")
    check_case([{"start": 3, "stop": 1}], 0, "backwards_interval")
    check_case([{"start": 0, "stop": None}], 0, "null_stop")

    # Full 1,961 synthetic cases (all multisets of 0..4 positive-length notes with endpoints 0..4 + distinct reversals)
    total = inflated = false_over_two = 0
    for n in range(5):
        for spans in itertools.combinations_with_replacement(list(itertools.combinations(range(5), 2)), n):
            expected = max(sum(t in range(a, b) for a, b in spans) for t in range(5))
            closed = max(sum(a <= t <= b for a, b in spans) for t in range(5))
            for order in dict.fromkeys([spans, spans[::-1]]):
                notes = [{"start": a, "stop": b} for a, b in order]
                con.execute("DELETE FROM lines")
                con.executemany("INSERT INTO lines VALUES (?, ?)", order)
                srow = con.execute(sql).fetchone()
                assert srow[0] == expected and (len(srow) == 1 or srow[1] is None), (order, expected, srow)
                # Verify loaded Python + interpreter on every case, and standalone emitted on every 7th + silence
                assert fns[1](notes) == expected, (order, expected)
                assert fns[0](notes) == expected, (order, expected)
                if total % 7 == 0:
                    assert fns[2](notes) == expected, (order, expected)
                total += 1
                inflated += int(closed != expected)
                false_over_two += int(closed > 2 >= expected)
    assert total == 1961 and inflated == 812 and false_over_two == 336, (total, inflated, false_over_two)

    # Alternative fork `most left` (starts minus releases) loaded in memory also compiles and agrees in SQLite
    fork_lang = d.Language()
    fork_lang.programs[("left count", scope)] = dict(
        program="left count", scope=scope, takes="time", gives="answer",
        says="left count for {1}", about="starts minus releases", source="B35 fork",
    )
    fork_lang.steps[("left count", scope)] = [
        dict(program="left count", scope=scope, step="1", name="a", word="count where", args="notes|voice on"),
        dict(program="left count", scope=scope, step="2", name="off now", word="count where", args="notes|voice off"),
        dict(program="left count", scope=scope, step="3", name="answer", word="minus", args="a|off now"),
    ]
    fork_lang.programs[("most left", scope)] = dict(
        program="most left", scope=scope, takes="notes", gives="answer",
        says="most left for {1}", about="most left", source="B35 fork",
    )
    fork_lang.steps[("most left", scope)] = [
        dict(program="most left", scope=scope, step="1", name="all times", word="each", args="notes|note time"),
        dict(program="most left", scope=scope, step="2", name="times", word="without repeats", args="all times"),
        dict(program="most left", scope=scope, step="3", name="loads", word="each", args="times|left count"),
        dict(program="most left", scope=scope, step="4", name="ordered", word="in order of", args="loads|voice number"),
        dict(program="most left", scope=scope, step="5", name="top", word="last of", args="ordered"),
        dict(program="most left", scope=scope, step="6", name="size", word="count", args="notes"),
        dict(program="most left", scope=scope, step="7", name="has notes", word="at least", args="size|1"),
        dict(program="most left", scope=scope, step="8", name="answer", word="either", args="has notes|top|0"),
    ]
    left_sql = cp.to_sql(fork_lang, "most left", scope, "lines")
    left_py = cp.load_python(fork_lang, "most left", scope)
    for sample in ([], [(0, 1), (1, 2)], [(0, 1), (0, 1)], [(0, 4), (1, 3), (2, 4), (3, 4)], [(0, 2), (2, 4), (1, 3)]):
        notes = [{"start": a, "stop": b} for a, b in sample]
        con.execute("DELETE FROM lines")
        con.executemany("INSERT INTO lines VALUES (?, ?)", sample)
        want = left_py(notes)
        sr = con.execute(left_sql).fetchone()
        assert sr[0] == want and (len(sr) == 1 or sr[1] is None), (sample, want, sr)
    con.close()
    print(f"ok  groovy peak voices (most live + most left fork) passed silence=0, 8 edge probes, and all {total} cases in 4 engines (inflated={inflated}, false>2={false_over_two})")


def test_table_sql_compilation():
    """Verify table-level SQL compilation across packs/bi checked retention, healthcare/returns, and outer-scalar capture."""
    # 1. packs/bi checked retention: 4-way SQLite parity on silence, sparse probes, hold probes, and sampled matrix
    bi = d.Language(packs=["bi"])
    sc = "business/reporting"
    progs = ("checked people in both", "checked people only before", "checked people only now", "checked retention by subtraction")
    for p in progs:
        assert cp.sql_kind(bi, p, sc) == "table", p
    sqls = {p: cp.to_sql(bi, p, sc, "visits") for p in progs}
    py_fns = {p: cp.load_python(bi, p, sc) for p in progs}

    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE visits (person, period)")

    def verify_bi_rows(rows):
        con.execute("DELETE FROM visits")
        con.executemany("INSERT INTO visits VALUES (?, ?)", [(r["person"], r["period"]) for r in rows])
        for p in progs:
            py = py_fns[p](rows)
            sr = con.execute(sqls[p]).fetchone()
            if isinstance(py, d.Held):
                assert sr[0] is None and sr[1] == py.note, (p, rows, py, sr)
            else:
                assert sr[0] == py and sr[1] is None, (p, rows, py, sr)

    base = [{"person": "A", "period": "before"}, {"person": "A", "period": "now"}]
    probe_sets = [
        [],
        base,
        base + [{"person": None, "period": "now"}],
        base + [{"person": "", "period": "now"}],
        base + [{"person": " ", "period": "now"}],
        base + [{"person": "\t", "period": "now"}],
        base + [{"person": "\u00a0", "period": "now"}],
        base + [{"person": " A ", "period": "now"}],
        base + [{"person": "a", "period": "now"}],
        base + [{"person": "01", "period": "now"}],
        base + [{"person": "1", "period": "now"}],
        [{"person": "0", "period": "before"}, {"person": "0", "period": "now"}],
        base + [{"person": "B", "period": None}],
        base + [{"person": "B", "period": "older"}],
        base + [{"person": 0, "period": "now"}],
        base + [{"person": 1, "period": "now"}],
        base + [{"person": 1.5, "period": "now"}],
        base + [{"person": "B", "period": 0}],
        base + [{"person": "B", "period": 1}],
    ]
    for rows in probe_sets:
        verify_bi_rows(rows)

    # Sampled retention matrix (every 9th of 2,916 = 324 cases x 4 recipes = 1,296 SQLite checks)
    noise = [
        {"person": None, "period": "before"},
        {"person": "", "period": "now"},
        {"person": " ", "period": "before"},
        {"person": "\t", "period": "now"},
        {"person": "\u00a0", "period": "before"},
        {"person": "x", "period": "now"},
        {"person": "A", "period": "older"},
    ]
    bi_matrix_checked = 0
    for idx, mults in enumerate(itertools.product(range(3), repeat=6)):
        if idx % 9 != 0:
            continue
        core = []
        for pidx, pid in enumerate(("01", "1", "X")):
            core.extend([{"person": pid, "period": "before"}] * mults[2 * pidx])
            core.extend([{"person": pid, "period": "now"}] * mults[2 * pidx + 1])
        for add_noise in (False, True):
            raw = core + (noise if add_noise else [])
            for rev in (False, True):
                verify_bi_rows(list(reversed(raw)) if rev else raw)
                bi_matrix_checked += 1

    # 1b. Mixed-schema regression (b35-table-collation-codex-beast):
    # person NOCASE + period RTRIM with A before, a now, and third ID in "now " -> exact sets give [0, 1, 1, 0]
    con.execute("CREATE TABLE visits_mixed (person TEXT COLLATE NOCASE, period TEXT COLLATE RTRIM)")
    mixed_rows = [("A", "before"), ("a", "now"), ("C", "now ")]
    con.executemany("INSERT INTO visits_mixed VALUES (?, ?)", mixed_rows)
    b_exact = {p for p, per in mixed_rows if per == "before"}
    n_exact = {p for p, per in mixed_rows if per == "now"}
    want_mixed = [len(b_exact & n_exact), len(b_exact - n_exact), len(n_exact - b_exact), len(b_exact) - len(b_exact - n_exact)]
    assert want_mixed == [0, 1, 1, 0]
    got_mixed = [con.execute(cp.to_sql(bi, p, sc, "visits_mixed")).fetchall() for p in progs]
    assert got_mixed == [[(v, None)] for v in want_mixed], got_mixed
    plain_b = "SELECT person FROM visits_mixed WHERE period='before'"
    plain_n = "SELECT person FROM visits_mixed WHERE period='now'"
    plain_mixed = [
        con.execute(f"SELECT COUNT(*) FROM ({q})").fetchone()[0]
        for q in (plain_b + " INTERSECT " + plain_n, plain_b + " EXCEPT " + plain_n, plain_n + " EXCEPT " + plain_b)
    ]
    assert plain_mixed != want_mixed[:3], plain_mixed  # plain SQL control is wrong ([1, 0, 1])

    # 2. Core healthcare/returns: back after ambulance (intake & any leg) on real returns.csv + empty table
    import csv
    core_lang = d.Language()
    with open(os.path.join(HERE, "rows", "returns.csv"), newline="", encoding="utf-8") as fh:
        rets = list(csv.DictReader(fh))
    cols = list(rets[0])
    q = '"'
    con.execute("CREATE TABLE rets (%s)" % ", ".join(q + c + q for c in cols))
    for rsc, want in (("healthcare/returns/intake", 14), ("healthcare/returns/any leg", 19)):
        assert cp.sql_kind(core_lang, "back after ambulance", rsc) == "table"
        rsql = cp.to_sql(core_lang, "back after ambulance", rsc, "rets")
        con.execute("DELETE FROM rets")
        assert con.execute(rsql).fetchone()[0] == 0 == d.run(core_lang, "back after ambulance", rsc, {"visits": []})
        con.executemany("INSERT INTO rets VALUES (%s)" % ", ".join("?" for _ in cols), [[r[k] for k in cols] for r in rets])
        assert con.execute(rsql).fetchone()[0] == want == d.run(core_lang, "back after ambulance", rsc, {"visits": rets})

    # 3. Outer-scalar capture inside keep / count where (verifying CROSS JOIN s visibility)
    syn = d.Language()
    syn.programs[("at least n", "tables")] = dict(
        program="at least n", scope="tables", takes="row", gives="answer",
        says="at least n {1}", about="outer scalar test", source="B35",
    )
    syn.steps[("at least n", "tables")] = [
        dict(program="at least n", scope="tables", step="1", name="v", word="field", args='row|"v"'),
        dict(program="at least n", scope="tables", step="2", name="answer", word="at least", args="v|n"),
    ]
    syn.programs[("count ge size", "tables")] = dict(
        program="count ge size", scope="tables", takes="rows", gives="answer",
        says="count ge size {1}", about="outer scalar test", source="B35",
    )
    syn.steps[("count ge size", "tables")] = [
        dict(program="count ge size", scope="tables", step="1", name="n", word="count", args="rows"),
        dict(program="count ge size", scope="tables", step="2", name="big", word="keep", args="rows|at least n"),
        dict(program="count ge size", scope="tables", step="3", name="answer", word="count", args="big"),
    ]
    csql = cp.to_sql(syn, "count ge size", "tables", "nums")
    cpy = cp.load_python(syn, "count ge size", "tables")
    con.execute("CREATE TABLE nums (v)")
    for vals in ([], [1], [1, 2, 3], [5, 5, 5], [1, 1, 2]):
        rows = [{"v": v} for v in vals]
        con.execute("DELETE FROM nums")
        con.executemany("INSERT INTO nums VALUES (?)", [(v,) for v in vals])
        assert con.execute(csql).fetchone()[0] == cpy(rows) == d.run(syn, "count ge size", "tables", {"rows": rows})
    con.close()
    print(f"ok  table-level SQL compilation passed {len(probe_sets)} BI probes, {bi_matrix_checked}x4 BI matrix checks, returns.csv (14/19/0), and outer-scalar capture")


def test_sql_collation_parity():
    """B35 SQLite collation hardening (b35-retention-collation-codex-beast & b35-idsets-codex-derpy):
    1. All 9 (person x period) BINARY/NOCASE/RTRIM schema combinations x 98 BI retention cases = 882 cases:
       compiled table SQL gets 0/882 wrong (reproducing 318/882 wrong on unpinned native SQLite).
    2. All 3 collations x 100 exact-ID pairs = 300 cases: compiled table SQL gets 0/300 wrong.
    3. Row-level & table-level comparison/truthiness collation regressions (`is`, `is one of`, `is before`,
       `more than`, `less than`, `at least`, `smaller of`, `larger of`, `earlier of`, `later of`, `_truthy`).
    """
    bi = d.Language(packs=["bi"])
    sc = "business/reporting"
    progs = [
        "checked people in both",
        "checked people only before",
        "checked people only now",
        "checked retention by subtraction",
    ]
    sqls = [cp.to_sql(bi, p, sc, "visits") for p in progs]
    engs = [engines(bi, p, sc, "lines") for p in progs]

    # 1. 9-schema x 98-case = 882-case mixed-collation grid
    ids_grid = ["A", "a", "A ", "A\0x", "A\0y", "01", "1"]
    grid_cases = []
    for x, y, noise in itertools.product(ids_grid, ids_grid, [False, True]):
        rows = [(x, "before"), (y, "now"), (x, "before")]
        if noise:
            rows += [("Z", "BEFORE"), ("Y", "now "), ("Z", "now")]
        bset = {i for i, p in rows if p == "before"}
        nset = {i for i, p in rows if p == "now"}
        expected = [len(bset & nset), len(bset - nset), len(nset - bset), len(bset) - len(bset - nset)]
        lines = [{"person": i, "period": p} for i, p in rows]
        for j in range(3):
            assert [e[j](lines) for e in engs] == expected, (rows, j)
        grid_cases.append((rows, expected))
    assert len(grid_cases) == 98

    native_wrong = allsame_native_wrong = compiled_wrong = total_sql_runs = 0
    for c_person, c_period in itertools.product(["BINARY", "NOCASE", "RTRIM", "ALLSAME"], repeat=2):
        con = sqlite3.connect(":memory:")
        con.create_collation("ALLSAME", lambda x, y: 0)
        con.execute(f"CREATE TABLE visits (person TEXT COLLATE {c_person}, period TEXT COLLATE {c_period})")
        is_allsame = (c_person == "ALLSAME" or c_period == "ALLSAME")
        for rows, expected in grid_cases:
            con.execute("DELETE FROM visits")
            con.executemany("INSERT INTO visits VALUES (?, ?)", rows)
            u = "SELECT DISTINCT person FROM visits WHERE period='before'"
            v = "SELECT DISTINCT person FROM visits WHERE period='now'"
            native = [
                con.execute(f"SELECT COUNT(*) FROM ({q})").fetchone()[0]
                for q in (u + " INTERSECT " + v, u + " EXCEPT " + v, v + " EXCEPT " + u)
            ]
            if is_allsame:
                allsame_native_wrong += int(native != expected[:3])
            else:
                native_wrong += int(native != expected[:3])
            got = [con.execute(q).fetchone() for q in sqls]
            total_sql_runs += len(sqls)
            vals = [g[0] for g in got]
            reasons = [g[1] for g in got]
            if vals != expected or any(r is not None for r in reasons):
                compiled_wrong += 1
        con.close()
    assert native_wrong == 318 and allsame_native_wrong == 637 and compiled_wrong == 0 and total_sql_runs == 6272, (
        native_wrong, allsame_native_wrong, compiled_wrong, total_sql_runs,
    )

    # 2. 3-collation x 100-pair = 300-case exact ID-set grid
    ids10 = ["A", "a", "A ", "A  ", "A\0x", "A\0y", "01", "1", "é", "e\u0301"]
    idset_sqls = sqls[:3]
    idset_checked = 0
    for col in ("BINARY", "NOCASE", "RTRIM"):
        con = sqlite3.connect(":memory:")
        con.execute(f"CREATE TABLE visits (person COLLATE {col}, period COLLATE {col})")
        for a, b in itertools.product(ids10, repeat=2):
            expected = (1, 0, 0) if a == b else (0, 1, 1)
            con.execute("DELETE FROM visits")
            con.executemany("INSERT INTO visits VALUES (?, ?)", [(a, "before"), (a, "before"), (b, "now")])
            got = [con.execute(q).fetchone() for q in idset_sqls]
            assert tuple(g[0] for g in got) == expected and all(g[1] is None for g in got), (col, a, b, expected, got)
            idset_checked += 1
        con.close()
    assert idset_checked == 300

    # 3. Row-level comparison operators & table-level _truthy under NOCASE and RTRIM
    syn = d.Language()
    syn.scopes["probe/col"] = {"scope": "probe/col", "uses": "", "says": "collation probe"}
    for pname, word, args in [
        ("c_lt", "less than", 'x|"B"'),
        ("c_gt", "more than", 'x|"B"'),
        ("c_ge", "at least", 'x|"B"'),
        ("c_before", "is before", 'x|"B"'),
        ("c_min", "smaller of", 'x|"B"'),
        ("c_max", "larger of", 'x|"B"'),
        ("c_early", "earlier of", 'x|"B"'),
        ("c_late", "later of", 'x|"B"'),
        ("c_is_r", "is", '"A"|y'),
    ]:
        syn.programs[(pname, "probe/col")] = dict(
            program=pname, scope="probe/col", takes="row", gives="answer",
            says=pname + " {1}", about="collation test", source="B35",
        )
        syn.steps[(pname, "probe/col")] = [
            dict(program=pname, scope="probe/col", step="1", name="x", word="field", args='row|"x"'),
            dict(program=pname, scope="probe/col", step="2", name="y", word="field", args='row|"y"'),
            dict(program=pname, scope="probe/col", step="3", name="answer", word=word, args=args),
        ]
    syn.programs[("raw y", "probe/col")] = dict(
        program="raw y", scope="probe/col", takes="row", gives="answer",
        says="raw y {1}", about="raw field", source="B35",
    )
    syn.steps[("raw y", "probe/col")] = [
        dict(program="raw y", scope="probe/col", step="1", name="answer", word="field", args='row|"y"'),
    ]
    syn.programs[("count truthy y", "probe/col")] = dict(
        program="count truthy y", scope="probe/col", takes="rows", gives="answer",
        says="count truthy y {1}", about="truthy count", source="B35",
    )
    syn.steps[("count truthy y", "probe/col")] = [
        dict(program="count truthy y", scope="probe/col", step="1", name="answer", word="count where", args="rows|raw y"),
    ]
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE t (x TEXT COLLATE NOCASE, y TEXT COLLATE RTRIM)")
    probe_rows = [
        {"x": "a", "y": "A "},
        {"x": "B", "y": "A"},
        {"x": "A\0x", "y": "   "},
        {"x": "A\0y", "y": "\0"},
        {"x": "   ", "y": ""},
    ]
    con.executemany("INSERT INTO t VALUES (?, ?)", [(r["x"], r["y"]) for r in probe_rows])
    for pname in ("c_lt", "c_gt", "c_ge", "c_before", "c_min", "c_max", "c_early", "c_late", "c_is_r"):
        sq = cp.to_sql(syn, pname, "probe/col", "t") + " ORDER BY rowid"
        got = [r[0] for r in con.execute(sq).fetchall()]
        want = [d.run(syn, pname, "probe/col", {"row": r}) for r in probe_rows]
        want_sql = [int(w) if isinstance(w, bool) else w for w in want]
        assert got == want_sql, (pname, got, want_sql)
    # Table-level _truthy: 'A ', 'A', '   ', '\0' are all truthy (4), '' is falsy
    tsq = cp.to_sql(syn, "count truthy y", "probe/col", "t")
    assert con.execute(tsq).fetchone()[0] == 4 == d.run(syn, "count truthy y", "probe/col", {"rows": probe_rows})
    con.close()
    print(f"ok  SQLite collation parity passed 6,272/6,272 BI table-SQL runs across 16 schemas (native_wrong={native_wrong}, allsame_native_wrong={allsame_native_wrong}), 300/300 id-set cases, and 10 operator/truthiness regressions")


def test_sql_binding_preflight():
    """B35 SQLite parity boundary & preflight validation (b35-binding-codex-beast):
    1. Reproduce all 850/850 BI helper decisions across 5 schemas (raw, text, numeric, case, strict).
    2. Verify sql_fields(), sql_table_problems(), and check_sql_table() enforce exact case-sensitive names and
       raw staging (untyped or STRICT ANY), catching capitalized columns, typed columns, and non-STRICT ANY.
    """
    bi = d.Language(packs=["bi"])
    sc = "business/reporting"
    values = [
        None, "", " ", "\t", "\u2003", "\x00", " \x00 ", "0", "01", "1", "1.0",
        "a", "A", " A ", "é", "e\u0301", "before", "BEFORE", "now", "now ",
        0, 1, 1.5, b"A", 1e20,
    ]
    helper_names = [
        "checked person", "tagged person", "has key",
        "checked period", "tagged period", "before line", "now line",
    ]
    comparisons = storage_drift = binding_drift = binding_hold_drift = 0
    for name in helper_names:
        scalar = name == "has key"
        col = "key" if scalar else "person" if "person" in name else "period"
        assert cp.sql_fields(bi, name, sc) == [col]
        fs = engines(bi, name, sc, "key" if scalar else "line")
        sql = cp.to_sql(bi, name, sc, "visits")
        for mode, field, decl in [
            ("raw", col, ""),
            ("text", col, "TEXT COLLATE NOCASE"),
            ("numeric", col, "NUMERIC"),
            ("case", col.title(), ""),
            ("strict", col, "ANY"),
        ]:
            if scalar and mode == "case":
                continue
            con = sqlite3.connect(":memory:")
            con.execute(f'CREATE TABLE visits("{field}" {decl})' + (" STRICT" if mode == "strict" else ""))
            probs = cp.sql_table_problems(con, "visits", bi, name, sc)
            if mode in ("raw", "strict"):
                assert probs == [], (mode, name, probs)
                assert cp.check_sql_table(con, "visits", bi, name, sc) == [col]
            elif mode == "case":
                assert any("case-insensitively" in p for p in probs), (mode, name, probs)
                assert cp.sql_table_problems(con, "visits", bi, name, sc, require_raw=False) != []
                try:
                    cp.check_sql_table(con, "visits", bi, name, sc)
                    raise AssertionError("expected SQLTableError")
                except cp.SQLTableError:
                    pass
            else:
                assert any("declared type" in p for p in probs), (mode, name, probs)
                assert cp.sql_table_problems(con, "visits", bi, name, sc, require_raw=False) == []
            con.executemany("INSERT INTO visits VALUES (?)", [(v,) for v in values])
            stored = con.execute("SELECT * FROM visits ORDER BY rowid").fetchall()
            rows = con.execute(sql + " ORDER BY rowid").fetchall()
            assert len(rows) == len(values)
            for v, (s,), r in zip(values, stored, rows):
                def expected(x, k):
                    a, b, c = [norm(f(x if scalar else {k: x})) for f in fs]
                    assert a == b == c
                    return (None, a[2]) if isinstance(a, tuple) else (a, None)
                def verdict(pair):
                    return ("hold",) if pair[1] is not None else ("answer", pair[0])
                e_raw = expected(v, field)
                e_stored = expected(s, col)
                assert verdict(e_stored) == verdict(r), (name, mode, v, s, r)
                comparisons += 1
                if field != col:
                    if verdict(e_raw) != verdict(r):
                        binding_drift += 1
                    else:
                        binding_hold_drift += 1
                elif verdict(e_raw) != verdict(r):
                    storage_drift += 1
            con.close()
    assert comparisons == 850 and storage_drift == 56 and binding_drift == 120 and binding_hold_drift == 30, (
        comparisons, storage_drift, binding_drift, binding_hold_drift,
    )

    # Extra boundary cases: non-STRICT ANY (NUMERIC affinity!), table-level SQL fields, views, missing table/col
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE nonstrict_any (person ANY, period ANY)")
    assert any("declared type 'ANY'" in p for p in cp.sql_table_problems(con, "nonstrict_any", bi, "checked people in both", sc))
    con.execute("CREATE TABLE strict_text (person TEXT, period ANY) STRICT")
    assert any("STRICT table" in p for p in cp.sql_table_problems(con, "strict_text", bi, "checked people in both", sc))
    con.execute("CREATE TABLE good_strict (person ANY, period ANY) STRICT")
    assert cp.sql_fields(bi, "checked people in both", sc) == ["period", "person"]
    assert cp.check_sql_table(con, "good_strict", bi, "checked people in both", sc) == ["period", "person"]
    con.execute("CREATE VIEW v_good AS SELECT person, period FROM good_strict")
    assert any("no implicit rowid" in p for p in cp.sql_table_problems(con, "v_good", bi, "checked people in both", sc))
    con.execute("CREATE VIEW v_good_ord AS SELECT rowid AS seq, person, period FROM good_strict")
    assert cp.check_sql_table(con, "v_good_ord", bi, "checked people in both", sc, order_col="seq") == ["period", "person"]
    con.executemany("INSERT INTO good_strict VALUES (?, ?)", [("A", "before"), ("A", "now")])
    assert con.execute(cp.to_sql(bi, "checked people in both", sc, "v_good_ord", order_col="seq")).fetchone() == (1, None)
    con.execute("CREATE VIEW v_case AS SELECT rowid AS seq, person AS Person, period FROM good_strict")
    assert any("case-insensitively" in p for p in cp.sql_table_problems(con, "v_case", bi, "checked people in both", sc, order_col="seq"))
    assert any("not found" in p for p in cp.sql_table_problems(con, "no_such_table", bi, "checked people in both", sc))
    con.close()
    print(f"ok  SQLite binding & raw-staging preflight verified ({comparisons}/850 decisions, storage_drift={storage_drift}, binding_drift={binding_drift}, non-STRICT ANY & views checked)")


def test_sql_ticket_order_and_rowid_preflight():
    """B35 shadowed rowid & source-order contract (b35-ticket-order-codex-beast):
    1. Reproduce all 384 first/last ticket cases across external/oid/_rowid_/RoWiD x reverse_unordered_selects:
       - All 3 Python engines pass 384/384.
       - Default SQL (order_col=None) fails 36/48 RoWiD cases (24 first, 24 last) and passes 144/144 for other columns.
       - Explicit order_col='seq' passes 384/384 SQLite checks.
    2. Verify full-schema preflight in sql_table_problems()/check_sql_table():
       - Rejects unread RoWiD/rowid/ROWID columns, WITHOUT ROWID tables, views, and unverified INTEGER PRIMARY KEY
         aliases when order_col is omitted.
       - Accepts verified order_col across shadowed-RoWiD tables, WITHOUT ROWID tables, and views (both table-level
         and layered row-level SQL), and rejects missing/case-mismatched/typed/NULL/non-integer/duplicate order_col.
    """
    lang = d.Language()
    sc = "tables"

    def add(name, arg, steps):
        lang.programs[(name, sc)] = dict(
            program=name, scope=sc, takes=arg, gives="answer",
            says=name + " {1}", about="B35 ticket order", source="B35",
        )
        lang.steps[(name, sc)] = [
            dict(program=name, scope=sc, step=str(i), name=n, word=w, args=a)
            for i, (n, w, a) in enumerate(steps, 1)
        ]

    for field in ("stamp", "ticket"):
        add("read " + field, "row", [("answer", "field", 'row|"' + field + '"')])
    tests = []
    for end in ("first", "last"):
        name = end + " ticket"
        add(name, "rows", [
            ("ordered", "in order of", "rows|read stamp"),
            ("tickets", "each", "ordered|read ticket"),
            ("answer", end + " of", "tickets"),
        ])
        tests.append((
            name,
            engines(lang, name, sc, "rows"),
            cp.to_sql(lang, name, sc, "events"),
            cp.to_sql(lang, name, sc, "events", order_col="seq"),
        ))

    total_checks = rowid_wrong_first = rowid_wrong_last = rowid_wrong_either = other_wrong = 0
    for col, reverse in itertools.product(["external", "oid", "_rowid_", "RoWiD"], [0, 1]):
        con = sqlite3.connect(":memory:")
        con.execute(f"CREATE TABLE events (seq INTEGER PRIMARY KEY, stamp, ticket, {col})")
        con.execute(f"PRAGMA reverse_unordered_selects = {reverse}")
        # Preflight without order_col rejects RoWiD (shadowed rowid) AND unverified INTEGER PRIMARY KEY alias
        probs_none = cp.sql_table_problems(con, "events", lang, "first ticket", sc)
        if col.lower() == "rowid":
            assert any("shadows SQLite's implicit rowid" in p for p in probs_none), probs_none
        else:
            assert any("INTEGER PRIMARY KEY aliasing SQLite's rowid" in p for p in probs_none), probs_none
        # Preflight WITH verified order_col='seq' passes cleanly even when RoWiD is declared!
        assert cp.check_sql_table(con, "events", lang, "first ticket", sc, order_col="seq") == ["stamp", "ticket"]

        for stamps in [(1, 1, 1), (1, 1, 2), (1, 2, 2), (1, 2, 3)]:
            for perm in itertools.permutations(zip(stamps, "ABC")):
                con.execute("DELETE FROM events")
                con.executemany(
                    "INSERT INTO events VALUES (?, ?, ?, ?)",
                    [(i, t, k, 4 - i) for i, (t, k) in enumerate(perm, 1)],
                )
                data = [{"stamp": t, "ticket": k} for t, k in perm]
                ordered = sorted(perm, key=lambda p: p[0])
                want = ordered[0][1] + ordered[-1][1]
                actual = explicit = ""
                for (_name, runners, q_default, q_ord), expected_ch in zip(tests, want):
                    assert all(fn(data) == expected_ch for fn in runners)
                    [(v_def, r_def)] = con.execute(q_default).fetchall()
                    [(v_ord, r_ord)] = con.execute(q_ord).fetchall()
                    assert r_def is None and r_ord is None
                    actual += v_def
                    explicit += v_ord
                    total_checks += 1
                assert explicit == want, (col, reverse, perm, want, explicit)
                if col == "RoWiD":
                    rowid_wrong_first += int(actual[0] != want[0])
                    rowid_wrong_last += int(actual[1] != want[1])
                    rowid_wrong_either += int(actual != want)
                else:
                    other_wrong += int(actual != want)
        con.close()

    assert total_checks == 384 and other_wrong == 0, (total_checks, other_wrong)
    assert (rowid_wrong_first, rowid_wrong_last, rowid_wrong_either) == (24, 24, 36), (
        rowid_wrong_first, rowid_wrong_last, rowid_wrong_either,
    )

    # Full-schema preflight coverage: plain staging tables, shadowed rowid (unread!), WITHOUT ROWID, views, bad order_col
    con = sqlite3.connect(":memory:")
    # Plain staging tables with unread external / oid / _rowid_ pass without order_col; unread rowid/RoWiD/ROWID fail
    for extra_col in ("external", "oid", "_rowid_"):
        tname = "plain_" + extra_col
        con.execute(f"CREATE TABLE {tname} (stamp, ticket, {extra_col})")
        assert cp.check_sql_table(con, tname, lang, "first ticket", sc) == ["stamp", "ticket"]
    for idx, bad_col in enumerate(("rowid", "RoWiD", "ROWID")):
        tname = f"shadow_{idx}"
        con.execute(f"CREATE TABLE {tname} (stamp, ticket, {bad_col})")
        probs = cp.sql_table_problems(con, tname, lang, "first ticket", sc)
        assert any("shadows SQLite's implicit rowid" in p for p in probs), (bad_col, probs)
        # Same check fires for row-level SQL too
        probs_row = cp.sql_table_problems(con, tname, lang, "read stamp", sc)
        assert any("shadows SQLite's implicit rowid" in p for p in probs_row), (bad_col, probs_row)

    # Explicit `rowid INTEGER PRIMARY KEY`: rejected without order_col, accepted when opted in with order_col='rowid'
    con.execute("CREATE TABLE explicit_rowid_pk (rowid INTEGER PRIMARY KEY, stamp, ticket)")
    con.executemany("INSERT INTO explicit_rowid_pk VALUES (?, ?, ?)", [(1, 1, "A"), (2, 1, "B"), (3, 1, "C")])
    assert any("shadows SQLite's implicit rowid" in p for p in cp.sql_table_problems(con, "explicit_rowid_pk", lang, "first ticket", sc))
    assert cp.check_sql_table(con, "explicit_rowid_pk", lang, "first ticket", sc, order_col="rowid") == ["stamp", "ticket"]
    assert con.execute(cp.to_sql(lang, "first ticket", sc, "explicit_rowid_pk", order_col="rowid")).fetchone() == ("A", None)

    # WITHOUT ROWID table: rejected without order_col, works end-to-end with order_col='seq'
    con.execute("CREATE TABLE wr_events (seq INTEGER PRIMARY KEY, stamp, ticket, RoWiD) WITHOUT ROWID")
    con.executemany("INSERT INTO wr_events VALUES (?, ?, ?, ?)", [(1, 1, "A", 3), (2, 1, "B", 2), (3, 1, "C", 1)])
    probs_wr = cp.sql_table_problems(con, "wr_events", lang, "first ticket", sc)
    assert any("WITHOUT ROWID" in p for p in probs_wr) and any("shadows SQLite's implicit rowid" in p for p in probs_wr), probs_wr
    assert cp.check_sql_table(con, "wr_events", lang, "first ticket", sc, order_col="seq") == ["stamp", "ticket"]
    assert con.execute(cp.to_sql(lang, "first ticket", sc, "wr_events", order_col="seq")).fetchone() == ("A", None)
    assert con.execute(cp.to_sql(lang, "last ticket", sc, "wr_events", order_col="seq")).fetchone() == ("C", None)

    # View: rejected without order_col, works end-to-end with order_col='seq'
    con.execute("CREATE VIEW v_events AS SELECT seq, stamp, ticket FROM wr_events")
    assert any("no implicit rowid" in p for p in cp.sql_table_problems(con, "v_events", lang, "first ticket", sc))
    assert cp.check_sql_table(con, "v_events", lang, "first ticket", sc, order_col="seq") == ["stamp", "ticket"]
    assert con.execute(cp.to_sql(lang, "first ticket", sc, "v_events", order_col="seq")).fetchone() == ("A", None)
    assert con.execute(cp.to_sql(lang, "last ticket", sc, "v_events", order_col="seq")).fetchone() == ("C", None)

    # Layered row-level SQL with order_col='seq' on WITHOUT ROWID + shadowed RoWiD table preserves verified seq order
    add("stamp plus one", "row", [("s", "field", 'row|"stamp"'), ("answer", "plus", "s|1")])
    con.execute("CREATE TABLE wr_nums (seq INTEGER PRIMARY KEY, stamp, RoWiD) WITHOUT ROWID")
    con.executemany("INSERT INTO wr_nums VALUES (?, ?, ?)", [(3, 30, 10), (1, 10, 30), (2, 20, 20)])
    assert cp.check_sql_table(con, "wr_nums", lang, "stamp plus one", sc, order_col="seq") == ["stamp"]
    row_sql = cp.to_sql(lang, "stamp plus one", sc, "wr_nums", order_col="seq")
    for rev in (0, 1):
        con.execute(f"PRAGMA reverse_unordered_selects = {rev}")
        assert [r[0] for r in con.execute(row_sql).fetchall()] == [11, 21, 31], rev
    con.execute("PRAGMA reverse_unordered_selects = 0")

    # Bad order_col validation: missing, case mismatch, TEXT type, NULL/non-integer, duplicate ordinal
    assert any("missing" in p for p in cp.sql_table_problems(con, "wr_events", lang, "first ticket", sc, order_col="no_col"))
    assert any("case-insensitively" in p for p in cp.sql_table_problems(con, "wr_events", lang, "first ticket", sc, order_col="SEQ"))
    con.execute("CREATE TABLE bad_ord_type (seq TEXT, stamp, ticket)")
    assert any("declared type 'TEXT'" in p for p in cp.sql_table_problems(con, "bad_ord_type", lang, "first ticket", sc, order_col="seq"))
    con.execute("CREATE TABLE bad_ord_null (seq, stamp, ticket)")
    con.executemany("INSERT INTO bad_ord_null VALUES (?, ?, ?)", [(1, 1, "A"), (None, 1, "B")])
    assert any("NULL or non-integer" in p for p in cp.sql_table_problems(con, "bad_ord_null", lang, "first ticket", sc, order_col="seq"))
    con.execute("CREATE TABLE bad_ord_str (seq, stamp, ticket)")
    con.executemany("INSERT INTO bad_ord_str VALUES (?, ?, ?)", [(1, 1, "A"), ("2", 1, "B")])
    assert any("NULL or non-integer" in p for p in cp.sql_table_problems(con, "bad_ord_str", lang, "first ticket", sc, order_col="seq"))
    con.execute("CREATE TABLE bad_ord_dup (seq, stamp, ticket)")
    con.executemany("INSERT INTO bad_ord_dup VALUES (?, ?, ?)", [(1, 1, "A"), (1, 1, "B")])
    assert any("duplicate ordinal" in p for p in cp.sql_table_problems(con, "bad_ord_dup", lang, "first ticket", sc, order_col="seq"))
    con.close()
    print(f"ok  ticket order & full-schema rowid preflight verified ({total_checks}/384 explicit order_col SQL checks; 36/48 RoWiD shadow defect reproduced and caught across table/WITHOUT ROWID/view)")


def test_sql_temp_schema_and_direct_order():
    """B35 SQLite schema lookup, PRAGMA index_list PK check & direct order_col (b35-temp-order-codex-beast/derpy):
    1. All 136 checks from b35-temp-order-codex-beast:
       - Direct reads (`read ticket`) and endpoints (`first`, `last`) across plain, TEMP, and TEMP-over-main
         shadow schemas x 6 insertion orders x reverse_unordered_selects 0/1 (108/108 pass; plus 36/36 layered
         row-level `order_col` checks).
       - Invalid ordinals (None, 'late', 1.5) on `INTEGER PRIMARY KEY DESC` across main, TEMP, commented
         `PRIMARY KEY /* order */ DESC`, and TEMP-over-main shadow (24/24 held).
       - Implicit `WITHOUT ROWID` on TEMP alone and TEMP shadowing main (4/4 held before SQL execution).
    2. All 8 fixtures from b35-temp-order-codex-derpy (ordinary & strict controls pass; temp ANY, temp WR,
       DESC, temp DESC, comment DESC, and alias with `DEFAULT 'PRIMARY KEY DESC'` literal all caught).
    3. Attached schemas (`att1`/`att2`), TEMP/main view shadowing, table-level `PRIMARY KEY(seq DESC)`,
       older-SQLite empty `table_list` fallback (`_use_table_list=False`), inconclusive `index_list` guard,
       explicit `order_col='rowid'` direct read, and unchanged default SQL (`order_col=None`).
    """
    lang = d.Language()
    sc = "tables"

    def add(name, arg, steps):
        lang.programs[(name, sc)] = dict(
            program=name, scope=sc, takes=arg, gives="answer",
            says=name + " {1}", about="B35 temp order", source="B35",
        )
        lang.steps[(name, sc)] = [
            dict(program=name, scope=sc, step=str(i), name=n, word=w, args=a)
            for i, (n, w, a) in enumerate(steps, 1)
        ]

    for f in ("ticket", "stamp"):
        add("read " + f, "row", [("answer", "field", 'row|"' + f + '"')])
    add("stamp plus one", "row", [("s", "field", 'row|"stamp"'), ("answer", "plus", "s|1")])
    for end in ("first", "last"):
        add(end, "rows", [
            ("ordered", "in order of", "rows|read stamp"),
            ("tickets", "each", "ordered|read ticket"),
            ("answer", end + " of", "tickets"),
        ])

    # Default SQL without order_col stays unchanged (no ORDER BY added)
    assert cp.to_sql(lang, "read ticket", sc, "events") == 'SELECT src."ticket" AS answer FROM "events" AS src'
    assert cp.to_sql(lang, "read ticket", sc, "events", order_col="seq") == (
        'SELECT src."ticket" AS answer FROM "events" AS src ORDER BY src."seq"'
    )

    # 1. All 136 checks from b35-temp-order-codex-beast (+ 36 layered row checks)
    sql = {n: cp.to_sql(lang, n, sc, "events", order_col="seq") for n in ("first", "last", "read ticket", "stamp plus one")}
    beast_checks = layered_checks = 0
    for rev in (0, 1):
        for mode in ("plain", "temp", "shadow"):
            con = sqlite3.connect(":memory:")
            if mode == "shadow":
                con.execute("CREATE TABLE events(seq INTEGER, stamp, ticket)")
            con.execute("CREATE " + ("" if mode == "plain" else "TEMP ") + "TABLE events(seq INTEGER, stamp, ticket)")
            con.execute(f"PRAGMA reverse_unordered_selects = {rev}")
            for perm in itertools.permutations("ABC"):
                con.execute("DELETE FROM events")
                con.executemany(
                    "INSERT INTO events VALUES (?, ?, ?)",
                    [(ord(k) - 64, 1, k) for k in perm],
                )
                for task, expected in [("first", "A"), ("last", "C"), ("read ticket", "ABC")]:
                    cp.check_sql_table(con, "events", lang, task, sc, order_col="seq")
                    res = con.execute(sql[task]).fetchall()
                    assert all(len(r) == 1 or r[1] is None for r in res), (mode, rev, perm, task, res)
                    assert "".join(r[0] for r in res) == expected, (mode, rev, perm, task, expected, res)
                    beast_checks += 1
                # Layered row query with order_col='seq' also orders directly under reverse_unordered_selects
                con.execute("DELETE FROM events")
                con.executemany(
                    "INSERT INTO events VALUES (?, ?, ?)",
                    [(ord(k) - 64, (ord(k) - 64) * 10, k) for k in perm],
                )
                cp.check_sql_table(con, "events", lang, "stamp plus one", sc, order_col="seq")
                assert [r[0] for r in con.execute(sql["stamp plus one"]).fetchall()] == [11, 21, 31]
                layered_checks += 1
            con.close()

        for mode in ("main", "temp", "comment", "shadow"):
            for value in (None, "late", 1.5):
                con = sqlite3.connect(":memory:")
                if mode == "shadow":
                    con.execute("CREATE TABLE events(seq INTEGER, stamp, ticket)")
                prefix = "TEMP " if mode in ("temp", "shadow") else ""
                gap = " /* order */ " if mode == "comment" else " "
                con.execute(f"CREATE {prefix}TABLE events(seq INTEGER PRIMARY KEY{gap}DESC, stamp, ticket)")
                con.executemany("INSERT INTO events VALUES (?, 1, ?)", [(value, "B"), (1, "A")])
                con.execute(f"PRAGMA reverse_unordered_selects = {rev}")
                try:
                    cp.check_sql_table(con, "events", lang, "first", sc, order_col="seq")
                    raise AssertionError(f"expected hold for {mode} DESC {value!r}")
                except cp.SQLTableError as exc:
                    assert "NULL or non-integer" in str(exc), (mode, value, exc)
                beast_checks += 1
                con.close()

        for shadow in (False, True):
            con = sqlite3.connect(":memory:")
            if shadow:
                con.execute("CREATE TABLE events(seq INTEGER, stamp, ticket)")
            con.execute("CREATE TEMP TABLE events(seq INT PRIMARY KEY, stamp, ticket) WITHOUT ROWID")
            con.execute("INSERT INTO events VALUES (1, 1, 'A')")
            con.execute(f"PRAGMA reverse_unordered_selects = {rev}")
            try:
                cp.check_sql_table(con, "events", lang, "first", sc)
                raise AssertionError(f"expected hold for shadow={shadow} WITHOUT ROWID")
            except cp.SQLTableError as exc:
                assert "WITHOUT ROWID" in str(exc), (shadow, exc)
            beast_checks += 1
            con.close()
    assert beast_checks == 136 and layered_checks == 36, (beast_checks, layered_checks)

    # 2. All 8 staging fixtures from b35-temp-order-codex-derpy
    derpy_cases = [
        ("ordinary", "CREATE TABLE events(stamp, ticket, seq)", None, None),
        ("strict", "CREATE TABLE events(stamp ANY, ticket ANY, seq INTEGER) STRICT", None, None),
        (
            "temp ANY",
            "CREATE TABLE events(stamp ANY, ticket ANY, seq INTEGER) STRICT; "
            "CREATE TEMP TABLE events(stamp ANY, ticket ANY, seq INTEGER)",
            None,
            "declared type 'ANY'",
        ),
        (
            "temp WR",
            "CREATE TABLE events(stamp, ticket, seq); "
            "CREATE TEMP TABLE events(stamp, ticket, seq INT PRIMARY KEY) WITHOUT ROWID",
            None,
            "WITHOUT ROWID",
        ),
        ("DESC", "CREATE TABLE events(stamp, ticket, seq INTEGER PRIMARY KEY DESC)", "seq", "NULL or non-integer"),
        ("temp DESC", "CREATE TEMP TABLE events(stamp, ticket, seq INTEGER PRIMARY KEY DESC)", "seq", "NULL or non-integer"),
        (
            "comment DESC",
            "CREATE TABLE events(stamp, ticket, seq INTEGER PRIMARY KEY /* ordinal */ DESC)",
            "seq",
            "NULL or non-integer",
        ),
        (
            "alias with literal",
            "CREATE TABLE events(stamp, ticket, seq INTEGER PRIMARY KEY, note DEFAULT 'PRIMARY KEY DESC')",
            None,
            "INTEGER PRIMARY KEY aliasing SQLite's rowid",
        ),
    ]
    for label, ddl, order, expect_substr in derpy_cases:
        con = sqlite3.connect(":memory:")
        con.executescript(ddl)
        con.executemany(
            "INSERT INTO events(stamp, ticket, seq) VALUES (?, ?, ?)",
            [(1, "001", None if order else 2), (1, "002", None if order else 1)],
        )
        probs = cp.sql_table_problems(con, "events", lang, "first", sc, order_col=order)
        if expect_substr is None:
            assert probs == [], (label, probs)
            assert con.execute(cp.to_sql(lang, "first", sc, "events", order_col=order)).fetchall() == [("001", None)]
        else:
            assert any(expect_substr in p for p in probs), (label, expect_substr, probs)
        con.close()

    # 3. Table-level `PRIMARY KEY(seq DESC)` is still a rowid alias in SQLite (no 'pk' index)
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE tbl_pk_desc(stamp, ticket, seq INTEGER, PRIMARY KEY(seq DESC))")
    con.executemany("INSERT INTO tbl_pk_desc VALUES (?, ?, ?)", [(1, "001", 2), (1, "002", 1)])
    probs_tpd = cp.sql_table_problems(con, "tbl_pk_desc", lang, "first", sc)
    assert any("INTEGER PRIMARY KEY aliasing SQLite's rowid" in p for p in probs_tpd), probs_tpd
    assert cp.check_sql_table(con, "tbl_pk_desc", lang, "first", sc, order_col="seq") == ["stamp", "ticket"]
    con.close()

    # 4. Attached schemas (temp > main > att1 > att2), TEMP/main view shadowing, and case-insensitive lookup
    con = sqlite3.connect(":memory:")
    con.execute("ATTACH ':memory:' AS att1")
    con.execute("ATTACH ':memory:' AS att2")
    # att2 valid, att1 invalid WITHOUT ROWID -> att1 wins over att2
    con.execute("CREATE TABLE att2.events(stamp, ticket, seq)")
    con.execute("CREATE TABLE att1.events(stamp, ticket, seq INT PRIMARY KEY) WITHOUT ROWID")
    assert any("WITHOUT ROWID" in p for p in cp.sql_table_problems(con, "EVENTS", lang, "first", sc))
    # main valid plain table shadows att1 WITHOUT ROWID
    con.execute("CREATE TABLE main.events(stamp, ticket, seq)")
    assert cp.check_sql_table(con, "EVENTS", lang, "first", sc) == ["stamp", "ticket"]
    # TEMP view shadows main plain table
    con.execute("CREATE TEMP VIEW events AS SELECT stamp, ticket, seq FROM main.events")
    assert any("view" in p and "no implicit rowid" in p for p in cp.sql_table_problems(con, "events", lang, "first", sc))
    assert cp.check_sql_table(con, "events", lang, "first", sc, order_col="seq") == ["stamp", "ticket"]
    con.execute("DROP VIEW temp.events")
    # Also verify att1 valid STRICT ANY wins over att2 non-STRICT ANY when main has no events
    con.execute("DROP TABLE main.events")
    con.execute("DROP TABLE att1.events")
    con.execute("DROP TABLE att2.events")
    con.execute("CREATE TABLE att1.events(stamp ANY, ticket ANY, seq INTEGER) STRICT")
    con.execute("CREATE TABLE att2.events(stamp ANY, ticket ANY, seq INTEGER)")
    assert cp.check_sql_table(con, "events", lang, "first", sc) == ["stamp", "ticket"]
    # Reverse: att1 non-STRICT ANY shadows att2 STRICT ANY -> rejected
    con.execute("DROP TABLE att1.events")
    con.execute("DROP TABLE att2.events")
    con.execute("CREATE TABLE att1.events(stamp ANY, ticket ANY, seq INTEGER)")
    con.execute("CREATE TABLE att2.events(stamp ANY, ticket ANY, seq INTEGER) STRICT")
    assert any("declared type 'ANY'" in p for p in cp.sql_table_problems(con, "events", lang, "first", sc))
    # Direct read with explicit order_col='rowid' uses USING (rowid) guard and ORDER BY src."rowid"
    con.execute("CREATE TABLE explicit_rid(rowid INTEGER PRIMARY KEY, stamp, ticket)")
    con.executemany("INSERT INTO explicit_rid VALUES (?, ?, ?)", [(3, 1, "C"), (1, 1, "A"), (2, 1, "B")])
    con.execute("PRAGMA reverse_unordered_selects = 1")
    assert cp.check_sql_table(con, "explicit_rid", lang, "read ticket", sc, order_col="rowid") == ["ticket"]
    assert [r[0] for r in con.execute(cp.to_sql(lang, "read ticket", sc, "explicit_rid", order_col="rowid")).fetchall()] == ["A", "B", "C"]
    con.close()

    # 5. Older-SQLite sqlite_master fallback (_use_table_list=False) & inconclusive index_list guard
    con = sqlite3.connect(":memory:")
    con.execute("ATTACH ':memory:' AS att1")
    con.execute("CREATE TABLE att1.q(a INT PRIMARY KEY) STRICT, WITHOUT ROWID")
    assert cp._sql_table_meta(con, "q", _use_table_list=False) == ("att1", "q", "table", True, True)
    con.execute("CREATE TABLE main.q(a DEFAULT 'WITHOUT ROWID', b DEFAULT 'STRICT', c DEFAULT ')')")
    assert cp._sql_table_meta(con, "q", _use_table_list=False) == ("main", "q", "table", False, False)
    con.execute("CREATE TEMP TABLE q(a INT PRIMARY KEY) /* c */ WITHOUT /* c */ ROWID")
    assert cp._sql_table_meta(con, "q", _use_table_list=False) == ("temp", "q", "table", True, False)
    con.execute("CREATE TEMP VIEW vq AS SELECT a FROM q")
    assert cp._sql_table_meta(con, "vq", _use_table_list=False) == ("temp", "vq", "view", False, False)
    assert cp._sql_table_meta(con, "missing_tbl", _use_table_list=False) == (None, None, None, False, False)
    con.close()

    class _OldIndexCon:
        def execute(self, _sql):
            class _Cur:
                def fetchall(self):
                    return [(0, "sqlite_autoindex_t_1", 1)]  # 3 columns (pre-3.8.9 SQLite, no origin)
            return _Cur()

    class _ErrCon:
        def execute(self, _sql):
            raise sqlite3.OperationalError("boom")

    fake_pk = [(0, "seq", "INTEGER", 0, None, 1, 0)]
    assert cp._rowid_alias_pk_status(_OldIndexCon(), "main", "t", "table", False, fake_pk) == (False, True)
    assert cp._rowid_alias_pk_status(_ErrCon(), "main", "t", "table", False, fake_pk) == (False, True)
    assert cp._rowid_alias_pk_status(_ErrCon(), None, "t", "table", False, fake_pk) == (False, True)
    print(
        f"ok  SQLite temp/attached schema lookup, index_list PK check & direct order_col verified "
        f"({beast_checks}/136 beast checks + {layered_checks}/36 layered checks + 8/8 derpy fixtures + attached/fallback/inconclusive guards)"
    )


def test_sql_any_copy_regression():
    """B35 STRICT ANY table-copy preservation (b35-any-copy-codex-derpy):
    Copying STRICT ANY rows into ordinary SQLite ANY (NUMERIC affinity) silently converts 60/64 ordered pairs
    (12 from '01'/'1'/'1e0'/'1.0' -> 1, 2 from 2^63 / 2^63+1 -> same REAL). Verify:
      1. sql_table_problems() checks PRAGMA table_list.strict and rejects ordinary ANY destinations.
      2. typeof(person) + exact COLLATE BINARY comparison against source catches all 60/64 coerced pairs.
      3. All 4 compiled BI table-level SQL queries (and tagged person) hold all 60/64 coerced pairs and match
         exact sets on all 64/64 pairs for STRICT ANY, untyped, and CREATE TABLE ... AS SELECT ... WHERE 0.
      4. Handwritten BINARY SQL gives 14/64 false returns, and CAST(person AS TEXT) leaves all 14/64 wrong.
    """
    bi = d.Language(packs=["bi"])
    sc = "business/reporting"
    progs = (
        "checked people in both",
        "checked people only before",
        "checked people only now",
        "checked retention by subtraction",
    )
    sqls = [cp.to_sql(bi, p, sc, "visits") for p in progs]
    engs = [engines(bi, p, sc, "lines") for p in progs]
    ids = ["01", "1", "1e0", "1.0", "A", "a", "9223372036854775808", "9223372036854775809"]
    copies = {
        "strict": "CREATE TABLE visits(person ANY, period ANY) STRICT",
        "ordinary": "CREATE TABLE visits(person ANY, period ANY)",
        "untyped": "CREATE TABLE visits(person, period)",
        "as_select": "CREATE TABLE visits AS SELECT * FROM source WHERE 0",
    }

    def handwritten_counts(db, expr):
        first, second = [
            f"SELECT {expr} COLLATE BINARY FROM visits WHERE period COLLATE BINARY = '{p}'"
            for p in ("before", "now")
        ]
        return [
            db.execute(f"SELECT COUNT(*) FROM ({q})").fetchone()[0]
            for q in (first + " INTERSECT " + second, first + " EXCEPT " + second, second + " EXCEPT " + first)
        ]

    summary = {}
    for mode, ddl in copies.items():
        con = sqlite3.connect(":memory:")
        con.execute("CREATE TABLE source(person ANY, period ANY) STRICT")
        con.execute(ddl)
        probs = cp.sql_table_problems(con, "visits", bi, progs[0], sc)
        if mode == "ordinary":
            assert any("declared type 'ANY'" in p for p in probs), (mode, probs)
        else:
            assert probs == [], (mode, probs)

        changed_pairs = held_pairs = binary_wrong = cast_wrong = 0
        for x, y in itertools.product(ids, repeat=2):
            rows = [(x, "before"), (y, "now"), (x, "before")]
            want = [int(x == y), int(x != y), int(x != y), int(x == y)]
            lines = [{"person": p, "period": per} for p, per in rows]
            if mode == "strict":
                for j in range(3):
                    assert [e[j](lines) for e in engs] == want
            con.execute("DELETE FROM source")
            con.execute("DELETE FROM visits")
            con.executemany("INSERT INTO source VALUES (?, ?)", rows)
            con.execute("INSERT INTO visits SELECT * FROM source ORDER BY rowid")
            # Compare typeof(person) and exact COLLATE BINARY value against source before counting
            diff = con.execute(
                "SELECT COUNT(*) FROM source s JOIN visits v ON s.rowid = v.rowid "
                "WHERE typeof(s.person) <> typeof(v.person) "
                "OR (+s.person) COLLATE BINARY IS NOT (+v.person) COLLATE BINARY"
            ).fetchone()[0]
            changed = diff > 0
            changed_pairs += int(changed)
            got = [con.execute(q).fetchone() for q in sqls]
            if changed:
                assert all(val is None and reason is not None for val, reason in got), (mode, x, y, got)
                held_pairs += 1
            else:
                assert [val for val, _ in got] == want and all(reason is None for _, reason in got), (mode, x, y, want, got)
            binary_wrong += int(handwritten_counts(con, "person") != want[:3])
            cast_wrong += int(handwritten_counts(con, "CAST(person AS TEXT)") != want[:3])
        summary[mode] = (changed_pairs, held_pairs, binary_wrong, cast_wrong)
        con.close()

    assert summary["strict"] == (0, 0, 0, 0), summary
    assert summary["untyped"] == (0, 0, 0, 0), summary
    assert summary["as_select"] == (0, 0, 0, 0), summary
    assert summary["ordinary"] == (60, 60, 14, 14), summary
    print("ok  STRICT ANY table-copy regression verified (ordinary ANY: 60/64 type/value diffs all caught & held by table SQL, 14/64 binary/cast false returns; strict/untyped/as_select: 0/64)")


def test_rain_tank():
    """B35 Rainwater storage (b35-rain-tank-codex-derpy):
    3 recipes (rain before use) across all 1,344 integer grid cases in all 4 engines + 945 draw-first diffs + fractional/null parity.
    """
    lang = d.Language(packs=["rain-tank"])
    sc = "business/rain tank"
    names = ["water over full", "water still short", "water left after use"]
    want_fields = {
        "water over full": {"capacity", "opening", "rain"},
        "water still short": {"capacity", "opening", "rain", "demand"},
        "water left after use": {"capacity", "opening", "rain", "demand"},
    }
    for name in names:
        assert not d.round_trip(lang, name, sc), (name, d.round_trip(lang, name, sc))
        about = lang.program(name, sc)["about"].lower()
        assert "rain before use" in about and "capacity 5" in about, (name, about)
        assert cp.sql_kind(lang, name, sc) == "row"
        assert set(cp.sql_fields(lang, name, sc)) == want_fields[name], (name, cp.sql_fields(lang, name, sc))

    engs = [engines(lang, n, sc, "line") for n in names]
    sqls = [cp.to_sql(lang, n, sc, "tanks") for n in names]

    def simulate(cap, opening, rain, demand, order):
        level = opening
        spill = short = 0
        for ev in order:
            if ev == "R":
                if level == cap:
                    spill += 1
                else:
                    level += 1
            else:
                if level == 0:
                    short += 1
                else:
                    level -= 1
        return [spill, short, level]

    # Worked example: full 5 L tank + 3 L rain, 4 L demand -> [3, 0, 1] vs draw-first [0, 0, 4]
    ex = {"capacity": 5, "opening": 5, "rain": 3, "demand": 4}
    assert [e[0](ex) for e in engs] == [3, 0, 1]
    assert simulate(5, 5, 3, 4, "D" * 4 + "R" * 3) == [0, 0, 4]

    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE tanks (capacity, opening, rain, demand)")
    assert set(cp.check_sql_table(con, "tanks", lang, names[0], sc)) == {"capacity", "opening", "rain"}
    assert set(cp.check_sql_table(con, "tanks", lang, names[1], sc)) == {"capacity", "opening", "rain", "demand"}

    cases = []
    draw_first_diffs = 0
    for cap in range(6):
        for opening, rain, demand in itertools.product(range(cap + 1), range(8), range(8)):
            line = {"capacity": cap, "opening": opening, "rain": rain, "demand": demand}
            want = simulate(cap, opening, rain, demand, "R" * rain + "D" * demand)
            rev = simulate(cap, opening, rain, demand, "D" * demand + "R" * rain)
            draw_first_diffs += int(want != rev)
            for j in range(3):
                got = [e[j](line) for e in engs]
                assert got == want, (line, j, got, want)
            cases.append((line, want))
    assert len(cases) == 1344 and draw_first_diffs == 945, (len(cases), draw_first_diffs)

    con.executemany(
        "INSERT INTO tanks VALUES (?, ?, ?, ?)",
        [(r["capacity"], r["opening"], r["rain"], r["demand"]) for r, _ in cases],
    )
    sql_cols = [[row[0] for row in con.execute(q + " ORDER BY rowid")] for q in sqls]
    for (line, want), got in zip(cases, zip(*sql_cols)):
        assert list(got) == want, (line, want, got)

    # Fractional litres and missing-input holds across all 4 engines
    edge_rows = [
        {"capacity": 5.0, "opening": 4.5, "rain": 2.0, "demand": 3.25},
        {"capacity": 5, "opening": None, "rain": 3, "demand": 4},
        {"capacity": 5, "opening": 5, "rain": None, "demand": 4},
        {"capacity": 5, "opening": 5, "rain": 3, "demand": None},
        {"capacity": None, "opening": 5, "rain": 3, "demand": 4},
    ]
    con.execute("DELETE FROM tanks")
    con.executemany(
        "INSERT INTO tanks VALUES (?, ?, ?, ?)",
        [(r["capacity"], r["opening"], r["rain"], r["demand"]) for r in edge_rows],
    )
    edge_sql = [[row[0] for row in con.execute(q + " ORDER BY rowid")] for q in sqls]
    for idx, line in enumerate(edge_rows):
        py_vals = [[e[j](line) for j in range(3)] for e in engs]
        for k in range(3):
            assert norm(py_vals[k][0]) == norm(py_vals[k][1]) == norm(py_vals[k][2])
            if isinstance(py_vals[k][0], d.Held):
                assert edge_sql[k][idx] is None, (line, k, edge_sql[k][idx])
            else:
                assert edge_sql[k][idx] == py_vals[k][0], (line, k, py_vals[k][0], edge_sql[k][idx])
    con.close()
    print(f"ok  rain-tank passed {len(cases)}/1,344 integer cases (draw_first_diffs={draw_first_diffs}) + {len(edge_rows)} fractional/null probes across all 4 engines")


def test_rain_tank_exact_zero_units():
    """B35 Rainwater storage exact-zero units regression (b35-tank-units-codex-derpy):
    1. Verify rain-tank README and program metadata document whole measurement units (whole decilitres for tenths
       of a litre, display-only conversion, preserving source precision, avoiding a global cutoff).
    2. Reproduce the concrete exact-zero boundary examples across all 4 engines (0.4/0.1/0.2/0.3 L remaining
       residue and 0.3/0.1/0.2/0.3 L overflow residue vs exact 0 in whole decilitres) plus genuine small-volume
       preservation.
    3. Verify all 715 boundary cases (2,145 checks/engine across all 4 engines): whole decilitres match exact
       expected amounts with 0 false > 0 alerts, while decimal litres agree across all 4 engines within 1e-14 L
       and trigger exactly [14, 17, 26] (57 total) false > 0 alerts per engine under free-space-first capture.
    """
    lang = d.Language(packs=["rain-tank"])
    sc = "business/rain tank"
    names = ["water over full", "water still short", "water left after use"]

    # 1. Documentation coverage in pack README & programs.csv
    readme_path = os.path.join(HERE, "packs", "rain-tank", "README.md")
    with open(readme_path, encoding="utf-8") as fh:
        readme_text = fh.read().lower()
    for needle in ("whole measurement units", "decilitres", "only for display", "source precision", "cutoff", "0.4 l"):
        assert needle in readme_text, (needle, readme_path)
    for name in names:
        about = lang.program(name, sc)["about"].lower()
        assert "whole units" in about and "decilitres" in about and "exact zero" in about and "display" in about, (name, about)

    engs = [engines(lang, n, sc, "line") for n in names]
    sqls = [cp.to_sql(lang, n, sc, "tanks") for n in names]
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE tanks (capacity, opening, rain, demand)")
    for n in names:
        cp.check_sql_table(con, "tanks", lang, n, sc)

    def run_all4(args):
        line = dict(zip(["capacity", "opening", "rain", "demand"], args))
        con.execute("DELETE FROM tanks")
        con.execute("INSERT INTO tanks VALUES (?, ?, ?, ?)", args)
        got_sql = [con.execute(q).fetchone()[0] for q in sqls]
        for j in range(3):
            assert [e[j](line) for e in engs] == got_sql, (args, j, got_sql)
        return got_sql

    # 2. Concrete exact-zero boundary probes + genuine small-volume preservation (no global cutoff)
    rem_l = run_all4([0.4, 0.1, 0.2, 0.3])
    assert rem_l[0] == 0.0 and rem_l[1] == 0.0 and 0.0 < rem_l[2] < 1e-15, rem_l
    assert run_all4([4, 1, 2, 3]) == [0, 0, 0]

    ovf_l = run_all4([0.3, 0.1, 0.2, 0.3])
    assert 0.0 < ovf_l[0] < 1e-15 and ovf_l[1] == 0.0 and ovf_l[2] == 0.0, ovf_l
    assert run_all4([3, 1, 2, 3]) == [0, 0, 0]

    # Real small volumes must stay positive (no epsilon cutoff discards them)
    assert run_all4([1000000, 1, 0, 0]) == [0, 0, 1]
    assert run_all4([1.0, 1e-12, 0.0, 0.0]) == [0.0, 0.0, 1e-12]

    # 3. Full 715 boundary cases (2,145 exact-zero checks per engine x 4 engines)
    cases_checked = 0
    bad_flags = [0, 0, 0]
    for cap in range(1, 11):
        for opening, rain in itertools.product(range(cap + 1), range(11)):
            demand = min(cap, opening + rain)
            ticks = [cap, opening, rain, demand]
            want = [max(0, opening + rain - cap), 0, 0]

            got_dl = run_all4(ticks)
            assert got_dl == want, (ticks, got_dl, want)
            assert [(x > 0) for x in got_dl] == [(y > 0) for y in want], (ticks, got_dl, want)

            got_l = run_all4([x / 10 for x in ticks])
            for i, (x, y) in enumerate(zip(got_l, want)):
                assert abs(x - y / 10) < 1e-14, (ticks, i, x, y)
                bad_flags[i] += int((x > 0) != (y > 0))
            cases_checked += 1

    assert cases_checked == 715 and bad_flags == [14, 17, 26], (cases_checked, bad_flags)
    con.close()
    print(f"ok  rain-tank exact-zero units regression passed {cases_checked}x3=2,145 whole-decilitre checks/engine (0 false >0 flags; decimal litres reproduced {bad_flags}=57 false alerts/engine)")


def test_rain_tank_decimal_carry():
    """B35 Rainwater storage exact-decimal text conversion, precision-independence & two-day carry regression
    (b35-tank-carry-codex-beast + b35-tank-precision-codex-derpy):
    1. Verify rain-tank README documents exact-ratio conversion (`as_integer_ratio()` + `divmod`), holding finer
       readings and extreme exponents, context-precision independence (28-digit long-tail & 6-digit 1000.001 L
       hazards), carrying integer closing balance unchanged, and the 1.001 L / 12-of-1,001 float-truncation example
       (and no longer recommends rounded `to_integral_value` scaling).
    2. Verify exact-ratio converter (`parse_exact_units`) holds finer readings, non-string/float/bool/None/blank/
       non-finite inputs, non-power-of-10 scale remainders, extreme positive/negative exponents, and out-of-range
       whole units (> 2^63-1) without allocating huge integers or depending on caller Decimal context.
    3. Replay the full 800-case context-precision matrix (prec=28 and prec=6 x 100 readings 1000.000..1000.099 L x
       4 suffixes) plus 4-engine shortage checks (200 matching controls + 100 forecasts/context) and prec=1 strict-
       trap probes: confirm rounded Decimal scaling reproduces [0 wrong, 100 false accepts, 0 false shortages] at
       prec=28 and [180 wrong, 200 false accepts, 45 false shortages] at prec=6, while exact-ratio conversion passes
       all 800/800 with 0 wrong, 0 false accepts, and 0 false shortages across all 4 engines.
    4. Replay all 1,001 two-day histories (1.000..2.000 L in 1 mL steps) across all 3 conversion paths
       (exact-ratio decimal, fixed-width digits, float truncation) and all 4 engines (3,003 two-day histories):
       exact-ratio decimal and fixed-width digits produce 0/1,001 false day-2 shortages per engine, while float
       truncation reproduces exactly 12/1,001 false shortages per engine (incl. 1.001 L -> 1000 mL -> 1 mL short).
    """
    import ast
    import decimal
    from decimal import Decimal, InvalidOperation, localcontext

    lang = d.Language(packs=["rain-tank"])
    sc = "business/rain tank"
    names = ["water over full", "water still short", "water left after use"]

    # 1. Documentation coverage (exact-ratio guidance, precision hazards, no rounded to_integral_value advice)
    readme_path = os.path.join(HERE, "packs", "rain-tank", "README.md")
    with open(readme_path, encoding="utf-8") as fh:
        readme_text = fh.read().lower()
    for needle in (
        "three decimal places", "decimal(text)", "as_integer_ratio()", "divmod", "remainder",
        "context precision", "1000.00000000000000000000000000001", "1000.001", "45 false",
        "hold finer readings", "1.001", "unchanged", "12 false",
    ):
        assert needle in readme_text, (needle, readme_path)
    assert "to_integral_value" not in readme_text, readme_path

    # 2. Reference exact-ratio converter (precision/rounding/trap-independent, bounded before ratio allocation)
    def parse_exact_units(text, scale=1000, max_units=2 ** 63 - 1):
        if not isinstance(text, str):
            return d.Held(f"invalid decimal reading: {text!r}", "cannot judge")
        if isinstance(scale, bool) or not isinstance(scale, int) or scale <= 0:
            return d.Held(f"invalid unit scale: {scale!r}", "cannot judge")
        if max_units is not None and (isinstance(max_units, bool) or not isinstance(max_units, int) or max_units < 0):
            return d.Held(f"invalid whole unit limit: {max_units!r}", "cannot judge")
        try:
            dec = Decimal(text.strip())
        except InvalidOperation:
            return d.Held(f"invalid decimal reading: {text!r}", "cannot judge")
        if not dec.is_finite():
            return d.Held(f"non-finite reading: {text!r}", "cannot judge")
        if dec.is_zero():
            return 0
        _sign, digits, exp = dec.as_tuple()
        trailing = 0
        for dgt in reversed(digits):
            if dgt != 0:
                break
            trailing += 1
        eff_exp = exp + trailing
        s2, v2 = scale, 0
        while s2 % 2 == 0:
            s2 //= 2
            v2 += 1
        s5, v5 = scale, 0
        while s5 % 5 == 0:
            s5 //= 5
            v5 += 1
        if eff_exp < -max(v2, v5):
            return d.Held(f"reading finer than 1/{scale}: {text!r}", "cannot judge")
        if max_units is not None and dec.adjusted() + len(str(scale)) - 1 >= len(str(max_units)):
            return d.Held(f"reading outside whole unit range: {text!r}", "cannot judge")
        numerator, denominator = dec.as_integer_ratio()
        units, remainder = divmod(numerator * scale, denominator)
        if remainder:
            return d.Held(f"reading finer than 1/{scale}: {text!r}", "cannot judge")
        if max_units is not None and abs(units) > max_units:
            return d.Held(f"reading outside whole unit range: {text!r}", "cannot judge")
        return units

    assert parse_exact_units("1.001", 1000) == 1001
    assert parse_exact_units("  2.000 \n", 1000) == 2000
    assert parse_exact_units("-0.000", 1000) == 0
    assert parse_exact_units("0e-1000000000", 1000) == 0
    assert parse_exact_units("0e+1000000000", 1000) == 0
    assert parse_exact_units("1e-2", 1000) == 10
    assert parse_exact_units("0.25", 12) == 3
    assert parse_exact_units("9223372036854775.807", 1000) == 2 ** 63 - 1
    assert parse_exact_units("-9223372036854775.807", 1000) == -(2 ** 63 - 1)
    for bad_in, scale_arg, needle in (
        ("1.0005", 1000, "reading finer than 1/1000"),
        ("1000.000" + "0" * 25 + "1", 1000, "reading finer than 1/1000"),
        ("1e-1000000000", 1000, "reading finer than 1/1000"),
        ("0.04", 12, "reading finer than 1/12"),
        ("9223372036854775.808", 1000, "outside whole unit range"),
        ("-9223372036854775.808", 1000, "outside whole unit range"),
        ("1e1000000000", 1000, "outside whole unit range"),
        ("NaN", 1000, "non-finite"),
        ("sNaN", 1000, "non-finite"),
        ("Infinity", 1000, "non-finite"),
        ("-Infinity", 1000, "non-finite"),
        ("", 1000, "invalid decimal"),
        (1.001, 1000, "invalid decimal"),
        (None, 1000, "invalid decimal"),
        (True, 1000, "invalid decimal"),
        ("1.000", 0, "invalid unit scale"),
        ("1.000", True, "invalid unit scale"),
    ):
        res = parse_exact_units(bad_in, scale_arg)
        assert isinstance(res, d.Held) and needle in res.note, (bad_in, scale_arg, res)

    # Confirm AST-extracted parse_exact_units is self-contained (matches replay harness contract)
    with open(__file__, encoding="utf-8") as fh:
        tree = ast.parse(fh.read())
    fn_node = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "parse_exact_units")
    isolated_ns = {"Decimal": Decimal, "InvalidOperation": InvalidOperation, "d": d}
    exec(compile(ast.Module(body=[fn_node], type_ignores=[]), __file__, "exec"), isolated_ns)
    assert isolated_ns["parse_exact_units"]("1000.001") == 1000001
    assert isinstance(isolated_ns["parse_exact_units"]("1000.000" + "0" * 25 + "1"), d.Held)

    # 3. Context-precision regression (b35-tank-precision-codex-derpy): 800 cases across prec=28 & prec=6 + 4 engines
    def parse_rounded_decimal(text, scale=1000):
        dec = Decimal(str(text).strip())
        scaled = dec * scale
        if scaled != scaled.to_integral_value():
            return d.Held(f"reading finer than 1/{scale}: {text!r}", "cannot judge")
        return int(scaled)

    engs = [engines(lang, n, sc, "line") for n in names]
    sqls = [cp.to_sql(lang, n, sc, "tanks") for n in names]
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE tanks (capacity, opening, rain, demand)")
    for n in names:
        cp.check_sql_table(con, "tanks", lang, n, sc)

    short_engs = engs[1]
    short_sql = sqls[1]

    def check_shortage_all4(rain_ml, demand_ml):
        row = {"capacity": 2000000, "opening": 0, "rain": rain_ml, "demand": demand_ml}
        con.execute("DELETE FROM tanks")
        con.execute("INSERT INTO tanks VALUES (?, ?, ?, ?)", (2000000, 0, rain_ml, demand_ml))
        answers = [fn(row) for fn in short_engs] + [con.execute(short_sql).fetchone()[0]]
        want_s = max(0, demand_ml - rain_ml)
        assert answers == [want_s] * 4, (rain_ml, demand_ml, answers, want_s)
        return answers[0]

    old_summary = {}
    precision_cases = 0
    for prec in (28, 6):
        old_wrong = old_false_accept = old_false_short = 0
        with localcontext() as ctx:
            ctx.prec = prec
            for ml in range(1000000, 1000100):
                base = f"{ml // 1000}.{ml % 1000:03d}"
                for tail in ("", "5", "0" * 25 + "1", "0" * 26):
                    s = base + tail
                    is_finer = bool(tail.strip("0"))
                    got_new = parse_exact_units(s, 1000)
                    got_old = parse_rounded_decimal(s, 1000)
                    if is_finer:
                        assert isinstance(got_new, d.Held) and "reading finer than 1/1000" in got_new.note, (prec, s, got_new)
                        if not isinstance(got_old, d.Held):
                            old_false_accept += 1
                    else:
                        assert got_new == ml, (prec, s, got_new, ml)
                        if got_old != ml:
                            old_wrong += 1
                    if not tail:
                        assert check_shortage_all4(got_new, ml) == 0
                        assert check_shortage_all4(ml, ml) == 0
                        if not isinstance(got_old, d.Held):
                            old_false_short += int(check_shortage_all4(got_old, ml) > 0)
                    precision_cases += 1
        old_summary[prec] = (old_wrong, old_false_accept, old_false_short)

    assert precision_cases == 800, precision_cases
    assert old_summary == {28: (0, 100, 0), 6: (180, 200, 45)}, old_summary

    # Extreme strict-context probe: prec=1 with Inexact/Rounded/Overflow/Underflow traps enabled
    with localcontext() as ctx:
        ctx.prec = 1
        for sig in (decimal.Inexact, decimal.Rounded, decimal.Overflow, decimal.Underflow):
            ctx.traps[sig] = True
        assert parse_exact_units("1000.001", 1000) == 1000001
        assert parse_exact_units("1000.000" + "0" * 26, 1000) == 1000000
        assert parse_exact_units("9223372036854775.807", 1000) == 2 ** 63 - 1
        assert isinstance(parse_exact_units("1000.000" + "0" * 25 + "1", 1000), d.Held)
        assert isinstance(parse_exact_units("1e-1000000000", 1000), d.Held)
        assert isinstance(parse_exact_units("1e1000000000", 1000), d.Held)

    # 4. Full 1,001-history sweep x 3 conversion paths x 4 engines
    con.execute("DELETE FROM tanks")
    histories = []
    for v in range(1000, 2001):
        s = f"{v // 1000}.{v % 1000:03d}"
        for path, rain_ml in (
            ("decimal", parse_exact_units(s, 1000)),
            ("digits", int(s.replace(".", ""))),
            ("truncate_float", int(float(s) * 1000)),
        ):
            histories.append((v, s, path, rain_ml))

    # Day 1 across SQLite in bulk
    con.executemany(
        "INSERT INTO tanks VALUES (?, ?, ?, ?)",
        [(2000, 0, rain_ml, 1000) for _, _, _, rain_ml in histories],
    )
    day1_sql = list(zip(*([row[0] for row in con.execute(q + " ORDER BY rowid")] for q in sqls)))

    # Day 2 across SQLite in bulk using carried integer day-1 closing stock
    con.execute("DELETE FROM tanks")
    con.executemany(
        "INSERT INTO tanks VALUES (?, ?, ?, ?)",
        [(2000, d1[2], 0, v - 1000) for (v, _, _, _), d1 in zip(histories, day1_sql)],
    )
    day2_sql = list(zip(*([row[0] for row in con.execute(q + " ORDER BY rowid")] for q in sqls)))

    false_shortages = {"decimal": 0, "digits": 0, "truncate_float": 0}
    saw_1001_trunc = False
    for (v, s, path, rain_ml), d1, d2 in zip(histories, day1_sql, day2_sql):
        row1 = {"capacity": 2000, "opening": 0, "rain": rain_ml, "demand": 1000}
        row2 = {"capacity": 2000, "opening": d1[2], "rain": 0, "demand": v - 1000}
        for j in range(3):
            assert tuple(e[j](row1) for e in engs) == d1, (s, path, "day1", j, d1)
            assert tuple(e[j](row2) for e in engs) == d2, (s, path, "day2", j, d2)
        assert d1 == (0, 0, rain_ml - 1000), (s, path, d1)
        assert d2 == (0, v - rain_ml, 0), (s, path, d2)
        if path != "truncate_float":
            assert rain_ml == v and d2 == (0, 0, 0), (s, path, rain_ml, d2)
        else:
            if s == "1.001":
                assert rain_ml == 1000 and d1 == (0, 0, 0) and d2 == (0, 1, 0), (s, rain_ml, d1, d2)
                saw_1001_trunc = True
            false_shortages[path] += int(d2[1] > 0)

    assert saw_1001_trunc
    assert len(histories) == 3003
    assert false_shortages == {"decimal": 0, "digits": 0, "truncate_float": 12}, false_shortages
    con.close()
    print(
        "ok  rain-tank exact-ratio decimal & carry regression passed "
        "800/800 precision-28/6 cases + prec=1 traps (0 wrong, 0 false accepts, 0 false shortages/4 engines; "
        "rounded Decimal reproduced 28:0/100/0 & 6:180/200/45) + 3,003 two-day histories x 4 engines "
        "(decimal=0/1,001, digits=0/1,001, float_trunc=12/1,001)"
    )


def test_rain_tank_three_day_carry():
    """B35 Rainwater storage three-day carry & non-pooling regression (b35-tank-days-codex-derpy):
    1. Verify rain-tank README keeps single-interval scope explicit, documents the empty 2 L [0,1]/[2,0]/[0,1]
       non-pooling example, and documents the variable-length daily balances contract.
    2. Verify all three fixed three-day recipes round-trip cleanly, pass T1-T10, expose exact causal sql_fields
       (7 for three day overflow, 8 for unmet demand and water left), and pass check_sql_table.
    3. Replay all 7,290 three-day forecasts (capacity 0..3, opening 0..capacity, daily rain/demand 0..2) across all
       4 engines against an independent litre-at-a-time oracle, confirming exact 4-way agreement and pooling
       divergence counts ([4,038, 2,645, 2,574], 4,271 affected overall).
    4. Verify missing/null/fractional edge probes across all 4 engines (including demand3=None leaving three day
       overflow valid while holding unmet demand and water left).
    """
    lang = d.Language(packs=["rain-tank"])
    sc = "business/rain tank"
    names = ["three day overflow", "water short over three days", "water left after three days"]
    single_names = ["water over full", "water still short", "water left after use"]
    fields = ["capacity", "opening", "rain1", "demand1", "rain2", "demand2", "rain3", "demand3"]
    want_fields = {
        "three day overflow": set(fields[:-1]),
        "water short over three days": set(fields),
        "water left after three days": set(fields),
    }

    # 1. Documentation coverage
    readme_path = os.path.join(HERE, "packs", "rain-tank", "README.md")
    with open(readme_path, encoding="utf-8") as fh:
        readme_text = fh.read().lower()
    for needle in ("one interval only", "do not pool", "4,038", "2,645", "2,574", "4,271", "variable-length", "daily balances"):
        assert needle in readme_text, (needle, readme_path)

    for name in names:
        assert not d.round_trip(lang, name, sc), (name, d.round_trip(lang, name, sc))
        assert cp.sql_kind(lang, name, sc) == "row"
        assert set(cp.sql_fields(lang, name, sc)) == want_fields[name], (name, cp.sql_fields(lang, name, sc))

    engs = [engines(lang, n, sc, "line") for n in names]
    single_engs = [engines(lang, n, sc, "line") for n in single_names]
    sqls = [cp.to_sql(lang, n, sc, "forecast") for n in names]

    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE forecast (" + ", ".join(fields) + ")")
    for n in names:
        assert set(cp.check_sql_table(con, "forecast", lang, n, sc)) == want_fields[n]
    # 7-column table without demand3 also passes preflight for three day overflow
    con.execute("CREATE TABLE forecast_ovf (" + ", ".join(fields[:-1]) + ")")
    assert set(cp.check_sql_table(con, "forecast_ovf", lang, "three day overflow", sc)) == want_fields["three day overflow"]

    def oracle(cap, opening, events):
        level = opening
        lost = unmet = 0
        for rain, draw in zip(events[0::2], events[1::2]):
            for _ in range(rain):
                if level == cap:
                    lost += 1
                else:
                    level += 1
            for _ in range(draw):
                if level > 0:
                    level -= 1
                else:
                    unmet += 1
        return (lost, unmet, level)

    # Worked non-pooling example: empty 2 L tank, [0,1], [2,0], [0,1] -> [0, 1, 1] vs pooled [0, 0, 0]
    ex = {"capacity": 2, "opening": 0, "rain1": 0, "demand1": 1, "rain2": 2, "demand2": 0, "rain3": 0, "demand3": 1}
    assert tuple(e[0](ex) for e in engs) == (0, 1, 1)
    # Sequenced single-interval calls preserve day-1 shortage even after day-2 refill
    d1 = tuple(e[0]({"capacity": 2, "opening": 0, "rain": 0, "demand": 1}) for e in single_engs)
    d2 = tuple(e[0]({"capacity": 2, "opening": d1[2], "rain": 2, "demand": 0}) for e in single_engs)
    d3 = tuple(e[0]({"capacity": 2, "opening": d2[2], "rain": 0, "demand": 1}) for e in single_engs)
    assert (d1, d2, d3) == ((0, 1, 0), (0, 0, 2), (0, 0, 1))
    assert (d1[0] + d2[0] + d3[0], d1[1] + d2[1] + d3[1], d3[2]) == (0, 1, 1)
    pooled_ex = tuple(e[0]({"capacity": 2, "opening": 0, "rain": 2, "demand": 2}) for e in single_engs)
    assert pooled_ex == (0, 0, 0)

    # 3. Full 7,290-forecast grid across all 4 engines + pooling drift counts
    cases = []
    pool_diffs = [0, 0, 0]
    pool_any = 0
    for cap in range(4):
        for opening in range(cap + 1):
            for events in itertools.product(range(3), repeat=6):
                vals = (cap, opening, *events)
                row = dict(zip(fields, vals))
                want = oracle(cap, opening, events)
                pooled = oracle(cap, opening, (sum(events[0::2]), sum(events[1::2])))
                for i in range(3):
                    pool_diffs[i] += int(want[i] != pooled[i])
                pool_any += int(want != pooled)
                for j in range(3):
                    got = tuple(e[j](row) for e in engs)
                    assert got == want, (row, j, got, want)
                cases.append((vals, want))

    assert len(cases) == 7290
    assert pool_diffs == [4038, 2645, 2574] and pool_any == 4271, (pool_diffs, pool_any)

    con.executemany("INSERT INTO forecast VALUES (?, ?, ?, ?, ?, ?, ?, ?)", [v for v, _ in cases])
    sql_cols = [[row[0] for row in con.execute(q + " ORDER BY rowid")] for q in sqls]
    for (vals, want), got in zip(cases, zip(*sql_cols)):
        assert tuple(got) == want, (vals, want, got)

    # 4. Missing/null/fractional edge probes across all 4 engines
    edge_rows = [
        {"capacity": 2.0, "opening": 0.5, "rain1": 0.25, "demand1": 1.0, "rain2": 1.5, "demand2": 0.25, "rain3": 0.5, "demand3": 0.75},
        {"capacity": 2, "opening": 0, "rain1": 0, "demand1": 1, "rain2": 2, "demand2": 0, "rain3": 1, "demand3": None},
        {"capacity": 2, "opening": 0, "rain1": None, "demand1": 1, "rain2": 2, "demand2": 0, "rain3": 0, "demand3": 1},
        {"capacity": 2, "opening": None, "rain1": 0, "demand1": 1, "rain2": 2, "demand2": 0, "rain3": 0, "demand3": 1},
        {"capacity": None, "opening": 0, "rain1": 0, "demand1": 1, "rain2": 2, "demand2": 0, "rain3": 0, "demand3": 1},
    ]
    con.execute("DELETE FROM forecast")
    con.executemany("INSERT INTO forecast VALUES (?, ?, ?, ?, ?, ?, ?, ?)", [tuple(r[f] for f in fields) for r in edge_rows])
    edge_sql = [[row[0] for row in con.execute(q + " ORDER BY rowid")] for q in sqls]
    for idx, row in enumerate(edge_rows):
        py_vals = [[e[j](row) for j in range(3)] for e in engs]
        for k in range(3):
            assert norm(py_vals[k][0]) == norm(py_vals[k][1]) == norm(py_vals[k][2]), (row, k, py_vals[k])
            if isinstance(py_vals[k][0], d.Held):
                assert edge_sql[k][idx] is None, (row, k, edge_sql[k][idx])
            else:
                assert edge_sql[k][idx] == py_vals[k][0], (row, k, py_vals[k][0], edge_sql[k][idx])
    # Explicitly confirm demand3=None still gives exact overflow=1 while holding short/left
    assert edge_sql[0][1] == 1 and edge_sql[1][1] is None and edge_sql[2][1] is None, edge_sql
    # And omitting demand3 entirely works identically for three day overflow
    no_d3 = {k: v for k, v in edge_rows[1].items() if k != "demand3"}
    assert [engs[0][j](no_d3) for j in range(3)] == [1, 1, 1]
    con.execute("INSERT INTO forecast_ovf VALUES (?, ?, ?, ?, ?, ?, ?)", tuple(no_d3[f] for f in fields[:-1]))
    assert con.execute(cp.to_sql(lang, "three day overflow", sc, "forecast_ovf")).fetchone()[0] == 1

    con.close()
    print(f"ok  rain-tank three-day carry regression passed {len(cases)}/7,290 forecasts x 4 engines (pooling diffs={pool_diffs}, overall={pool_any}) + {len(edge_rows)} null/fractional probes")


def test_sql_schema_switch_cache_regression():
    """B35 SQLite repeated execution on one connection with changing schemas (b35-ticket-switch-codex-beast):
    1. Reproduces the exact 132-check matrix (cache in (0, 128) x reverse_unordered_selects in (0, 1) x 11 phases
       x 3 tasks: read ticket, first, last):
       - Confirms unqualified `to_sql(..., 'events', order_col='seq')` reproduces the 12 stale-cache hits under
         `cached_statements=128` (`add-z` and `add-main` returning `a` instead of `z`/`main`) while passing 66/66
         with `cached_statements=0`.
       - Confirms `checked_sql()` / `run_sql_table()` binds separately quoted `"schema"."table"` identifiers in
         the source FROM, keeps preflight and execution together, and passes all 132/132 checks across both
         `cached_statements=0` and `cached_statements=128`.
    2. Covers adversarial `cached_statements=128` mutations: file-DB detach/reattach with identical schema_cookie,
       in-memory detach/reattach, drop+recreate with reordered columns, table-to-view replacement, special-char
       quoted schema/table identifiers (`my.db`, `q"1`, `events.v1`), explicit `schema=...` override & missing-schema
       rejection (no fallback to other schemas), `USING (rowid)` guard with qualified schema, and unchanged default SQL.
    """
    import tempfile

    lang = d.Language()
    sc = "tables"

    def add(name, arg, steps):
        lang.programs[(name, sc)] = dict(
            program=name, scope=sc, takes=arg, gives="answer",
            says=name + " {1}", about="B35 ticket switch", source="B35",
        )
        lang.steps[(name, sc)] = [
            dict(program=name, scope=sc, step=str(i), name=n, word=w, args=a)
            for i, (n, w, a) in enumerate(steps, 1)
        ]

    for f in ("ticket", "stamp"):
        add("read " + f, "row", [("answer", "field", 'row|"' + f + '"')])
    for end in ("first", "last"):
        add(end, "rows", [
            ("ordered", "in order of", "rows|read stamp"),
            ("tickets", "each", "ordered|read ticket"),
            ("answer", end + " of", "tickets"),
        ])

    # Default unqualified SQL remains unchanged; schema=... emits separately quoted identifiers
    assert cp.to_sql(lang, "read ticket", sc, "events", order_col="seq") == (
        'SELECT src."ticket" AS answer FROM "events" AS src ORDER BY src."seq"'
    )
    assert cp.to_sql(lang, "read ticket", sc, "Events", order_col="seq", schema="z") == (
        'SELECT src."ticket" AS answer FROM "z"."Events" AS src ORDER BY src."seq"'
    )

    tasks = ("read ticket", "first", "last")
    unqualified = {t: cp.to_sql(lang, t, sc, "events", order_col="seq") for t in tasks}

    total_checks = 0
    stale_unqualified = 0
    for cache in (0, 128):
        for rev in (0, 1):
            con = sqlite3.connect(":memory:", cached_statements=cache, isolation_level=None)
            con.execute(f"PRAGMA reverse_unordered_selects = {rev}")
            for sch in ("z", "a"):
                con.execute(f"ATTACH ':memory:' AS {sch}")

            def create(sch):
                con.execute(f"CREATE TABLE {sch}.Events(seq INTEGER PRIMARY KEY DESC, stamp, ticket)")
                con.execute(f"INSERT INTO {sch}.Events VALUES (2, 1, '{sch}B'), (1, 1, '{sch}A')")

            def verify_phase(phase, want_schema):
                nonlocal total_checks, stale_unqualified
                for task in tasks:
                    want = {"first": "A", "last": "B", "read ticket": "AB"}[task]
                    expected = ",".join(want_schema + x for x in want) if want_schema else "held"
                    # Measure unqualified statement-cache behavior
                    try:
                        cp.check_sql_table(con, "events", lang, task, sc, order_col="seq")
                        got_unq = ",".join(row[0] for row in con.execute(unqualified[task]))
                    except cp.SQLTableError:
                        got_unq = "held"
                    if got_unq != expected:
                        assert cache == 128 and phase in ("add-z", "add-main"), (cache, rev, phase, task, expected, got_unq)
                        stale_unqualified += 1

                    # Checked execution binds resolved "schema"."table" and keeps preflight + execution together
                    if want_schema is None:
                        try:
                            cp.run_sql_table(con, "events", lang, task, sc, order_col="seq")
                            raise AssertionError(f"expected hold for {(cache, rev, phase, task)}")
                        except cp.SQLTableError:
                            pass
                    else:
                        q_sql = cp.checked_sql(con, "events", lang, task, sc, order_col="seq")
                        assert f'FROM "{want_schema}"."Events" AS src' in q_sql, (phase, task, q_sql)
                        rows = cp.run_sql_table(con, "events", lang, task, sc, order_col="seq")
                        got_checked = ",".join(row[0] for row in rows)
                        assert got_checked == expected, (cache, rev, phase, task, expected, got_checked)
                    total_checks += 1

            for sch in ("a", "z", "main", "temp"):
                create(sch)
                verify_phase("add-" + sch, sch)
            con.execute("SAVEPOINT trial")
            con.execute("UPDATE temp.Events SET seq = NULL WHERE seq = 1")
            verify_phase("invalid", None)
            con.execute("DROP TABLE temp.Events")
            verify_phase("drop-in-trial", "main")
            con.execute("ROLLBACK TO trial")
            con.execute("RELEASE trial")
            verify_phase("restored", "temp")
            for sch, nxt in [("temp", "main"), ("main", "z")]:
                con.execute(f"DROP TABLE {sch}.Events")
                verify_phase("drop-" + sch, nxt)
            con.execute("DETACH z")
            verify_phase("detach", "a")
            con.execute("ATTACH ':memory:' AS z")
            create("z")
            verify_phase("reattach", "a")
            con.close()

    assert total_checks == 132, total_checks
    assert stale_unqualified == 12, stale_unqualified

    # Adversarial cached_statements=128 mutations with schema-qualified run_sql_table()
    with tempfile.TemporaryDirectory() as td:
        db1 = os.path.join(td, "db1.sqlite")
        db2 = os.path.join(td, "db2.sqlite")
        for path, tag in [(db1, "D1"), (db2, "D2")]:
            c = sqlite3.connect(path)
            c.execute("CREATE TABLE Events(seq INTEGER PRIMARY KEY DESC, stamp, ticket)")
            c.execute("INSERT INTO Events VALUES (2, 1, ?), (1, 1, ?)", (tag + "B", tag + "A"))
            c.commit()
            c.close()

        con = sqlite3.connect(":memory:", cached_statements=128, isolation_level=None)
        con.execute("ATTACH ? AS z", (db1,))
        assert [r[0] for r in cp.run_sql_table(con, "events", lang, "read ticket", sc, order_col="seq")] == ["D1A", "D1B"]
        con.execute("DETACH z")
        con.execute("ATTACH ? AS z", (db2,))
        assert [r[0] for r in cp.run_sql_table(con, "events", lang, "read ticket", sc, order_col="seq")] == ["D2A", "D2B"]
        assert cp.run_sql_table(con, "events", lang, "first", sc, order_col="seq") == [("D2A", None)]
        con.execute("DETACH z")

        # Drop+recreate with reordered columns, then replace with view in main
        con.execute("CREATE TABLE main.Events(seq INTEGER PRIMARY KEY DESC, stamp, ticket)")
        con.execute("INSERT INTO main.Events VALUES (2, 1, 'T1B'), (1, 1, 'T1A')")
        assert [r[0] for r in cp.run_sql_table(con, "events", lang, "read ticket", sc, order_col="seq")] == ["T1A", "T1B"]
        con.execute("DROP TABLE main.Events")
        con.execute("CREATE TABLE main.Events(ticket, stamp, seq INTEGER PRIMARY KEY DESC)")
        con.execute("INSERT INTO main.Events VALUES ('T2B', 1, 2), ('T2A', 1, 1)")
        assert [r[0] for r in cp.run_sql_table(con, "events", lang, "read ticket", sc, order_col="seq")] == ["T2A", "T2B"]
        con.execute("DROP TABLE main.Events")
        con.execute("CREATE TABLE main.Backing(seq INTEGER, stamp, ticket)")
        con.execute("INSERT INTO main.Backing VALUES (2, 1, 'V1B'), (1, 1, 'V1A')")
        con.execute("CREATE VIEW main.Events AS SELECT seq, stamp, ticket FROM main.Backing")
        assert [r[0] for r in cp.run_sql_table(con, "events", lang, "read ticket", sc, order_col="seq")] == ["V1A", "V1B"]

        # Explicit schema override ignores broken temp shadow, and missing schema does not fall back
        con.execute("CREATE TEMP TABLE Events(seq INTEGER PRIMARY KEY DESC, stamp, ticket)")
        con.execute("INSERT INTO temp.Events VALUES (NULL, 1, 'BAD')")
        try:
            cp.run_sql_table(con, "events", lang, "first", sc, order_col="seq")
            raise AssertionError("expected temp shadow hold")
        except cp.SQLTableError as exc:
            assert "NULL or non-integer" in str(exc), exc
        assert cp.run_sql_table(con, "events", lang, "first", sc, order_col="seq", schema="MAIN") == [("V1A", None)]
        probs_missing = cp.sql_table_problems(con, "events", lang, "first", sc, order_col="seq", schema="no_such_schema")
        assert any("not found in schema 'no_such_schema'" in p for p in probs_missing), probs_missing
        probs_bad_sch = cp.sql_table_problems(con, "events", lang, "first", sc, order_col="seq", schema="")
        assert any("non-empty schema" in p for p in probs_bad_sch), probs_bad_sch
        try:
            cp.to_sql(lang, "first", sc, "events", schema="")
            raise AssertionError("expected ValueError for empty schema")
        except ValueError:
            pass

        # Special characters in separately quoted schema and table names + qualified USING (rowid) guard
        con.execute('ATTACH \':memory:\' AS "my.db""q"')
        con.execute('CREATE TABLE "my.db""q"."events.v1"(rowid INTEGER PRIMARY KEY, stamp, ticket)')
        con.execute('INSERT INTO "my.db""q"."events.v1" VALUES (2, 1, \'QB\'), (1, 1, \'QA\')')
        q_special = cp.checked_sql(con, "events.v1", lang, "first", sc, order_col="rowid", schema='my.db"q')
        assert '"my.db""q"."events.v1"' in q_special, q_special
        assert cp.run_sql_table(con, "events.v1", lang, "first", sc, order_col="rowid", schema='my.db"q') == [("QA", None)]
        assert [r[0] for r in cp.run_sql_table(con, "events.v1", lang, "read ticket", sc, order_col="rowid", schema='my.db"q')] == ["QA", "QB"]
        con.close()

    print(
        f"ok  SQLite schema-switch statement-cache regression verified "
        f"({total_checks}/132 checked passes across cache 0/128; {stale_unqualified}/12 unqualified stale hits reproduced + file/view/quoting/schema-override guards)"
    )


def test_sql_add_up_order_boundary_regression():
    """B35 SQLite `add up` source-order preservation & signed 64-bit boundary regression (b35-prefix-sum-codex-beast):
    1. Exact 108-check matrix from b35-prefix-sum-codex-beast:
       - ordinary `(30, -20, 10)`, upper `(M, -1, 1)`, lower `(-M, 2, -2)` where `M = 2**63 - 1`
       - x 6 insertion permutations x `reverse_unordered_selects` in (0, 1) x 3 prefix lengths (1..3).
       - All 4 engines (interpreter, loaded Python, standalone Python, SQLite `to_sql` + `run_sql_table`) match
         the single-pass event-order oracle 108/108.
    2. Reverse-order overflow traps `(-1, 1, M)` and `(2, -2, -M)` (fit forward, overflow if scanned backwards),
       INT64_MIN intermediate boundary `(-M, -1, 1)`, float order sensitivity `(1e16, -1e16, 1.0)` vs
       `(1e16, 1.0, -1e16)`, empty set, held entry alongside boundary values, `in order of` + `add up`, and
       correlated `add up` over `keep` inside `each`.
    """
    lang = d.Language()
    sc = "tables"

    def add(name, arg, steps):
        lang.programs[(name, sc)] = dict(
            program=name, scope=sc, takes=arg, gives="answer",
            says=name + " {1}", about="B35 prefix sum", source="B35",
        )
        lang.steps[(name, sc)] = [
            dict(program=name, scope=sc, step=str(i), name=n, word=w, args=a)
            for i, (n, w, a) in enumerate(steps, 1)
        ]

    add("posted amount", "entry", [("answer", "field", 'entry|"amount"')])
    add("posted seq", "entry", [("answer", "field", 'entry|"seq"')])
    add("posted total", "entries", [
        ("amounts", "each", "entries|posted amount"),
        ("answer", "add up", "amounts"),
    ])
    add("ordered posted total", "entries", [
        ("ordered", "in order of", "entries|posted seq"),
        ("amounts", "each", "ordered|posted amount"),
        ("answer", "add up", "amounts"),
    ])
    add("is at or before cut", "v", [("answer", "at least", "cut|v")])
    add("val keeps capped sum", "cut", [
        ("upto", "keep", "amounts|is at or before cut"),
        ("answer", "add up", "upto"),
    ])
    add("max capped sum", "entries", [
        ("amounts", "each", "entries|posted amount"),
        ("totals", "each", "amounts|val keeps capped sum"),
        ("answer", "first of", "totals"),
    ])

    eng = engines(lang, "posted total", sc, "entries")
    sql = cp.to_sql(lang, "posted total", sc, "ledger", order_col="seq")
    sql_in_order = cp.to_sql(lang, "ordered posted total", sc, "ledger")

    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE ledger(seq INTEGER NOT NULL UNIQUE, amount NOT NULL)")
    M = 2**63 - 1

    core_histories = [
        ("ordinary", (30, -20, 10)),
        ("upper", (M, -1, 1)),
        ("lower", (-M, 2, -2)),
    ]
    extra_histories = [
        ("upper_revtrap", (-1, 1, M)),
        ("lower_revtrap", (2, -2, -M)),
        ("int64_min_mid", (-M, -1, 1)),
    ]

    def run_histories(histories):
        count = 0
        for label, amounts in histories:
            for rev in (0, 1):
                con.execute(f"PRAGMA reverse_unordered_selects = {rev}")
                for perm in itertools.permutations(range(len(amounts))):
                    balance = 0
                    for end in range(1, len(amounts) + 1):
                        balance += amounts[end - 1]
                        rows = [{"seq": i + 1, "amount": amounts[i]} for i in perm if i < end]
                        ordered_rows = [{"seq": i + 1, "amount": amounts[i]} for i in range(end)]
                        assert eng[0](ordered_rows) == eng[1](ordered_rows) == eng[2](ordered_rows) == balance, (
                            label, rev, perm, end, balance,
                        )
                        con.execute("DELETE FROM ledger")
                        con.executemany("INSERT INTO ledger VALUES (:seq, :amount)", rows)
                        assert cp.sql_table_problems(con, "ledger", lang, "posted total", sc, order_col="seq") == []
                        assert con.execute(sql).fetchall() == [(balance, None)], (label, rev, perm, end, balance)
                        assert cp.run_sql_table(con, "ledger", lang, "posted total", sc, order_col="seq") == [(balance, None)]
                        assert con.execute(sql_in_order).fetchall() == [(balance, None)], (label, rev, perm, end, balance)
                        count += 1
        return count

    core_checks = run_histories(core_histories)
    extra_checks = run_histories(extra_histories)
    assert core_checks == 108 and extra_checks == 108, (core_checks, extra_checks)

    # SQLite float order determinism across all insertion permutations & scan directions
    # (works on both pre-3.43 naive float SUM and 3.43+ Kahan-compensated float SUM):
    float_checks = 0
    for amounts, fixed_want in [((1e16, -1e16, 1.0), 1.0), ((1e16, 1.0, -1e16), None)]:
        con.execute("PRAGMA reverse_unordered_selects = 0")
        con.execute("DELETE FROM ledger")
        con.executemany("INSERT INTO ledger VALUES (?, ?)", [(i + 1, v) for i, v in enumerate(amounts)])
        baseline = cp.run_sql_table(con, "ledger", lang, "posted total", sc, order_col="seq")
        if fixed_want is not None:
            assert baseline == [(fixed_want, None)], (amounts, baseline)
        for rev in (0, 1):
            con.execute(f"PRAGMA reverse_unordered_selects = {rev}")
            for perm in itertools.permutations(range(3)):
                con.execute("DELETE FROM ledger")
                con.executemany("INSERT INTO ledger VALUES (?, ?)", [(i + 1, amounts[i]) for i in perm])
                assert cp.run_sql_table(con, "ledger", lang, "posted total", sc, order_col="seq") == baseline
                float_checks += 1
    assert float_checks == 24, float_checks

    # Empty table -> 0, and held/NULL entry alongside boundary values returns hold without overflow
    con.execute("DELETE FROM ledger")
    assert cp.run_sql_table(con, "ledger", lang, "posted total", sc, order_col="seq") == [(0, None)]
    con.execute("CREATE TABLE ledger_null(seq INTEGER NOT NULL UNIQUE, amount)")
    con.executemany("INSERT INTO ledger_null VALUES (?, ?)", [(1, M), (3, 1), (2, None)])
    assert cp.run_sql_table(con, "ledger_null", lang, "posted total", sc, order_col="seq") == [(None, None)]

    # Correlated add up over keep inside each (depth > 0) preserves source order even at M boundary:
    # first element is M, so keeping amounts <= M keeps all three [M, -1, 1] in source order -> sum M.
    corr_eng = engines(lang, "max capped sum", sc, "entries")
    corr_ordered = [{"seq": 1, "amount": M}, {"seq": 2, "amount": -1}, {"seq": 3, "amount": 1}]
    assert corr_eng[0](corr_ordered) == corr_eng[1](corr_ordered) == corr_eng[2](corr_ordered) == M
    for rev in (0, 1):
        con.execute(f"PRAGMA reverse_unordered_selects = {rev}")
        for perm in itertools.permutations(range(3)):
            con.execute("DELETE FROM ledger")
            con.executemany(
                "INSERT INTO ledger VALUES (:seq, :amount)",
                [corr_ordered[i] for i in perm],
            )
            assert cp.run_sql_table(con, "ledger", lang, "max capped sum", sc, order_col="seq") == [(M, None)]
    con.close()

    print(
        f"ok  SQLite add up order & boundary regression verified "
        f"({core_checks}/108 codex-beast checks + {extra_checks}/108 reverse-trap/INT64_MIN checks + {float_checks}/24 float-order checks + empty/null/correlated)"
    )


def test_running_total_core():
    """B35 running total core word + SQL held when / unsure as / scalar-list output (b35-running-codex-derpy)."""
    lang = d.Language()
    sc = "tables"

    def add_prog(name, takes, steps):
        key = (name, sc)
        lang.programs[key] = dict(
            program=name, scope=sc, takes=takes, gives="answer",
            says=name + " {1}", about="running total core test", source="B35",
        )
        lang.steps[key] = [
            dict(program=name, scope=sc, step=str(i), name=n, word=w, args=a)
            for i, (n, w, a) in enumerate(steps, 1)
        ]

    add_prog("raw seq", "posting", [("answer", "field", 'posting|"seq"')])
    add_prog("raw amt", "posting", [("answer", "field", 'posting|"amount"')])
    add_prog("raw running", "postings", [
        ("ordered", "in order of", "postings|raw seq"),
        ("amounts", "each", "ordered|raw amt"),
        ("answer", "running total", "amounts"),
    ])
    add_prog("whole amt", "posting", [("answer", "whole number field", 'posting|"amount"')])
    add_prog("checked running", "postings", [
        ("ordered", "in order of", "postings|raw seq"),
        ("amounts", "each", "ordered|whole amt"),
        ("answer", "running total", "amounts"),
    ])
    # Row-level held when & unsure as SQL parity probes
    add_prog("row held when", "row", [
        ("v", "whole number field", 'row|"v"'),
        ("neg", "less than", "v|0"),
        ("answer", "held when", 'neg|v|"negative value"'),
    ])
    add_prog("row unsure either", "row", [
        ("v", "whole number field", 'row|"v"'),
        ("ok", "at least", "v|0"),
        ("bad", "unsure as", '"cannot judge"|"negative value"'),
        ("answer", "either", "ok|v|bad"),
    ])

    assert cp.sql_kind(lang, "raw running", sc) == "list"
    assert cp.sql_kind(lang, "checked running", sc) == "list"
    assert cp.sql_kind(lang, "row held when", sc) == "row"
    assert cp.sql_kind(lang, "row unsure either", sc) == "row"

    eng = engines(lang, "raw running", sc, "postings")
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE journal(seq, amount)")
    sql = cp.checked_sql(con, "journal", lang, "raw running", sc, order_col="seq")

    M = 2 ** 63 - 1
    # Exact codex-derpy histories including INT64_MIN (-M - 1) and all permutations x reverse_unordered_selects
    codex_histories = [(), (0,), (30, -20, 30, -50), (M, -1, 1), (-M - 1, 1, -1)]
    seq_keys = (-4, 2, 11, 19)
    perm_checks = 0
    for amounts in codex_histories:
        entries = [{"seq": s, "amount": a} for s, a in zip(seq_keys, amounts)]
        expected = list(itertools.accumulate(amounts))
        for perm in itertools.permutations(entries):
            rows = list(perm)
            for fn in eng:
                assert fn(rows) == expected, (amounts, rows, fn(rows), expected)
            con.execute("DELETE FROM journal")
            con.executemany("INSERT INTO journal VALUES (:seq, :amount)", rows)
            for rev in (0, 1):
                con.execute(f"PRAGMA reverse_unordered_selects = {rev}")
                got = con.execute(sql).fetchall()
                assert got == [(v, None) for v in expected], (amounts, rows, rev, got, expected)
            perm_checks += 1
    assert perm_checks == 38, perm_checks

    # Large zero-crossing history staying inside signed 64-bit integer at every step
    crossing = [M, -M, -M - 1, M, 1]
    want_cross = [M, 0, -M - 1, -1, 0]
    cross_rows = [{"seq": i, "amount": a} for i, a in enumerate(crossing, 1)]
    for fn in eng:
        assert fn(list(reversed(cross_rows))) == want_cross
    con.execute("DELETE FROM journal")
    con.executemany("INSERT INTO journal VALUES (:seq, :amount)", reversed(cross_rows))
    assert cp.run_sql_table(con, "journal", lang, "raw running", sc, order_col="seq") == [(v, None) for v in want_cross]

    # Genuine 64-bit integer overflows: Python exact ints, SQLite cleanly holds from first overflowing step onward
    for amounts, first_bad_idx in [
        ([M, 1, -1], 1),
        ([-M - 1, -1, 1], 1),
        ([M, M, -M, -M], 1),
        ([-M - 1, -M - 1], 1),
    ]:
        rows = [{"seq": i, "amount": a} for i, a in enumerate(amounts, 1)]
        py_want = list(itertools.accumulate(amounts))
        for fn in eng:
            assert fn(rows) == py_want
        con.execute("DELETE FROM journal")
        con.executemany("INSERT INTO journal VALUES (:seq, :amount)", rows)
        got = cp.run_sql_table(con, "journal", lang, "raw running", sc, order_col="seq")
        for idx, (ans, rsn) in enumerate(got):
            if idx < first_bad_idx:
                assert ans == py_want[idx] and rsn is None, (amounts, idx, got)
            else:
                assert ans is None and rsn == "running total outside 64-bit integer range", (amounts, idx, got)

    # Mixed ints + floats: preserve exact integer subtotal up to first finite real item (b35-ledger-prefix-codex-beast)
    float_rows = [{"seq": 1, "amount": 1}, {"seq": 2, "amount": 0.5}, {"seq": 3, "amount": -2}]
    for fn in eng:
        assert fn(float_rows) == [1, 1.5, -0.5]
    con.execute("DELETE FROM journal")
    con.executemany("INSERT INTO journal VALUES (:seq, :amount)", float_rows)
    assert cp.run_sql_table(con, "journal", lang, "raw running", sc, order_col="seq") == [
        (1, None), (1.5, None), (-0.5, None),
    ]

    # All 20 mixed-sign prefix-cancellation regressions across powers 2^53..2^62 (both signs):
    # [s*(2^k + 1), -s*(2^k), -s*0.5] must return [s*(2^k + 1), s, s*0.5], never flipping sign to -s*0.5!
    mixed_prefix_checks = 0
    for k, s in itertools.product(range(53, 63), (-1, 1)):
        n = 2 ** k + 1
        seq_vals = [s * n, -s * (n - 1), -s * 0.5]
        want = [s * n, s, s * 0.5]
        rows = [{"seq": M - i, "amount": v} for i, v in enumerate(reversed(seq_vals))][::-1]
        for fn in eng:
            got_py = fn(rows)
            assert got_py == want and type(got_py[0]) is int and type(got_py[1]) is int and type(got_py[2]) is float, (
                k, s, got_py, want
            )
        con.execute("DELETE FROM journal")
        con.executemany("INSERT INTO journal VALUES (:seq, :amount)", rows)
        for rev in (0, 1):
            con.execute(f"PRAGMA reverse_unordered_selects = {rev}")
            got_sql = con.execute(sql).fetchall()
            assert got_sql == [(v, None) for v in want], (k, s, rev, got_sql, want)
            assert type(got_sql[0][0]) is int and type(got_sql[1][0]) is int and type(got_sql[2][0]) is float
        # Collapsed-prefix control [s, -s*0.5]
        con.execute("DELETE FROM journal")
        con.executemany("INSERT INTO journal VALUES (?, ?)", [(1, s), (2, -s * 0.5)])
        assert con.execute(sql).fetchall() == [(s, None), (s * 0.5, None)]
        mixed_prefix_checks += 1
    con.execute("PRAGMA reverse_unordered_selects = 0")
    assert mixed_prefix_checks == 20, mixed_prefix_checks

    # Independent transition probes (real-zero trigger, int after real, INT64_MAX/MIN cancel & direct transition,
    # first-item real, and integer overflow / missing value BEFORE first real item)
    for seq_vals, want in [
        ([2 ** 53 + 1, -(2 ** 53), 0.0, -0.5], [2 ** 53 + 1, 1, 1.0, 0.5]),
        ([2 ** 53 + 1, -(2 ** 53), -0.5, 2], [2 ** 53 + 1, 1, 0.5, 2.5]),
        ([M, -M + 1, -0.5], [M, 1, 0.5]),
        ([-M - 1, M, 0.5], [-M - 1, -1, -0.5]),
        ([M, 0.5], [M, float(M) + 0.5]),
        ([-M - 1, 0.5], [-M - 1, float(-M - 1) + 0.5]),
        ([0.5, 1, -2], [0.5, 1.5, -0.5]),
    ]:
        rows = [{"seq": i, "amount": v} for i, v in enumerate(seq_vals, 1)]
        for fn in eng:
            assert fn(rows) == want, (seq_vals, fn(rows), want)
        con.execute("DELETE FROM journal")
        con.executemany("INSERT INTO journal VALUES (:seq, :amount)", rows)
        assert cp.run_sql_table(con, "journal", lang, "raw running", sc, order_col="seq") == [
            (v, None) for v in want
        ], (seq_vals, want)

    for ovf_seq, first_bad_idx in [([M, 1, -M, 0.5], 1), ([M, 1, 0.5], 1), ([-M - 1, -1, 0.5], 1)]:
        rows = [{"seq": i, "amount": v} for i, v in enumerate(ovf_seq, 1)]
        con.execute("DELETE FROM journal")
        con.executemany("INSERT INTO journal VALUES (:seq, :amount)", rows)
        got = cp.run_sql_table(con, "journal", lang, "raw running", sc, order_col="seq")
        assert got[0] == (ovf_seq[0], None)
        for ans, rsn in got[first_bad_idx:]:
            assert ans is None and rsn == "running total outside 64-bit integer range", (ovf_seq, got)

    con.execute("DELETE FROM journal")
    con.executemany("INSERT INTO journal VALUES (?, ?)", [(1, M), (2, -M), (3, None), (4, 0.5)])
    assert cp.run_sql_table(con, "journal", lang, "raw running", sc, order_col="seq") == [
        (M, None), (0, None),
        (None, "a missing value in running total"),
        (None, "a missing value in running total"),
    ]

    for bad_seq_amounts, expect_prefix, expect_substr in [
        ([1, 1e308, 1e308], [1, 1e308], "outside finite range"),
        ([1, float("inf"), 2], [1], "not a finite number"),
        ([10, None, 5], [10], "missing value in running total"),
        ([10, "5", 5], [10], "is not a number"),
    ]:
        rows = [{"seq": i, "amount": a} for i, a in enumerate(bad_seq_amounts, 1)]
        for fn in eng:
            res = fn(rows)
            assert res[:len(expect_prefix)] == expect_prefix
            for item in res[len(expect_prefix):]:
                assert type(item).__name__ == "Held" and expect_substr in item.note, (bad_seq_amounts, res)
        con.execute("DELETE FROM journal")
        con.executemany("INSERT INTO journal VALUES (:seq, :amount)", rows)
        got = cp.run_sql_table(con, "journal", lang, "raw running", sc, order_col="seq")
        assert got[:len(expect_prefix)] == [(v, None) for v in expect_prefix], (bad_seq_amounts, got)
        for ans, rsn in got[len(expect_prefix):]:
            assert ans is None and rsn is not None and expect_substr in rsn, (bad_seq_amounts, got)

    # Python bool is rejected as non-number, and Held/None outer inputs propagate cleanly
    assert norm(d.running_total([10, True, 5])) == [
        10, ("Held", "cannot judge", "True is not a number"), ("Held", "cannot judge", "True is not a number"),
    ]
    assert d.running_total(d.Held("outer", "missing")) == d.Held("outer", "missing")
    assert d.running_total(None) == d.Held("nothing to take the running total of", "missing")

    # Multiple bad rows preserve the FIRST failure reason through subsequent postings
    chk_eng = engines(lang, "checked running", sc, "postings")
    multi_bad = [{"seq": 1, "amount": 5}, {"seq": 2, "amount": None}, {"seq": 3, "amount": "oops"}]
    for fn in chk_eng:
        res = fn(multi_bad)
        assert res[0] == 5
        assert norm(res[1]) == norm(res[2]) == ("Held", "missing", "amount is blank")
    con.execute("DELETE FROM journal")
    con.executemany("INSERT INTO journal VALUES (:seq, :amount)", multi_bad)
    assert cp.run_sql_table(con, "journal", lang, "checked running", sc, order_col="seq") == [
        (5, None), (None, "amount is blank"), (None, "amount is blank"),
    ]

    # Row-level held when & unsure as 4-way parity (untaken either branch never leaks hold)
    con.execute("CREATE TABLE vals(id, v)")
    row_cases = [0, 5, -3, None, "abc"]
    con.executemany("INSERT INTO vals VALUES (?, ?)", [(i, v) for i, v in enumerate(row_cases, 1)])
    for pname in ("row held when", "row unsure either"):
        r_eng = engines(lang, pname, sc, "row")
        sql_rows = cp.run_sql_table(con, "vals", lang, pname, sc, order_col="id")
        for v, (s_ans, s_rsn) in zip(row_cases, sql_rows):
            py_vals = [fn({"v": v}) for fn in r_eng]
            assert norm(py_vals[0]) == norm(py_vals[1]) == norm(py_vals[2])
            if isinstance(py_vals[0], d.Held):
                assert s_ans is None and s_rsn == py_vals[0].note, (pname, v, py_vals[0], (s_ans, s_rsn))
            else:
                assert s_ans == py_vals[0] and s_rsn is None, (pname, v, py_vals[0], (s_ans, s_rsn))
    con.close()
    print(
        f"ok  core running total & SQL held when/unsure as/list verified "
        f"({perm_checks}/38 codex-derpy permutations x 4 engines, INT64_MIN/MAX, overflow holds, floats, holds)"
    )


def test_ledger_running_balances_and_overdraft():
    """B35 packs/ledger: running balances, ever overdrawn (3,906-case reference + 1,500-case perm matrix), and closing balance."""
    lang = d.Language(packs=["ledger"])
    sc = "business/ledger"

    assert cp.sql_kind(lang, "posting sequence", sc) == "row"
    assert cp.sql_kind(lang, "posting amount", sc) == "row"
    assert cp.sql_kind(lang, "running balances", sc) == "list"
    assert cp.sql_kind(lang, "ever overdrawn", sc) == "table"
    assert cp.sql_kind(lang, "closing balance", sc) == "table"

    rb_eng = engines(lang, "running balances", sc, "postings")
    eo_eng = engines(lang, "ever overdrawn", sc, "postings")
    cb_eng = engines(lang, "closing balance", sc, "postings")

    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE ledger(seq, amount)")
    sql_rb = cp.checked_sql(con, "ledger", lang, "running balances", sc)
    sql_eo = cp.checked_sql(con, "ledger", lang, "ever overdrawn", sc)
    sql_cb = cp.checked_sql(con, "ledger", lang, "closing balance", sc)

    M = 2 ** 63 - 1
    # 1. Shuffled unique postings: running balances, ever overdrawn, closing balance (4-way parity)
    seq_keys = (-4, 2, 11, 19)
    for amounts in [(), (0,), (30, -20, 30, -50), (M, -1, 1), (-M, 1, -1)]:
        entries = [{"seq": s, "amount": a} for s, a in zip(seq_keys, amounts)]
        want_rb = list(itertools.accumulate(amounts))
        want_eo = any(b < 0 for b in want_rb)
        want_cb = want_rb[-1] if want_rb else 0
        for perm in itertools.permutations(entries):
            rows = list(perm)
            for fn in rb_eng:
                assert fn(rows) == want_rb
            for fn in eo_eng:
                assert fn(rows) is want_eo
            for fn in cb_eng:
                assert fn(rows) == want_cb
            con.execute("DELETE FROM ledger")
            con.executemany("INSERT INTO ledger VALUES (:seq, :amount)", rows)
            for rev in (0, 1):
                con.execute(f"PRAGMA reverse_unordered_selects = {rev}")
                assert con.execute(sql_rb).fetchall() == [(v, None) for v in want_rb]
                assert con.execute(sql_eo).fetchall() == [(int(want_eo), None)]
                assert con.execute(sql_cb).fetchall() == [(want_cb, None)]

    # 2. Full 3,906-history overdraft reference matrix (lengths 0..5, amounts in -2..+2, reverse insertion)
    ref_checks = 0
    recovered_3 = 0
    shortcut4_cases = 0
    for size in range(6):
        for amounts in itertools.product(range(-2, 3), repeat=size):
            balances = list(itertools.accumulate(amounts))
            want_eo = any(b < 0 for b in balances)
            want_cb = balances[-1] if balances else 0
            if size == 3 and want_eo and want_cb >= 0:
                recovered_3 += 1
            if size == 4 and amounts in ((1, -2, 1, 0), (1, 0, -2, 1)):
                assert want_eo is True and want_cb == 0
                shortcut4_cases += 1
            rows = [{"seq": i, "amount": a} for i, a in reversed(list(enumerate(amounts, 1)))]
            assert eo_eng[0](rows) is want_eo
            assert eo_eng[1](rows) is want_eo
            assert eo_eng[2](rows) is want_eo
            assert cb_eng[0](rows) == cb_eng[1](rows) == cb_eng[2](rows) == want_cb
            assert rb_eng[0](rows) == rb_eng[1](rows) == rb_eng[2](rows) == balances
            con.execute("DELETE FROM ledger")
            con.executemany("INSERT INTO ledger VALUES (:seq, :amount)", rows)
            assert con.execute(sql_eo).fetchall() == [(int(want_eo), None)], (amounts, rows)
            assert con.execute(sql_cb).fetchall() == [(want_cb, None)], (amounts, rows)
            assert con.execute(sql_rb).fetchall() == [(v, None) for v in balances], (amounts, rows)
            ref_checks += 1
    assert ref_checks == 3906 and recovered_3 == 21 and shortcut4_cases == 2, (ref_checks, recovered_3, shortcut4_cases)

    # 3. Exact 1,500 SQLite checks on 3-posting histories (125 histories x 6 permutations x 2 reverse_unordered_selects)
    perm3_checks = 0
    for amounts in itertools.product(range(-2, 3), repeat=3):
        balances = list(itertools.accumulate(amounts))
        want_eo = any(b < 0 for b in balances)
        want_cb = balances[-1]
        base_rows = [{"seq": i, "amount": a} for i, a in enumerate(amounts, 1)]
        for perm in itertools.permutations(base_rows):
            con.execute("DELETE FROM ledger")
            con.executemany("INSERT INTO ledger VALUES (:seq, :amount)", perm)
            for rev in (0, 1):
                con.execute(f"PRAGMA reverse_unordered_selects = {rev}")
                assert con.execute(sql_eo).fetchall() == [(int(want_eo), None)]
                assert con.execute(sql_cb).fetchall() == [(want_cb, None)]
                perm3_checks += 1
    assert perm3_checks == 1500, perm3_checks
    con.execute("PRAGMA reverse_unordered_selects = 0")

    # 4. Tied sequences MUST hold across all 4 engines (never silently return [10, 10])
    tied_base = [{"seq": 2, "amount": 30}, {"seq": 2, "amount": -20}]
    for perm in itertools.permutations(tied_base):
        rows = list(perm)
        for eng_set in (rb_eng, eo_eng, cb_eng):
            for fn in eng_set:
                assert norm(fn(rows)) == ("Held", None, "duplicate sequence number"), (rows, fn(rows))
        con.execute("DELETE FROM ledger")
        con.executemany("INSERT INTO ledger VALUES (:seq, :amount)", rows)
        assert con.execute(sql_rb).fetchall() == [(None, "duplicate sequence number")]
        assert con.execute(sql_eo).fetchall() == [(None, "duplicate sequence number")]
        assert con.execute(sql_cb).fetchall() == [(None, "duplicate sequence number")]
        # Preflight with order_col="seq" ALSO rejects duplicate seq at the SQL boundary
        probs = cp.sql_table_problems(con, "ledger", lang, "running balances", sc, order_col="seq")
        assert any("duplicate ordinal" in p for p in probs), probs

    # 5. Ambiguous/invalid sequences & unknown/invalid amounts hold cleanly across all 4 engines
    seq_bad_cases = [
        ([{"seq": 1, "amount": 10}, {"seq": None, "amount": 5}], "seq is blank"),
        ([{"seq": None, "amount": 10}, {"seq": None, "amount": 5}], "seq is blank"),
        ([{"seq": "2", "amount": 10}], "is not a whole number"),
        ([{"seq": 1.0, "amount": 10}], "is not a whole number"),
    ]
    for rows, expect_substr in seq_bad_cases:
        for eng_set in (rb_eng, eo_eng, cb_eng):
            for fn in eng_set:
                got = fn(rows)
                assert type(got).__name__ == "Held" and expect_substr in got.note, (rows, got)
        con.execute("DELETE FROM ledger")
        con.executemany("INSERT INTO ledger VALUES (:seq, :amount)", rows)
        for q in (sql_rb, sql_eo, sql_cb):
            got_sql = con.execute(q).fetchall()
            assert len(got_sql) == 1 and got_sql[0][0] is None and expect_substr in got_sql[0][1], (rows, got_sql)

    # Python-only non-SQLite shapes (missing dict key, Python bool)
    for py_rows, expect_substr in [
        ([{"amount": 10}], "seq is blank"),
        ([{"seq": True, "amount": 10}], "is not a whole number"),
        ([{"seq": 1}], "amount is blank"),
        ([{"seq": 1, "amount": True}], "is not a whole number"),
    ]:
        for fn in eo_eng + cb_eng:
            got = fn(py_rows)
            assert type(got).__name__ == "Held" and expect_substr in got.note, (py_rows, got)

    # Unknown / invalid amounts (after both positive AND negative prior balances) hold across all 4 engines
    amt_bad_cases = [
        ([{"seq": 1, "amount": 5}, {"seq": 2, "amount": None}], [5], "amount is blank"),
        ([{"seq": 1, "amount": -5}, {"seq": 2, "amount": None}], [-5], "amount is blank"),
        ([{"seq": 1, "amount": 5}, {"seq": 2, "amount": "10"}, {"seq": 3, "amount": 1}], [5], "is not a whole number"),
        ([{"seq": 1, "amount": -5}, {"seq": 2, "amount": 1.5}], [-5], "is not a whole number"),
    ]
    for rows, want_prefix, expect_substr in amt_bad_cases:
        for fn in rb_eng:
            res = fn(rows)
            assert res[:len(want_prefix)] == want_prefix
            for item in res[len(want_prefix):]:
                assert type(item).__name__ == "Held" and expect_substr in item.note, (rows, res)
        for fn in eo_eng + cb_eng:
            got = fn(rows)
            assert type(got).__name__ == "Held" and expect_substr in got.note, (rows, got)
        con.execute("DELETE FROM ledger")
        con.executemany("INSERT INTO ledger VALUES (:seq, :amount)", rows)
        got_rb = con.execute(sql_rb).fetchall()
        assert got_rb[:len(want_prefix)] == [(v, None) for v in want_prefix]
        for ans, rsn in got_rb[len(want_prefix):]:
            assert ans is None and expect_substr in rsn, (rows, got_rb)
        for q in (sql_eo, sql_cb):
            got_sc = con.execute(q).fetchall()
            assert len(got_sc) == 1 and got_sc[0][0] is None and expect_substr in got_sc[0][1], (rows, got_sc)

    # 6. SQLite 64-bit intermediate overflow in ledger pack holds cleanly (no OperationalError),
    # plus full 343-history boundary grid & first-overflow-before-missing checks (b35-ledger-prefix-codex-beast)
    con.execute("DELETE FROM ledger")
    con.executemany("INSERT INTO ledger VALUES (?, ?)", [(1, M), (2, 1), (3, -1)])
    assert con.execute(sql_rb).fetchall() == [
        (M, None),
        (None, "running total outside 64-bit integer range"),
        (None, "running total outside 64-bit integer range"),
    ]
    assert con.execute(sql_eo).fetchall() == [(None, "running total outside 64-bit integer range")]
    assert con.execute(sql_cb).fetchall() == [(None, "running total outside 64-bit integer range")]

    ovf_hold = (None, "running total outside 64-bit integer range")
    bound_counts = [0, 0, 0]
    for amounts in itertools.product((-M, -(10 ** 9), -1, 0, 1, 10 ** 9, M), repeat=3):
        balances = list(itertools.accumulate(amounts))
        rows = [{"seq": M - i, "amount": v} for i, v in enumerate(reversed(amounts))]
        con.execute("DELETE FROM ledger")
        con.executemany("INSERT INTO ledger VALUES (:seq, :amount)", rows)
        bad = next((i for i, x in enumerate(balances) if not (-M - 1 <= x <= M)), 3)
        bound_counts[0 if bad == 3 else 1 if (-M - 1 <= balances[-1] <= M) else 2] += 1
        for idx, (eng_set, q, want) in enumerate((
            (rb_eng, sql_rb, balances),
            (eo_eng, sql_eo, min(balances) < 0),
            (cb_eng, sql_cb, balances[-1]),
        )):
            assert all(fn(rows) == want for fn in eng_set), (amounts, idx)
            if idx == 0:
                want_sql = [(x, None) for x in balances[:bad]] + [ovf_hold] * (3 - bad)
            else:
                want_sql = [ovf_hold] if bad < 3 else [(int(want) if idx == 1 else want, None)]
            assert con.execute(q).fetchall() == want_sql, (amounts, idx, want_sql)
    assert bound_counts == [241, 16, 86], bound_counts

    for amounts in ([M, 1, None, -1], [-M, -2, None, 2]):
        rows = [{"seq": M - i, "amount": v} for i, v in enumerate(reversed(amounts))]
        con.execute("DELETE FROM ledger")
        con.executemany("INSERT INTO ledger VALUES (:seq, :amount)", rows)
        assert con.execute(sql_rb).fetchall() == [(amounts[0], None), ovf_hold, ovf_hold, ovf_hold]
        assert con.execute(sql_eo).fetchall() == [ovf_hold]
        assert con.execute(sql_cb).fetchall() == [ovf_hold]

    # 7. Staging boundary checks: STRICT ANY passes require_raw=True; typed INTEGER UNIQUE NOT NULL flagged unless require_raw=False
    con.execute("CREATE TABLE ledger_strict(seq ANY, amount ANY) STRICT")
    con.executemany("INSERT INTO ledger_strict VALUES (?, ?)", [(2, -2), (1, 1), (3, 1)])
    assert cp.run_sql_table(con, "ledger_strict", lang, "running balances", sc, order_col="seq") == [
        (1, None), (-1, None), (0, None),
    ]
    assert cp.run_sql_table(con, "ledger_strict", lang, "ever overdrawn", sc, order_col="seq") == [(1, None)]
    assert cp.run_sql_table(con, "ledger_strict", lang, "closing balance", sc, order_col="seq") == [(0, None)]

    con.execute("CREATE TABLE ledger_typed(seq INTEGER UNIQUE NOT NULL, amount NOT NULL)")
    con.executemany("INSERT INTO ledger_typed VALUES (?, ?)", [(2, -2), (1, 1), (3, 1)])
    typed_probs = cp.sql_table_problems(con, "ledger_typed", lang, "ever overdrawn", sc, order_col="seq")
    assert any("declared type" in p for p in typed_probs), typed_probs
    assert cp.run_sql_table(con, "ledger_typed", lang, "ever overdrawn", sc, order_col="seq", require_raw=False) == [(1, None)]
    con.close()

    print(
        f"ok  ledger pack verified ({ref_checks}/3,906 overdraft histories incl. {recovered_3} recovered 3-posting & 4-posting cases, "
        f"{perm3_checks}/1,500 3-posting SQLite checks, ties/nulls/non-whole/overflow holds across 4 engines)"
    )


def test_rain_tank_sql_int64_boundaries():
    """B35 SQLite exact symmetric signed-64-bit arithmetic guards & free-space-first rain-tank regressions
    (b35-tank64-codex-beast + b35-tank-room-codex-derpy + b35-tank-split-codex-derpy):
    1. Verify rain-tank README distinguishes the conversion limit from the exact SQLite arithmetic guard,
       documents free-space-first capture, three-day cumulative sum limits, and holding the entire interval/forecast
       whenever any required SQL output is NULL before evaluating alerts or carrying balances.
    2. Shared SQLite `plus`/`minus`/`times` targets (`rows/targets.csv`): verify exact symmetric signed-64-bit
       boundaries `±(2^63 - 1)` (including values above `9.2e18` such as `9,199,999,999,999,999,999 + 0`,
       `M + 0`, `M - 0`, `M * 1`, `-M * 1`, `3037000499^2`), genuine overflow and `-2^63` holds (`M + 1`, `-M - 1`,
       `-2^63 + 0`, `0 - (-2^63)`, `-2^63 * -1`, `3037000500^2`, `2^32 * -2^31`), mixed integer/real and real/real
       parity, NULL/held propagation through `whole number field`, `either`, `not`, `both`, `any of`, `is`, and
       `held when`, plus `total-carry` pack boundary parity.
    3. Replay `b35-tank-room-codex-derpy` converter check: 2,352 signed decimal cases across scales `[1,2,5,8,10,25,1000]`
       and precisions `[1,6,28]` with all Decimal traps enabled matched against `fractions.Fraction` (780 exact ints,
       1,572 holds), plus all 450 boundary forecasts across all 4 engines (450/450 exact triples, including
       `(9199999999999999488, 9199999999999999488, 0, 9199999999999999488) -> (0, 0, 0)`,
       `(M, M, 1, M) -> (1, 0, 0)`, `(M, M, M, M) -> (M, 0, 0)`, and `(M, 0, 1, 1) -> (0, 0, 0)`).
    4. Replay `b35-tank64-codex-beast` full 3,264-case guard-boundary grid (`9.2e18 - i`, `i in (1,511,512,513,514,520,528,1024)`
       x gap 0..7 x rain 0..16 x drawgap 0..2) across all 4 engines: 0/3,264 NULLs per recipe (all 9,792 answers exact,
       including all 65 genuine shortages and `(9199999999999999999, 9199999999999999999, 0, 9199999999999999999) -> (0,0,0)`).
    5. Replay `b35-tank-split-codex-derpy` neighboring split pair at `T - 1,279 = 9,199,999,999,999,998,721`
       (`(4611686018427389440, 4588313981572609281)` and `(4611686018427389441, 4588313981572609280)`) with `demand=0`
       and `demand=capacity`, plus the full 10,240-case split grid (`delta in (1280,1279,1278,1024,513)` x 2,048 splits):
       0/10,240 NULLs across all 3 recipes and all 4 engines.
    6. Three-day boundary & cumulative-overflow + hold-whole-interval check: `water left after three days` exact at `M`,
       `three day overflow` / `water short over three days` exact up to `M` and cleanly held (`NULL`) in SQLite iff
       cumulative 3-day total genuinely exceeds `M`, and holding the whole interval/forecast when any output is `NULL`.
    """
    import ast
    import decimal
    from decimal import Decimal, InvalidOperation
    from fractions import Fraction

    M = 2 ** 63 - 1
    N = -(2 ** 63)
    T = 9200000000000000000

    # 1. Documentation checks
    readme_path = os.path.join(HERE, "packs", "rain-tank", "README.md")
    with open(readme_path, encoding="utf-8") as fh:
        readme_text = fh.read().lower()
    for needle in (
        "conversion limit", "arithmetic guard", "typeof(", "free-space-first",
        "9,199,999,999,999,998,721", "three-day cumulative", "hold the entire interval",
        "do not drop a usable closing stock", "7,532 representable",
        "unavailable", "where answer > 0",
    ):
        assert needle in readme_text, (needle, readme_path)

    # 2. Shared SQLite plus/minus/times guard across exact int64 boundaries, mixed types, holds & total-carry pack
    core = d.Language(packs=["total-carry"])
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE ops(a, b)")
    for word, fn_op in (("plus", lambda x, y: x + y), ("minus", lambda x, y: x - y), ("times", lambda x, y: x * y)):
        pname = f"b35 guard {word}"
        core.programs[(pname, "tables")] = dict(
            program=pname, scope="tables", takes="row", gives="answer",
            says=f"{pname} {{1}}", about="B35 exact int64 guard", source="B35",
        )
        core.steps[(pname, "tables")] = [
            dict(program=pname, scope="tables", step="1", name="a", word="field", args='row|"a"'),
            dict(program=pname, scope="tables", step="2", name="b", word="field", args='row|"b"'),
            dict(program=pname, scope="tables", step="3", name="answer", word=word, args="a|b"),
        ]
        eng_py = engines(core, pname, "tables", "row")
        sql_q = cp.to_sql(core, pname, "tables", "ops")
        cp.check_sql_table(con, "ops", core, pname, "tables")
        probes = [
            (0, 0), (M, 0), (0, M), (-M, 0), (0, -M), (M, -1), (-M, 1), (M, 1), (-M, -1),
            (M, -M), (-M, M), (M, M), (-M, -M), (N, 0), (N, 1), (N, -1), (0, N), (N, -1),
            (T - 1, 0), (T - 512, 0), (4611686018427389440, 4588313981572609281),
            (3037000499, 3037000499), (3037000500, 3037000500), (2 ** 32, -(2 ** 31)),
            (2 ** 32, -(2 ** 31) + 1), (M, 1), (M, -1), (M, 2), (-M, -1),
            (1.5, 2), (2, 1.5), (1.5, 2.5), (M, 0.0), (0.0, M), (None, 5), (5, None), (None, None),
        ]
        con.execute("DELETE FROM ops")
        con.executemany("INSERT INTO ops VALUES (?, ?)", probes)
        sql_vals = [r[0] for r in con.execute(sql_q + " ORDER BY rowid")]
        for (a, b), got_sql in zip(probes, sql_vals):
            row = {"a": a, "b": b}
            py_vals = [fn(row) for fn in eng_py]
            assert norm(py_vals[0]) == norm(py_vals[1]) == norm(py_vals[2]), (word, a, b, py_vals)
            if a is None or b is None:
                assert isinstance(py_vals[0], d.Held) and got_sql is None, (word, a, b, py_vals[0], got_sql)
            elif type(a) is int and type(b) is int:
                exact = fn_op(a, b)
                assert py_vals[0] == exact and type(py_vals[0]) is int
                if -M <= exact <= M:
                    assert type(got_sql) is int and got_sql == exact, (word, a, b, exact, got_sql)
                else:
                    assert got_sql is None, (word, a, b, exact, got_sql)
            else:
                exact = fn_op(a, b)
                assert py_vals[0] == exact and got_sql == exact, (word, a, b, exact, py_vals[0], got_sql)

    # Held propagation from exact integer overflow through downstream SQL consumers (`whole number field`, `either`, `not`, `both`, `any of`, `is`, `held when`)
    core.programs[("b35 ovf consumer", "tables")] = dict(
        program="b35 ovf consumer", scope="tables", takes="row", gives="answer",
        says="b35 ovf consumer {1}", about="B35 overflow hold consumer", source="B35",
    )
    core.steps[("b35 ovf consumer", "tables")] = [
        dict(program="b35 ovf consumer", scope="tables", step="1", name="a", word="whole number field", args='row|"a"'),
        dict(program="b35 ovf consumer", scope="tables", step="2", name="b", word="whole number field", args='row|"b"'),
        dict(program="b35 ovf consumer", scope="tables", step="3", name="s", word="plus", args="a|b"),
        dict(program="b35 ovf consumer", scope="tables", step="4", name="ok", word="at least", args="s|0"),
        dict(program="b35 ovf consumer", scope="tables", step="5", name="answer", word="either", args='ok|"pos"|"neg"'),
    ]
    q_cons = cp.to_sql(core, "b35 ovf consumer", "tables", "ops")
    con.execute("DELETE FROM ops")
    con.executemany("INSERT INTO ops VALUES (?, ?)", [(M, 0), (M, 1), (-M, 0), (-M, -1), ("bad", 1), (None, 1)])
    assert con.execute(q_cons + " ORDER BY rowid").fetchall() == [
        ("pos", None),
        (None, None),
        ("neg", None),
        (None, None),
        (None, "a 'bad' is not a whole number"),
        (None, "a is blank"),
    ]

    # Exercise other shipped packs using SQLite arithmetic: `bi` (`rate at least as high` uses `minus`/`times`) & `ledger`
    bi_lang = d.Language(packs=["bi"])
    con.execute("CREATE TABLE bi_rates(first_count, first_total, next_count, next_total)")
    # 3037000499 * 3037000499 = 9,223,372,030,926,249,001 (> 9.2e18, <= M) now exact in SQLite; 3037000500^2 (> M) holds as NULL
    bi_rows = [
        (0, 3037000499, 1, 3037000499),  # first rate 0/3037000499 < 1/3037000499 -> False (0)
        (1, 3037000499, 0, 3037000499),  # first rate 1/3037000499 >= 0/3037000499 -> True (1)
        (0, 3037000500, 1, 3037000500),  # 3037000500^2 > M -> SQLite holds (NULL)
    ]
    con.executemany("INSERT INTO bi_rates VALUES (?, ?, ?, ?)", bi_rows)
    bi_sql = cp.checked_sql(con, "bi_rates", bi_lang, "rate at least as high", "business/reporting")
    assert [r[0] for r in con.execute(bi_sql + " ORDER BY rowid")] == [0, 1, None]

    led_lang = d.Language(packs=["ledger"])
    con.execute("CREATE TABLE tc(seq, amount)")
    con.executemany("INSERT INTO tc VALUES (?, ?)", [(1, M - 10), (2, 10)])
    assert cp.run_sql_table(con, "tc", led_lang, "closing balance", "business/ledger", order_col="seq") == [(M, None)]
    con.execute("INSERT INTO tc VALUES (?, ?)", (3, 1))
    assert cp.run_sql_table(con, "tc", led_lang, "closing balance", "business/ledger", order_col="seq") == [(None, "running total outside 64-bit integer range")]

    # 3. `b35-tank-room-codex-derpy` converter check (2,352 Fraction-verified cases)
    with open(__file__, encoding="utf-8") as fh:
        tree = ast.parse(fh.read())
    fn_node = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "parse_exact_units")
    conv_ns = {"Decimal": Decimal, "InvalidOperation": InvalidOperation, "d": d}
    exec(compile(ast.Module(body=[fn_node], type_ignores=[]), __file__, "exec"), conv_ns)
    parse_exact_units = conv_ns["parse_exact_units"]
    conv_count = conv_held = 0
    with decimal.localcontext() as ctx:
        for sig in ctx.traps:
            ctx.traps[sig] = True
        for ctx.prec, scale, x, e in itertools.product(
            [1, 6, 28], [1, 2, 5, 8, 10, 25, 1000], [0, 1, 5, 125, 1001, M - 1, M, M + 1], [-30, -4, -3, -1, 0, 1, 20]
        ):
            for sign in (-1, 1):
                text = f"{x * sign}e{e}"
                exact = Fraction(text) * scale
                got = parse_exact_units(text, scale)
                if exact.denominator != 1 or abs(exact) > M:
                    assert isinstance(got, d.Held), (text, scale, got)
                    conv_held += 1
                else:
                    assert type(got) is int and got == exact, (text, scale, got, exact)
                conv_count += 1
    assert conv_count == 2352 and conv_held == 1572, (conv_count, conv_held)

    # Rain-tank setup
    lang = d.Language(packs=["rain-tank"])
    sc = "business/rain tank"
    names = ["water over full", "water still short", "water left after use"]
    engs = [engines(lang, n, sc, "line") for n in names]
    sqls = [cp.to_sql(lang, n, sc, "tanks") for n in names]
    con.execute("CREATE TABLE tanks(capacity, opening, rain, demand)")
    for n in names:
        cp.check_sql_table(con, "tanks", lang, n, sc)

    def check_tanks_bulk(rows):
        con.execute("DELETE FROM tanks")
        con.executemany("INSERT INTO tanks VALUES (?, ?, ?, ?)", rows)
        sql_cols = [[r[0] for r in con.execute(q + " ORDER BY rowid")] for q in sqls]
        for idx, (cap, opening, rain, demand) in enumerate(rows):
            wet = opening + rain
            avail = min(cap, wet)
            want = (wet - avail, max(0, demand - avail), max(0, avail - demand))
            got_sql = tuple(sql_cols[j][idx] for j in range(3))
            assert got_sql == want and all(type(v) is int for v in got_sql), ((cap, opening, rain, demand), want, got_sql)
            line = dict(capacity=cap, opening=opening, rain=rain, demand=demand)
            for j in range(3):
                got_py = tuple(e[j](line) for e in engs)
                assert got_py == want and all(type(v) is int for v in got_py), ((cap, opening, rain, demand), j, want, got_py)

    # 3b. `b35-tank-room-codex-derpy` 450-case grid + specific examples
    room_rows = []
    for cap in [0, 1, 2, 2 ** 53 + 1, M - 2, M - 1, M]:
        for opening, rain, demand in itertools.product(sorted({0, cap // 2, cap}), [0, 1, 2, M - 1, M], [0, 1, 2, M - 1, M]):
            room_rows.append((cap, opening, rain, demand))
    assert len(room_rows) == 450
    check_tanks_bulk(room_rows)
    check_tanks_bulk([
        (9199999999999999488, 9199999999999999488, 0, 9199999999999999488),
        (9199999999999999487, 9199999999999999487, 0, 9199999999999999487),
        (9199999999999999999, 9199999999999999999, 0, 9199999999999999999),
        (M, M, 1, M),
        (M, M, M, M),
        (M, 0, 1, 1),
    ])

    # 4. `b35-tank64-codex-beast` full 3,264-case guard-boundary grid
    tank64_rows = [
        (cap, cap - gap, rain, cap - drawgap)
        for cap, gap, rain, drawgap in itertools.product(
            [T - i for i in (1, 511, 512, 513, 514, 520, 528, 1024)],
            range(8), range(17), range(3),
        )
    ]
    assert len(tank64_rows) == 3264
    check_tanks_bulk(tank64_rows)

    # 5. `b35-tank-split-codex-derpy` neighboring splits at T - 1279 + full 10,240-case split grid
    split_a = 2 ** 62 + 1536  # 4611686018427389440
    split_b = T - 1279 - split_a  # 4588313981572609281
    assert (split_a, split_b, split_a + split_b) == (4611686018427389440, 4588313981572609281, 9199999999999998721)
    check_tanks_bulk([
        (split_a + split_b, split_a, split_b, 0),
        (split_a + split_b, split_a + 1, split_b - 1, 0),
        (split_a + split_b, split_a, split_b, split_a + split_b),
        (split_a + split_b, split_a + 1, split_b - 1, split_a + split_b),
    ])
    split_rows = [
        (T - delta, o, (T - delta) - o, 0)
        for delta in (1280, 1279, 1278, 1024, 513)
        for o in range(2 ** 62 + 1024, 2 ** 62 + 3072)
    ]
    assert len(split_rows) == 10240
    # Bulk SQLite check on all 10,240 splits + 4-engine Python check on sampled boundaries & every delta endpoint
    con.execute("DELETE FROM tanks")
    con.executemany("INSERT INTO tanks VALUES (?, ?, ?, ?)", split_rows)
    split_sql_cols = [[r[0] for r in con.execute(q + " ORDER BY rowid")] for q in sqls]
    for idx, (cap, opening, rain, demand) in enumerate(split_rows):
        got = (split_sql_cols[0][idx], split_sql_cols[1][idx], split_sql_cols[2][idx])
        assert got == (0, 0, cap) and all(type(v) is int for v in got), ((cap, opening, rain, demand), got)
    for idx in (0, 512, 1024, 2047, 2048, 2560, 4095, 4096, 6144, 8192, 10239):
        cap, opening, rain, demand = split_rows[idx]
        line = dict(capacity=cap, opening=opening, rain=rain, demand=demand)
        for j in range(3):
            assert tuple(e[j](line) for e in engs) == (0, 0, cap)

    # 6. Fixed three-day boundaries, cumulative overflow holds, and hold-whole-interval check
    names3 = ["three day overflow", "water short over three days", "water left after three days"]
    fields3 = ["capacity", "opening", "rain1", "demand1", "rain2", "demand2", "rain3", "demand3"]
    engs3 = [engines(lang, n, sc, "line") for n in names3]
    sqls3 = [cp.to_sql(lang, n, sc, "forecast3") for n in names3]
    con.execute("CREATE TABLE forecast3 (" + ", ".join(fields3) + ")")
    for n in names3:
        cp.check_sql_table(con, "forecast3", lang, n, sc)

    cases3 = [
        # All three exact at M boundary (no false intermediate overflow)
        ((M, M, 1, 0, 1, 0, 1, M), (3, 0, 0), (3, 0, 0)),
        ((M, M, 1, M, 1, M, 1, M), (1, 2 * M - 2, 0), (1, None, 0)),  # day 2+3 shortages sum to 2M-2 > M -> SQLite holds shortage while overflow=1 and left=0 stay exact
        ((M, M, M, M, 0, 0, 0, 0), (M, 0, 0), (M, 0, 0)),
        ((M, 0, M, 0, M, 0, M, 0), (2 * M, 0, M), (None, 0, M)),  # cumulative 3-day overflow > M holds in SQLite; water left stays exact M
        ((M, 0, 0, M, 0, M, 0, 0), (0, 2 * M, 0), (0, None, 0)),  # cumulative 3-day shortage > M holds in SQLite
        ((M, M, M, M, M, M, M, M), (M, 0, 0), (M, 0, 0)),  # day 1 drains to 0, so day 2 & 3 refill without overflow -> exact (M, 0, 0)
        ((M, M, M, 0, M, 0, M, 0), (3 * M, 0, M), (None, 0, M)),  # cumulative 3-day overflow 3M > M holds in SQLite; water left stays exact M
        ((T - 1279, split_a, split_b, 0, 0, 0, 0, 0), (0, 0, T - 1279), (0, 0, T - 1279)),
        ((M, 0, 1, 1, 0, 0, 0, 0), (0, 0, 0), (0, 0, 0)),
        ((M, M, 0, None, 0, 0, 0, 0), (None, None, None), (None, None, None)),  # missing demand1 holds whole forecast
    ]
    con.executemany("INSERT INTO forecast3 VALUES (?, ?, ?, ?, ?, ?, ?, ?)", [v for v, _, _ in cases3])
    cols3 = [[r[0] for r in con.execute(q + " ORDER BY rowid")] for q in sqls3]
    for idx, (vals, want_py, want_sql) in enumerate(cases3):
        got_sql = tuple(cols3[j][idx] for j in range(3))
        assert got_sql == want_sql, (vals, want_sql, got_sql)
        row = dict(zip(fields3, vals))
        for j in range(3):
            got_py = tuple(e[j](row) for e in engs3)
            for k in range(3):
                if want_py[k] is None:
                    assert type(got_py[k]).__name__ == "Held", (vals, j, k, got_py[k])
                else:
                    assert got_py[k] == want_py[k] and type(got_py[k]) is int, (vals, j, k, want_py[k], got_py[k])
        # Independent closing stock contract (b35-tank-limit-codex-beast):
        # if closing stock itself is NULL, whole forecast holds; if cumulative overflow/shortage holds
        # while closing stock is valid (e.g. 3M spill on full tank), preserve valid closing stock independently.
        if got_sql[2] is None:
            assert all(x is None for x in got_sql)
        else:
            assert type(got_sql[2]) is int and got_sql[2] == want_py[2]

    # 7. Full 8,748-answer three-day limit grid & 128 scalar probes (b35-tank-limit-codex-beast)
    # capacity in {1, M}, opening in {0, capacity}, each of 6 rain/demand in {0, 1, M} -> 2,916 rows x 3 = 8,748 answers
    limit_rows = []
    limit_want = []
    for cap in (1, M):
        for opening in (0, cap):
            for weather in itertools.product((0, 1, M), repeat=6):
                limit_rows.append((cap, opening, *weather))
                left = opening
                spill = short = 0
                for r_day, d_day in zip(weather[::2], weather[1::2]):
                    spill += max(0, left + r_day - cap)
                    stock = min(cap, left + r_day)
                    short += max(0, d_day - stock)
                    left = max(0, stock - d_day)
                limit_want.append((spill, short, left))
    assert len(limit_rows) == 2916
    con.execute("DELETE FROM forecast3")
    con.executemany("INSERT INTO forecast3 VALUES (?, ?, ?, ?, ?, ?, ?, ?)", limit_rows)
    limit_sql_cols = [[r[0] for r in con.execute(q + " ORDER BY rowid")] for q in sqls3]
    repr_count = 0
    oversized_counts = [0, 0, 0]
    for idx, (row_vals, want_triple) in enumerate(zip(limit_rows, limit_want)):
        for j in range(3):
            got = limit_sql_cols[j][idx]
            y = want_triple[j]
            if y <= M:
                assert type(got) is int and got == y, (row_vals, j, y, got)
                repr_count += 1
            else:
                assert got is None, (row_vals, j, y, got)
                oversized_counts[j] += 1
        # Verify interpreter & both Python exports return exact arbitrary-precision integers on all 8,748 answers
        row_dict = dict(zip(fields3, row_vals))
        for j in range(3):
            y = want_triple[j]
            for fn in engs3[j]:
                got_py = fn(row_dict)
                assert type(got_py) is int and got_py == y, (row_vals, j, y, got_py)
    assert repr_count == 7532 and oversized_counts == [669, 547, 0], (repr_count, oversized_counts)
    # Explicit full 1-unit tank with M rain every day: SQLite holds 3M spill (NULL), preserves shortage=0 and closing=1
    one_idx = limit_rows.index((1, 1, M, 0, M, 0, M, 0))
    assert (limit_sql_cols[0][one_idx], limit_sql_cols[1][one_idx], limit_sql_cols[2][one_idx]) == (None, 0, 1)
    assert limit_want[one_idx] == (3 * M, 0, 1)

    # 128 scalar SQLite plus/minus probes across int, NULL, REAL, numeric text
    tpl_sql = cp.templates(core, "sql")
    scalar_probes = 0
    for word, op_fn, sql_op in (("plus", int.__add__, "+"), ("minus", int.__sub__, "-")):
        q_new = "SELECT " + tpl_sql[word].format("", "?1", "?2")
        for a, b in itertools.product((-M, -1, 0, 1, M, None, 0.5, "2"), repeat=2):
            got = con.execute(q_new, (a, b)).fetchone()[0]
            if type(a) is int and type(b) is int:
                ref = op_fn(a, b)
                if abs(ref) > M:
                    assert got is None, (word, a, b, got)
                else:
                    assert type(got) is int and got == ref, (word, a, b, ref, got)
            else:
                ref = con.execute(f"SELECT (?1 {sql_op} ?2)", (a, b)).fetchone()[0]
                assert got == ref and type(got) is type(ref), (word, a, b, ref, got)
            scalar_probes += 1
    assert scalar_probes == 128, scalar_probes

    con.close()
    print(
        "ok  SQLite exact int64 guards & rain-tank boundary regressions passed "
        "(shared plus/minus/times + 128 scalar probes + bi/ledger, 2,352 Fraction converter checks, "
        "450/450 tank-room x 4 engines, 3,264/3,264 tank64 x 4 engines, "
        "10,240/10,240 tank-split + T-1279 neighbors, and 8,748-answer 3-day tank limit grid)"
    )


if __name__ == "__main__":
    test_pack_checks()
    test_line_up_core()
    test_day_field_4way()
    test_text_field_and_is_empty_4way()
    test_library_circulation()
    test_service_hours()
    test_total_carry_and_batches()
    test_bi_pooled_mean()
    test_bi_checked_retention()
    test_groovy_peak_voices()
    test_table_sql_compilation()
    test_sql_collation_parity()
    test_sql_binding_preflight()
    test_sql_ticket_order_and_rowid_preflight()
    test_sql_temp_schema_and_direct_order()
    test_sql_any_copy_regression()
    test_rain_tank()
    test_rain_tank_exact_zero_units()
    test_rain_tank_decimal_carry()
    test_rain_tank_three_day_carry()
    test_sql_schema_switch_cache_regression()
    test_sql_add_up_order_boundary_regression()
    test_running_total_core()
    test_ledger_running_balances_and_overdraft()
    test_rain_tank_sql_int64_boundaries()
    print("ALL B35 DERPISH ASKS TESTS PASSED")
