# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The best native shape we know for Tableau and Power BI: one `wide` table, and payments with their robot.

Both tools are quickest on one table with no joins at question time, so the as-of work is done once here (Studio gets
its rolls and its fold built ahead in the same way). wide has one row per robot and month, each amount in the month of
its OWN clock: care by service month, cash by paid month, checks by check month. Ledger rows have no robot (src=ledger).
Every question is checked against truth.json from this table, before either tool opens it.

Usage: python desktop_shape.py OUT SCALE   (after export_h2h.py, with the same H2H_DB_DIR)"""
import json
import os
import sys
import tempfile
import time

import duckdb

WIDE = """CREATE OR REPLACE TABLE wide AS
WITH ev AS (
  SELECT robot, month, 1 AS mm, 0::DECIMAL(18,2) AS paid, 0::DECIMAL(18,2) AS paid_cash, 0::DECIMAL(18,2) AS cap_earned,
         0::DECIMAL(18,2) AS cap_received, 0::DECIMAL(18,2) AS checks, 0 AS live_claims FROM mm
  UNION ALL SELECT robot, date_trunc('month', service_day), 0, paid, 0, 0, 0, 0, CASE WHEN status <> 'void' THEN 1 ELSE 0 END FROM claims
  UNION ALL SELECT robot, date_trunc('month', paid_day), 0, 0, paid, 0, 0, 0, 0 FROM claims
  UNION ALL SELECT robot, date_trunc('month', coverage_month), 0, 0, 0, amount, 0, 0, 0 FROM cap
  UNION ALL SELECT robot, date_trunc('month', paid_month), 0, 0, 0, 0, amount, 0, 0 FROM cap
  UNION ALL SELECT c.robot, date_trunc('month', p.check_day), 0, 0, 0, 0, 0, p.amount, 0 FROM payments p LEFT JOIN claims c USING (claim)),
f AS (SELECT robot, CAST(month AS DATE) AS month, sum(mm)::INT AS mm, sum(paid)::DOUBLE AS paid, sum(paid_cash)::DOUBLE AS paid_cash,
        sum(cap_earned)::DOUBLE AS cap_earned, sum(cap_received)::DOUBLE AS cap_received, sum(checks)::DOUBLE AS checks,
        sum(live_claims)::INT AS live_claims FROM ev GROUP BY ALL)
SELECT 'feeds' AS src, f.robot, f.month, f.mm,
  CASE WHEN f.robot IS NULL THEN 'held: no robot' ELSE coalesce(s.rate_cell, 'not enrolled') END AS rate_cell,
  CASE WHEN f.robot IS NULL THEN 'held: no robot' ELSE coalesce(s.county, 'no span that day') END AS county,
  CASE WHEN f.robot IS NULL THEN 'held: no robot' ELSE coalesce(s.dual, 'no span that day') END AS dual,
  CASE WHEN s.bits IS NULL THEN 'unknown' WHEN (s.bits & 1) <> 0 THEN 'heart failure' ELSE 'no heart failure' END AS heart_failure,
  f.paid, f.paid_cash, f.cap_earned, f.cap_received, f.checks, f.live_claims, 0::DOUBLE AS ledger_cap, 0::DOUBLE AS ledger_claims
FROM f LEFT JOIN snap s ON s.robot = f.robot AND s.month = f.month
UNION ALL
SELECT 'ledger', NULL, CAST(date_trunc('month', period) AS DATE), 0, 'ledger', 'ledger', 'ledger', 'ledger', 0, 0, 0, 0, 0, 0,
  sum(CASE WHEN account = 'capitation revenue' THEN amount ELSE 0 END)::DOUBLE, sum(CASE WHEN account = 'claims expense' THEN amount ELSE 0 END)::DOUBLE
FROM ledger GROUP BY ALL
ORDER BY county, month, robot"""

CHECK = {
    "Q1": "SELECT month, county, sum(paid)/nullif(sum(mm),0), sum(mm), sum(paid) FROM wide WHERE src='feeds' AND (mm<>0 OR live_claims<>0 OR paid<>0) GROUP BY ALL",
    "Q2": "SELECT month, sum(paid)/nullif(sum(cap_earned),0), sum(paid_cash)/nullif(sum(cap_received),0), sum(cap_earned), sum(paid), sum(paid_cash), sum(cap_received) FROM wide GROUP BY ALL",
    "Q3": "SELECT year(month), rate_cell, count(DISTINCT robot) FILTER (live_claims>0)/nullif(count(DISTINCT robot) FILTER (mm>0),0), count(DISTINCT robot) FILTER (live_claims>0), count(DISTINCT robot) FILTER (mm>0) FROM wide WHERE src='feeds' GROUP BY ALL",
    "Q4": "SELECT month, sum(ledger_cap)-sum(cap_earned), sum(ledger_claims)-sum(paid), sum(cap_earned), sum(ledger_cap), sum(ledger_claims), sum(paid) FROM wide GROUP BY ALL",
    "Q5": "SELECT month, dual, heart_failure, sum(paid)/nullif(sum(mm),0), sum(mm), sum(paid) FROM wide WHERE src='feeds' GROUP BY ALL",
    "Q6": "SELECT month, county, sum(checks)/nullif(sum(paid),0), sum(paid), sum(checks) FROM wide WHERE src='feeds' GROUP BY ALL"}
KEYS = {"Q1": 2, "Q2": 1, "Q3": 2, "Q4": 1, "Q5": 3, "Q6": 2}


def key(row, k):
    return tuple(str(v)[:10] for v in row[:k])


def check(con, truth):
    """compare every total (not the ratios, which follow from them); a group missing on one side must be all zero"""
    bad = {}
    for q, sql in CHECK.items():
        full = next(n for n in truth["questions"] if n.startswith(q))
        k = KEYS[q]
        skip = k + (2 if q in ("Q2", "Q4") else 1)
        a = {key(r, k): [float(v or 0) for v in r[skip:]] for r in truth["questions"][full]}
        b = {key(r, k): [float(v or 0) for v in r[skip:]] for r in con.execute(sql).fetchall()}
        n = max(len(r) for r in a.values())
        miss = [(g, a.get(g), b.get(g)) for g in set(a) | set(b)
                if any(abs(x - y) > 0.011 for x, y in zip(a.get(g, [0] * n), b.get(g, [0] * n)))]
        bad[q] = len(miss)
        print(q, "truth rows", len(a), "wide rows", len(b), "differ", len(miss), miss[:2])
    return bad


def main(out, scale):
    d = os.path.join(out, str(scale))
    con = duckdb.connect(os.path.join(os.environ.get("H2H_DB_DIR", tempfile.gettempdir()), "scale-%s.duckdb" % scale))
    con.execute("SET memory_limit='10GB'")
    t = time.time()
    con.execute(WIDE)
    con.execute("CREATE OR REPLACE TABLE checks AS SELECT p.*, c.robot FROM payments p LEFT JOIN claims c USING (claim)")
    built = round(time.time() - t, 1)
    bad = check(con, json.load(open(os.path.join(d, "truth.json"))))
    t = time.time()
    for tb in ("wide", "checks"):
        con.execute("COPY %s TO '%s' (FORMAT parquet, COMPRESSION zstd)" % (tb, os.path.join(d, "parquet", tb + ".parquet")))
    n = con.execute("SELECT count(*) FROM wide").fetchone()[0]
    con.close()
    print("wide", n, "rows, built", built, "s, parquet", round(time.time() - t, 1), "s")
    from tableauhyperapi import Connection, CreateMode, HyperProcess, Telemetry
    t = time.time()
    with HyperProcess(telemetry=Telemetry.DO_NOT_SEND_USAGE_DATA_TO_TABLEAU) as hp:
        with Connection(hp.endpoint, os.path.join(d, "derpy-desktop.hyper"), CreateMode.CREATE_AND_REPLACE) as c:
            for tb in ("wide", "claims", "tall", "cap", "checks"):
                src = os.path.join(d, "parquet", tb + ".parquet").replace("'", "''")
                c.execute_command('CREATE TABLE "public"."%s" AS (SELECT * FROM external(\'%s\'))' % (tb, src))
    print("hyper", round(time.time() - t, 1), "s", round(os.path.getsize(os.path.join(d, "derpy-desktop.hyper")) / 2 ** 20), "MB")
    if any(bad.values()):
        sys.exit("wide does not match truth.json: %s" % bad)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
