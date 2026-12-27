# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Witness checks for the semantic layer findings of the blind outside review at 4bb2984e (Antigravity, 2026-12-26).
Each test was written first and failed on master a2db451; each names the finding it witnesses.
Run: python test_semantic_blind.py   (exits non-zero on any failure or if none ran)."""
import csv
import os
import sys
import tempfile

import derpybase_mini as k
import semantic_demo as demo
import semantic_layer as sl

CHECKS = {"n": 0, "failed": []}


def check(name, cond):
    CHECKS["n"] += 1
    if not cond:
        CHECKS["failed"].append(name)
        print("FAIL", name)


def _temp_tables(conn):
    return {r[0] for r in conn.execute("SELECT name FROM sqlite_temp_master WHERE type = 'table'")}


def t1_bug01_batch_ids_survive_a_restart():
    """BUG-01: the batch and proposal IDs came from a process-local counter, so a new process on a saved store
    reused surfaces-0001, proposal:p-0001, decision-0002... and the kernel refused (or replayed) the new batch."""
    folder = tempfile.mkdtemp()
    path = os.path.join(folder, "store.sqlite")
    saved = sl._seq["n"]
    try:
        sl._seq["n"] = 0   # a fresh process
        conn = k.connect(path, real_clock=False)
        sl.install(conn, demo.T0)
        first = sl.propose(conn, "field:paid_amount", "label", "Paid A", "ui:one", "2025-10-07T00:00:00Z")
        first_decision = sl.accept_proposal(conn, first, "a person", "2025-10-08T00:00:00Z")
        sl.set_witness(conn, "surface:tall", "passed", "2025-10-08T00:00:00Z")
        conn.close()
        sl._seq["n"] = 0   # a second process opens the same file
        conn = k.connect(path, real_clock=False)
        try:
            second = sl.propose(conn, "field:paid_amount", "label", "Paid B", "ui:two", "2025-10-09T00:00:00Z")
            second_decision = sl.accept_proposal(conn, second, "a person", "2025-10-10T00:00:00Z")
            sl.set_witness(conn, "surface:tall", "passed", "2025-10-10T00:00:00Z")
            error = None
        except k.Refusal as exc:
            second = second_decision = None
            error = exc
        check("BUG-01: a reopened store takes new proposals, decisions and witness batches (%s)" % error, error is None)
        check("BUG-01: the new proposal and decision get new IDs", second not in (None, first)
              and second_decision not in (None, first_decision))
        props = {r[0]: r[1] for r in conn.execute("SELECT entity, proposed_value FROM sem_proposals")}
        check("BUG-01: the first proposal keeps its own value", props.get(first) == "Paid A" and props.get(second) == "Paid B")
        conn.close()
    finally:
        sl._seq["n"] = max(saved, sl._seq["n"])


def t2_bug04_key_sets_leave_no_temp_tables():
    """BUG-04: every keyset() made a temp.ks_N table and plan(), key_filter(), witness_aux() and the page readers
    never dropped it, so a long-lived connection collected one table per question."""
    conn, _ = demo.build()
    before = _temp_tables(conn)
    req = {"measures": ["paid_amount"], "dimensions": ["claim_form"], "keyset": {"kind": "member", "expr": "zip3 = 022 and sex = F"}}
    for _ in range(3):
        check("BUG-04 control: the key set question answers", sl.plan(conn, req, record=False)["status"] == "answered")
        check("BUG-04 control: key_filter answers", sl.key_filter(conn, "member", [{"attribute": "zip3", "value": "022"}],
                                                                  record=False)["status"] == "ok")
    sl.plan(conn, dict(req, keyset={"kind": "member", "expr": "zip3 = 022 and (sex = F"}), record=False)   # refused
    sl.witness_aux(conn, "surface:value_index", demo.INDEX_CASES, demo.SURFACES_AT)
    sl.admit_rows(conn, "blind-mart", [("mart:blind", "mart_subject", "Blind"), ("mart:blind", "mart_fields", "claim_count|plan_code"),
                                       ("mart:blind", "mart_surfaces", "surface:tall"), ("mart:blind", "mart_scope_kind", "member"),
                                       ("mart:blind", "mart_scope", "zip3 = 022")], "2099-01-01T00:00:00Z")
    sl.object_page(conn, "mart:blind", audience="internal")
    sl.plan(conn, {"measures": ["claim_count"], "dimensions": ["plan_code"], "mart": "blind"}, record=False)
    left = sorted(_temp_tables(conn) - before)
    check("BUG-04: no temp tables are left behind (%s)" % ", ".join(left[:5]), not left)


def t3_bug05_key_set_numbers_compare_exactly():
    """BUG-05: keyset() compared numbers as SQLite REAL, so 2**53 + 1 equalled 2**53 and two 18-digit amounts
    one cent apart were the same; the planner sums them as Decimal."""
    conn, _ = demo.build()
    sl.admit_rows(conn, "blind-big", [("hwclm:BIG1#1", "paid_delta", "9007199254740993"),
                                      ("hwclm:BIG2#1", "paid_delta", "1234567890123456.01")], "2099-02-01T00:00:00Z", origin="observed")

    def keys(expr):
        ks = sl.keyset(conn, expr, "hwclm")
        return {r[0] for r in conn.execute("SELECT entity FROM %s" % ks["table"])} & {"hwclm:BIG1#1", "hwclm:BIG2#1"}

    check("BUG-05 control: an exact value matches", keys("paid_delta = 9007199254740993") == {"hwclm:BIG1#1"})
    check("BUG-05: 2**53 is not 2**53 + 1", keys("paid_delta = 9007199254740992") == set())
    check("BUG-05: 2**53 + 1 is greater than 2**53", keys("paid_delta > 9007199254740992") == {"hwclm:BIG1#1"}
          and keys("paid_delta <= 9007199254740992") == {"hwclm:BIG2#1"})
    check("BUG-05: a cent apart at 16 digits is different", keys("paid_delta = 1234567890123456.02") == set()
          and keys("paid_delta in (1234567890123456.02|1)") == set()
          and keys("paid_delta in (1234567890123456.010)") == {"hwclm:BIG2#1"})
    check("BUG-05 control: 108 and 108.0 are the same number", sl.keyset(conn, "paid_delta = 108", "hwclm")["count"] ==
          sl.keyset(conn, "paid_delta = 108.0", "hwclm")["count"] > 0)


def t4_bug08_stitch_coverage_grains_are_rows():
    """BUG-08: stitch()'s coverage probe named the demo's month and plan_code in code. The grains are rows now
    (stitch_coverage.csv), read by the code."""
    conn, _ = demo.build()
    r = sl.plan(conn, {"measures": ["pmpm"], "dimensions": []})
    check("BUG-08 control: the shipped rows probe month, plan_code and both",
          set(r.get("coverage") or {}) == {"month", "plan_code", "month_x_plan_code"})
    saved = getattr(sl, "COVERAGE_GRAINS", None)
    try:
        sl.COVERAGE_GRAINS = [("plan_code", ("plan_code",))]
        r = sl.plan(conn, {"measures": ["pmpm"], "dimensions": []}, record=False)
        check("BUG-08: the probe follows the rows, not names in code", set(r.get("coverage") or {}) == {"plan_code"})
    finally:
        sl.COVERAGE_GRAINS = saved


def t5_bug07_witness_says_it_is_a_spot_check():
    """BUG-07: a surface passes after matching S0 on MIN_WITNESS requests. An answer says what its surface's witness
    was: a spot check on so many requests for this build, not a proof of equivalence."""
    conn, _ = demo.build()
    r = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["service_month", "claim_form"]}, record=False)
    s = conn.execute("SELECT witness_of FROM sem_surfaces WHERE entity = ?", (r["served_by"]["surface"],)).fetchone()[0]
    n = s.split("|")[1]
    w = r["served_by"].get("witness") or ""
    check("BUG-07: served_by says the witness was a spot check on %s requests (%r)" % (n, w),
          r["served_by"]["form"] == "rollup" and "spot-check" in w and (" %s requests" % n) in w)
    s0 = sl.plan(conn, {"measures": ["paid_amount"], "dimensions": ["claim_form"], "force_surface": "surface:tall"}, record=False)
    check("BUG-07: S0 is the reference, not witnessed", "reference" in (s0["served_by"].get("witness") or ""))


def t6_c93_rollup_witness():
    conn, _ = demo.build()
    roll = "surface:paid_by_service_month_form"
    grand = {"measures": ["paid_amount"]}
    second = {"alias": {"measures": ["field:paid_amount"], "shape": "table"},
              "grand": grand, "defaults": dict(dimensions=[], filters={}, audience="internal", **grand),
              "form": dict(grand, dimensions=["claim_form"])}
    monthly = dict(grand, dimensions=["service_month", "claim_form"])
    base = sl.plan(conn, dict(monthly, force_surface="surface:tall"), record=False)["rows"]
    rev = sl.data_revision(conn)
    sl.set_witness(conn, roll, "passed", demo.SURFACES_AT, built_at=rev, applicable=2)
    check("legacy spot checks require a fresh grain check",
          sl.plan(conn, monthly, record=False)["served_by"]["surface"] != roll)
    with open(os.path.join(os.path.dirname(__file__), "rows", "rollup-witness.csv"), newline="") as f:
        for row in csv.DictReader(f):
            for month, value in [("2024-01", row["january_prof"]), ("2024-02", row["february_prof"])]:
                updated = conn.execute("UPDATE sr_paid_by_service_month_form SET m_decimal=? "
                                       "WHERE service_month=? AND claim_form='PROF'", (value, month))
                check("one cell changed " + month, updated.rowcount == 1)
            bad = sl.witness(conn, roll, [grand, second[row["second_request"]]], demo.SURFACES_AT)
            verdict, stamp = conn.execute("SELECT witness, witness_of FROM sem_surfaces WHERE entity=?", (roll,)).fetchone()
            check(row["case"] + " verdict", verdict == row["verdict"] and bool(bad) == (verdict == "failed"))
            check(row["case"] + " count", stamp.split("|")[1] == row["distinct"])
            result = sl.plan(conn, monthly, record=False)
            check(row["case"] + " routing", (result["served_by"]["surface"] == roll) == (verdict == "passed"))
            check(row["case"] + " monthly values", result["rows"] == base)


def t7_distinct_star_questions():
    conn, _ = demo.build()
    star = "surface:star"
    changed = conn.execute("UPDATE star_fact_hwclm SET paid_delta='999999' WHERE claim_form='INST'")
    check("corrupt the unsampled form", changed.rowcount > 0)
    prof = {"measures": ["paid_amount"], "filters": {"claim_form": "PROF"}}
    queries = {"prof": prof, "null_mart": dict(prof, mart=None), "null_keyset": dict(prof, keyset=None),
               "built": dict(prof, known_at=demo.SURFACES_AT), "next_day": dict(prof, known_at="2025-10-07T01:00:00Z"),
               "monthly": dict(prof, dimensions=["service_month", "claim_form"]),
               "swapped": dict(prof, dimensions=["claim_form", "service_month"]),
               "both": dict(prof, measures=["paid_amount", "claim_count"]),
               "reversed": dict(prof, measures=["claim_count", "paid_amount"])}
    members = {"kind": "member", "expr": "sex = F"}
    queries.update(female=dict(prof, keyset=members),
                   null_date=dict(prof, keyset=dict(members, valid_on=None)),
                   spaced=dict(prof, keyset=dict(members, expr="sex  =  F")),
                   trailing=dict(prof, keyset=dict(members, expr="sex = F ")),
                   male=dict(prof, keyset=dict(members, expr="sex = M")))
    with open(os.path.join(os.path.dirname(__file__), "rows", "witness-questions.csv"), newline="") as f:
        for row in csv.DictReader(f):
            pair = [queries[row[key]] for key in ("first", "second")]
            bad = sl.witness(conn, star, pair, demo.SURFACES_AT)
            verdict, stamp = conn.execute("SELECT witness, witness_of FROM sem_surfaces WHERE entity=?", (star,)).fetchone()
            check(row["case"] + " count", stamp.split("|")[1] == row["distinct"])
            check(row["case"] + " verdict", not bad and verdict == ("proposed" if row["distinct"] == "1" else "passed"))


def t8_historical_rollup():
    conn, _ = demo.build()
    roll = "surface:paid_by_service_month_form"
    rev = sl.data_revision(conn)
    demo.later_batch(conn)
    check("later data arrived", sl.data_revision(conn) > rev)
    grand = {"measures": ["paid_amount"], "known_at": demo.SURFACES_AT}
    pair = [grand, dict(grand, dimensions=["claim_form"])]
    check("verify at build cutoff", not sl.witness(conn, roll, pair, demo.LATER_AT))
    check("historical rollup eligible", sl.plan(conn, grand, record=False)["served_by"]["surface"] == roll)
    check("current request still falls back", sl.plan(conn, dict(grand, known_at=None), record=False)["served_by"]["surface"] != roll)


if __name__ == "__main__":
    tests = [v for kk, v in sorted(globals().items()) if kk.startswith("t") and kk[1:2].isdigit() and callable(v)]
    for t in tests:
        t()
    print("%d tests, %d checks, %d failed" % (len(tests), CHECKS["n"], len(CHECKS["failed"])))
    sys.exit(1 if CHECKS["failed"] or CHECKS["n"] == 0 else 0)
