#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Bench: the same claims as one tall store, four ways, the same questions, the same answers (witnessed).

  A kernel     the kernel's own indexes only (entity, attr)
  B generic    A + one generic (attr, value, entity) index over every row: what you'd add without metadata
  C metadata   A + the layout rows' proposals (partial indexes per group, typed numbers, the ICD-10 parent level)
  D clustered  C, loaded in the layout's load order (group, attribute) instead of claim by claim

  python bench.py CLAIMS.csv[.gz] [--limit N] [--dir DIR] [--out results.csv]

Rows are written straight into the kernel's store table (schema from derpybase_mini), not through admit(): the gate
isn't what is measured here, and 2M rows through it would only measure it. Every answer is checked equal across the
four before a time is reported; a mismatch stops the run."""
import csv
import gzip
import os
import sqlite3
import statistics
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "kernel"))
import derpybase_mini as k  # noqa: E402
import layout  # noqa: E402

COLS = os.path.join(HERE, "examples", "cedar-claims.csv")


def read_claims(path, limit):
    op = gzip.open if path.endswith(".gz") else open
    with op(path, "rt", newline="", encoding="utf-8") as f:
        for i, r in enumerate(csv.DictReader(f)):
            if limit and i >= limit:
                break
            yield r


def tall(path, limit, cols):
    appr = {c["attr"]: c["approval"] for c in cols}
    out = []
    for r in read_claims(path, limit):
        e = "claim:" + r["claim_id"]
        for a in appr:
            v = r.get(a)
            if v not in (None, ""):
                out.append((e, a, v, "cedar-valley", "observed", "approved" if appr[a] == "approved" else "proposed",
                            "2026-12-16T00:00Z", "fact_claim", "bench"))
    return out


def build(dbpath, rows, variant, cols):
    if os.path.exists(dbpath):
        os.remove(dbpath)
    conn = k.connect(dbpath)
    conn.execute("PRAGMA synchronous = OFF")
    if variant == "D":
        rank = {a: i for i, a in enumerate(layout.load_order(cols))}
        rows = sorted(rows, key=lambda r: (rank[r[1]], r[0]))
    conn.execute("BEGIN")
    conn.executemany("INSERT INTO store (entity, attr, value, source, origin, approval, learned_at, came_from,"
                     " admitted_in) VALUES (?,?,?,?,?,?,?,?,?)", rows)
    conn.execute("COMMIT")
    t0 = time.perf_counter()
    if variant == "B":
        conn.execute("CREATE INDEX generic_av ON store (attr, value, entity) WHERE superseded_at IS NULL")
    if variant in ("C", "D"):
        layout.apply(conn, layout.propose(cols, "sqlite"))
    conn.execute("ANALYZE")
    idx_s = time.perf_counter() - t0
    pages = conn.execute("PRAGMA page_count").fetchone()[0] * conn.execute("PRAGMA page_size").fetchone()[0]
    return conn, idx_s, pages


def questions(cols, member):
    w = lambda a: layout.where(cols, a)  # noqa: E731
    live = "superseded_at IS NULL"
    return [
        ("diabetes claims (any dx in ICD-10 category E11)",
         "SELECT COUNT(DISTINCT entity) FROM store WHERE %s AND attr IN ('dx1','dx2') AND value >= 'E11' AND value < 'E12'" % live,
         "SELECT COUNT(DISTINCT entity) FROM store WHERE %s AND substr(value, 1, 3) = 'E11'" % w("dx1")),
        ("hypertension claims (dx exactly I10)",
         "SELECT COUNT(DISTINCT entity) FROM store WHERE %s AND attr IN ('dx1','dx2') AND value = 'I10'" % live,
         "SELECT COUNT(DISTINCT entity) FROM store WHERE %s AND value = 'I10'" % w("dx1")),
        ("claim lines allowed over $10,000",
         "SELECT COUNT(*) FROM store WHERE %s AND attr = 'allowed' AND CAST(value AS REAL) > 10000" % live,
         "SELECT COUNT(*) FROM store WHERE %s AND attr = 'allowed' AND CAST(value AS REAL) > 10000" % w("allowed")),
        ("one member's claim lines",
         "SELECT COUNT(*) FROM store WHERE %s AND attr = 'member_id' AND value = '%s'" % (live, member),
         "SELECT COUNT(*) FROM store WHERE %s AND value = '%s'" % (w("member_id"), member)),
        ("allowed on denied lines",
         "SELECT ROUND(SUM(CAST(p.value AS REAL)), 2) FROM store s JOIN store p ON p.entity = s.entity AND p.attr = 'allowed'"
         " AND p.superseded_at IS NULL WHERE s.%s AND s.attr = 'status' AND s.value = 'denied'" % live,
         "SELECT ROUND(SUM(CAST(p.value AS REAL)), 2) FROM store s JOIN store p ON p.entity = s.entity AND p.attr = 'allowed'"
         " AND p.superseded_at IS NULL WHERE %s AND s.attr = 'status' AND s.value = 'denied'" % layout.where(cols, "status", "s")),
        ("lines that started in the first week of March 2024",
         "SELECT COUNT(*) FROM store WHERE %s AND attr = 'from_date' AND value BETWEEN '2024-03-01' AND '2024-03-07'" % live,
         "SELECT COUNT(*) FROM store WHERE %s AND attr = 'from_date' AND value BETWEEN '2024-03-01' AND '2024-03-07'" % w("from_date")),
    ]


def run(conn, sql, reps=3):
    ts, ans = [], None
    for _ in range(reps):
        t0 = time.perf_counter()
        ans = conn.execute(sql).fetchall()
        ts.append(time.perf_counter() - t0)
    plan = " / ".join(r[-1] for r in conn.execute("EXPLAIN QUERY PLAN " + sql))
    return ans, min(ts), plan


def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    opt = {argv[i]: argv[i + 1] for i in range(1, len(argv) - 1) if argv[i].startswith("--")}
    limit = int(opt.get("--limit", "0"))
    d = opt.get("--dir", "/tmp/layout-bench")
    os.makedirs(d, exist_ok=True)
    cols = layout.read_columns(COLS)
    rows = tall(argv[0], limit, cols)
    member = max(((r[2], 1) for r in rows if r[1] == "member_id"), key=lambda x: x[0])[0]
    print("%d tall rows from %s" % (len(rows), os.path.basename(argv[0])))
    qs = questions(cols, member)
    results, answers = [], {}
    for v in "ABCD":
        conn, idx_s, size = build(os.path.join(d, "store-%s.db" % v), list(rows), v, cols)
        for qi, (name, generic, compiled) in enumerate(qs):
            ans, t, plan = run(conn, compiled if v in "CD" else generic)
            if qi in answers and answers[qi] != ans:
                raise SystemExit("WITNESS FAILED: %s answered %r on %s, %r before" % (v, ans, name, answers[qi]))
            answers[qi] = ans
            results.append({"variant": v, "question": name, "answer": ans[0][0], "ms": round(t * 1000, 2),
                            "plan": plan, "index_build_s": round(idx_s, 2), "db_mb": round(size / 1e6, 1)})
        if v == "B":   # numbers as text: what a generic index invites
            naive = conn.execute("SELECT COUNT(*) FROM store WHERE superseded_at IS NULL AND attr = 'allowed'"
                                 " AND value > '10000'").fetchone()[0]
            results.append({"variant": "B", "question": "allowed over $10,000, compared as text (wrong on purpose)",
                            "answer": naive, "ms": "", "plan": "", "index_build_s": "", "db_mb": ""})
        conn.close()
        if "--keep" not in argv:
            os.remove(os.path.join(d, "store-%s.db" % v))
    out = opt.get("--out")
    if out:
        with open(out, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(results[0].keys()))
            w.writeheader()
            w.writerows(results)
    for q in [n for n, _, _ in qs]:
        line = [r for r in results if r["question"] == q]
        print("%-52s %s  answer=%s" % (q[:52], "  ".join("%s %7.2fms" % (r["variant"], r["ms"]) for r in line), line[0]["answer"]))
    for v in "ABCD":
        r = [x for x in results if x["variant"] == v][0]
        print("%s: index build %.2fs, db %.1f MB" % (v, r["index_build_s"], r["db_mb"]))
    print("all four answered every question the same (witness passed)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
