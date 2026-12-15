# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Tests for the Core 1A redo fork: row-driven semantic rule tables, dry-run explain_plan(),
and table-driven compile_formula() with multi-kind and empty-store ambiguity guards."""
import os
import sys

import derpybase_mini as k
import semantic_demo as demo
import semantic_layer as sl

CHECKS = {"n": 0, "failed": []}


def check(name, cond):
    CHECKS["n"] += 1
    if not cond:
        CHECKS["failed"].append(name)
        print("FAIL", name)


def test_rows_loaded_from_csv():
    check("semantic_rows directory exists with 5 CSV files",
          all(os.path.exists(os.path.join(sl.SEM_ROWS_DIR, f))
              for f in ("terms.csv", "audiences.csv", "surface_costs.csv", "transforms.csv", "formula_ops.csv")))
    check("SEM_TERMS loaded from terms.csv (55+ terms)", len(sl.SEM_TERMS) >= 55 and "role" in sl.SEM_TERMS)
    check("SEM_BLANK_TERMS loaded from terms.csv", sl.SEM_BLANK_TERMS == {
        "transform": "none", "note_link": "none", "covers": "none", "assumes": "none"})
    check("AUDIENCE loaded from audiences.csv", sl.AUDIENCE == {"public": 0, "internal": 1, "restricted": 2})
    check("COST and AUX_FORMS loaded from surface_costs.csv",
          sl.COST["rollup"] < sl.COST["tall"] and set(sl.AUX_FORMS) == {"graph", "document", "inverted_index"})
    check("TRANSFORMS and CALENDAR_NESTS loaded from transforms.csv",
          ("day", "week") in sl.CALENDAR_NESTS and ("week", "month") not in sl.CALENDAR_NESTS and "quarter" in sl.TRANSFORMS)
    check("FORMULA_OPS loaded from formula_ops.csv",
          {"sum", "count_distinct", "min", "max", "ratio", "avg", "mean"} <= set(sl.FORMULA_OPS))


def test_explain_plan_dry_run():
    conn, _ = demo.build()
    before_receipts = conn.execute("SELECT COUNT(*) FROM receipts").fetchone()[0]
    before_usage = conn.execute("SELECT COUNT(*) FROM sem_usage").fetchone()[0]
    q = {"measures": ["paid_amount"], "dimensions": ["service_month", "claim_form"]}
    exp = sl.explain_plan(conn, q)
    after_receipts = conn.execute("SELECT COUNT(*) FROM receipts").fetchone()[0]
    after_usage = conn.execute("SELECT COUNT(*) FROM sem_usage").fetchone()[0]
    check("explain_plan status is 'planned'", exp["status"] == "planned")
    check("explain_plan marks dry_run=True and returns no executed rows", exp.get("dry_run") is True and "rows" not in exp)
    check("explain_plan compiles SQL and args and selects cheapest surface",
          exp["served_by"]["form"] == "rollup" and "SELECT" in exp["sql"] and isinstance(exp["args"], list))
    check("explain_plan writes zero receipts and zero sem_usage rows",
          before_receipts == after_receipts and before_usage == after_usage)
    # known-bad: audience violation is still refused by explain_plan
    ref = sl.explain_plan(conn, {"measures": ["paid_amount"], "dimensions": ["member_key"], "audience": "public"})
    check("explain_plan still enforces audience refusal", ref["status"].startswith("refused"))
    # stitched ratio dry-run
    st = sl.explain_plan(conn, {"measures": ["pmpm"], "dimensions": ["month"]})
    check("explain_plan dry-runs stitched ratios across kinds",
          st["status"] == "planned" and st["served_by"]["form"] == "stitch"
          and "paid_amount" in st["parts"] and "member_months" in st["parts"]
          and all("SELECT" in p["sql"] for p in st["parts"].values()))
    check("stitched explain_plan still writes zero receipts",
          conn.execute("SELECT COUNT(*) FROM receipts").fetchone()[0] == before_receipts)


def test_compile_formula_table_driven_and_bugs():
    conn = k.connect()
    sl.install(conn, "2026-01-01T00:00Z")
    sl.admit_rows(conn, "t-defs", [
        ("term:paid", "meaning", "amount paid"),
        ("term:paid", "type", "decimal"),
        ("term:paid", "unit", "USD"),
        ("term:score", "meaning", "risk score"),
        ("term:score", "type", "decimal"),
        ("term:shared_amt", "meaning", "amount shared across kinds"),
        ("term:shared_amt", "type", "decimal"),
        ("term:shared_amt", "unit", "USD"),
    ], "2026-01-01T00:01Z")
    # 1. Empty-store ratio must NOT falsely claim 'same entity kind' when both entity_kinds are None
    r_empty = sl.compile_formula(conn, "ratio(sum(paid), count_distinct(score))")
    check("empty-store ratio compiles ok", r_empty["ok"])
    check("empty-store ratio does NOT falsely report 'same entity kind'",
          r_empty["grain_check"] == "entity kind not yet populated in store")
    # 2. New row-driven min/max operators work without code changes
    r_min = sl.compile_formula(conn, "min(score)")
    r_max = sl.compile_formula(conn, "max(paid)")
    check("min() supported from formula_ops.csv", r_min["ok"] and r_min["additivity"] == "non_additive" and r_min["unit"] == "decimal")
    check("max() supported from formula_ops.csv", r_max["ok"] and r_max["additivity"] == "non_additive" and r_max["unit"] == "USD")
    # 3. avg/mean refused with exact row-driven reason
    r_avg = sl.compile_formula(conn, "avg(paid)")
    check("avg() refused from formula_ops.csv", not r_avg["ok"] and "ratio(sum(x), count_distinct(y))" in r_avg["reason"])
    # 4. Multi-kind attribute ambiguity is caught instead of silently picking kinds[0]
    sl.admit_rows(conn, "t-multi", [
        ("claim:1", "shared_amt", "10.00"),
        ("invoice:1", "shared_amt", "20.00"),
    ], "2026-01-01T00:02Z")
    r_amb = sl.compile_formula(conn, "sum(shared_amt)")
    check("multi-kind attribute is refused as ambiguous instead of picking kinds[0]",
          not r_amb["ok"] and "multiple entity kinds" in r_amb["reason"] and "claim" in r_amb["reason"] and "invoice" in r_amb["reason"])
    # 5. Custom ops dict overrides behavior purely via data
    custom_ops = dict(sl.FORMULA_OPS)
    custom_ops["sum"] = dict(custom_ops["sum"], allowed=False, refusal_reason="custom policy blocks sum")
    r_custom = sl.compile_formula(conn, "sum(paid)", ops=custom_ops)
    check("custom ops row table controls compile_formula without code changes",
          not r_custom["ok"] and r_custom["reason"] == "custom policy blocks sum")


if __name__ == "__main__":
    test_rows_loaded_from_csv()
    test_explain_plan_dry_run()
    test_compile_formula_table_driven_and_bugs()
    print("%d checks, %d failed" % (CHECKS["n"], len(CHECKS["failed"])))
    sys.exit(1 if CHECKS["failed"] else 0)
