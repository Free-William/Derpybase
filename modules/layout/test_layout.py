#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Checks for modules/layout. Run: python test_layout.py (standard library only; builds a small Cedar Valley set)."""
import os
import re
import sqlite3
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bench  # noqa: E402
import layout  # noqa: E402

COLS = layout.read_columns(os.path.join(HERE, "examples", "cedar-claims.csv"))
n = {"ok": 0}


def check(cond, what):
    if not cond:
        raise SystemExit("FAIL: " + what)
    n["ok"] += 1
    print("ok  " + what)


try:
    roles = {a: r for a, (r, _) in layout.classify(COLS).items()}
except ValueError as e:
    check(False, "every example column gets a role (%s)" % e)
check(len(roles) == len(COLS), "every example column gets a role")
check(roles["dx1"] == roles["dx2"] == "grouped_code", "dx1 and dx2 share a code set, so they are one grouped code")
check(roles["status"] == "code" and roles["pos"] == "code", "plain codes are codes")
check(roles["allowed"] == "number" and roles["los_days"] == "number", "decimals and integers are numbers")
check(roles["member_id"] == "key" and roles["from_date"] == "date", "keys and dates")

props = layout.propose(COLS, "sqlite")
views = {p["attrs"] for p in props if p["step"] == "view" and p["status"] == "ready"}
check(views == {c["attr"] for c in COLS}, "every column, approved or not, gets a view (the minimum)")
waits = [p for p in props if p["status"] == "waits"]
check(waits and all(p["approval"] == "proposed" and p["step"] == "index" for p in waits),
      "proposed columns are views only: their indexes wait on approval")
check(not any("los_days" in p["attrs"].split("|") for p in props if p["step"] == "index" and p["status"] == "ready"),
      "a proposed number never rides into the approved numbers' index")
up = [p for p in props if p["step"] == "parent_index"]
check(len(up) == 1 and "substr(value, 1, 3)" in up[0]["sql"] and up[0]["attrs"] == "dx1|dx2",
      "the hierarchy transform (left3) becomes the ICD-10 parent-level index for the whole group")
num = [p for p in props if p["object"] == "lx_number"][0]
check("CAST(value AS REAL)" in num["sql"], "numbers are indexed as numbers")
for eng in layout.ENGINES:
    ps = layout.propose(COLS, eng)
    check(ps and not any(re.search(r"\{[a-z_]+\}", p["sql"]) for p in ps), "%s: every template filled" % eng)
order = layout.load_order(COLS)
check(order.index("dx1") + 1 == order.index("dx2") and order[-2:] in (["los_days", "adjusts_claim_id"], ["adjusts_claim_id", "los_days"]),
      "load order keeps a group together and puts proposed columns last")
check(layout.where(COLS, "dx2", "s") == "s.attr IN ('dx1', 'dx2') AND s.superseded_at IS NULL", "a compiled read repeats its group's predicate")
try:
    layout.classify([{"attr": "x", "type": "blob", "code_set": "", "transform": "", "key_of": "", "approval": "approved"}])
    check(False, "an unknown type is refused")
except ValueError:
    check(True, "an unknown type is refused, not guessed")

import csv  # noqa: E402
MEASURED = list(csv.DictReader(open(os.path.join(HERE, "results", "measured-layout.csv"), encoding="utf-8")))
key = lambda **kw: layout.choose_sort_key("duckdb", **kw)[0]["option"]  # noqa: E731
check(key() == "group_attr_value", "with no measurement the default sort key stands")
check(key(measured=MEASURED) == "group_attr_value", "a measured lead within the margin doesn't change the layout")
join_heavy = {"duckdb load order: paid by month", "duckdb load order: one member"}
check(key(measured=MEASURED, workload=join_heavy) == "group_attr_entity", "a join-heavy workload measures entity order faster and gets it")
barred = MEASURED + [dict(next(m for m in MEASURED if m["subject"] in join_heavy), option="group_attr_entity", answers="witnessed_different")]
check(key(measured=barred, workload=join_heavy) != "group_attr_entity", "an option that answered differently is barred")
staged = [o["option"] for o in layout.rows("sort_keys.csv") if o["source"] == "staging"]
check(staged and all(key(measured=MEASURED, workload={s}) == "group_attr_value" for s in ["nothing measured"]),
      "staging-side keys (batch, valid_from, learned_at) are candidates, never picked unmeasured")
lo = [p for p in layout.propose(COLS, "duckdb", measured=MEASURED, workload=join_heavy) if p["step"] == "load_order"][0]
check(lo["sql"].endswith(", attr, entity") and "group_attr_entity" in lo["why"], "the proposal carries the chosen key and says why")

with tempfile.TemporaryDirectory() as d:
    subprocess.run([sys.executable, os.path.join(HERE, "..", "..", "data", "examples", "cedar-valley", "build.py"),
                    "--out", os.path.join(d, "cv")], check=True, stdout=subprocess.DEVNULL)
    rows = bench.tall(os.path.join(d, "cv", "fact_claim.csv"), 6000, COLS)
    conn, _, _ = bench.build(os.path.join(d, "c.db"), list(rows), "C", COLS)
    made = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE name LIKE 'lx_%' OR name LIKE 'v_%'")}
    check({"lx_grouped_code_icd10", "lx_grouped_code_icd10_up", "lx_number", "v_los_days"} <= made
          and "lx_number_proposed" not in made, "apply made the ready objects and none that wait")
    qs = bench.questions(COLS, "M0000001")
    plans = [" ".join(r[-1] for r in conn.execute("EXPLAIN QUERY PLAN " + c)) for _, _, c in qs]
    check("lx_grouped_code_icd10_up" in plans[0] and "lx_number" in plans[2], "SQLite reads the metadata indexes")
    a = conn.execute(qs[2][2]).fetchone()[0]
    t = conn.execute("SELECT COUNT(*) FROM store WHERE attr = 'allowed' AND value > '10000'").fetchone()[0]
    check(a != t, "comparing numbers as text gives a different (wrong) answer: why numbers get their own handling")
    conn2, _, _ = bench.build(os.path.join(d, "a.db"), list(rows), "A", COLS)
    for name, g, c in qs:
        check(conn.execute(c).fetchall() == conn2.execute(g).fetchall(), "witness: same answer both ways: " + name)
print("%d checks passed" % n["ok"])
