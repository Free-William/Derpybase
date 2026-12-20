# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Gearwell-at-scale: invented robots for the cross-source semantic layer stress test (fork studio-scale-layer).

Synthetic, robot-themed like Gearwell (how we make synthetic data: docs/33-how-we-make-synthetic-data.md), made in
DuckDB SQL so it scales: scale 1 = 5,000 robots over 60 months; scale 200 = a million robots, ~51M member-months.
Every value comes from hash(robot, salt), so a scale's data is the same every time, on any machine, any thread count.

Six sources, on purpose at different grains and with different keys:
  tall      the hybrid Derpy table: one row per robot, attribute and time span (county, dual status, rate cell,
            chronic flags packed into one int), with approval and held rows (a county code nobody can map)
  mm        member-months (the 834 roster): robot x month
  claims    events: service day, paid day, money, with voids and replacements that net out
  cap       the 820 capitation: robot x coverage month, paid in a later month, with retro takebacks
  payments  cash: checks against claims (by claim id, not robot), some with no claim id at all
  ledger    the general ledger: account x period, no robot key at all (accruals, IBNR)
Busters are rows in busters.csv. statements() gives the same SQL for a page to run in a browser tab."""
import argparse
import os
import time

import duckdb

MONTHS = 60
START = "2022-01-01"


def u(salt, *cols):
    """a uniform 0..1 from a hash of the columns and a salt"""
    return "(hash(%s, %d) %% 1000000) / 1000000.0" % (", ".join(cols), salt)


class Collect:
    """stands in for a connection: keeps the statements instead of running them"""
    def __init__(self):
        self.sql = []

    def execute(self, q):
        self.sql.append(q)


def statements(n="__N__"):
    """the generator as plain SQL statements, robots = n (a page replaces __N__ and runs them in DuckDB-WASM)"""
    c = Collect()
    build(c, None, n)
    return c.sql


def build(con, scale, n=None):
    n = n if n is not None else 5000 * scale
    con.execute(f"CREATE OR REPLACE TABLE robots AS SELECT range AS robot FROM range({n})")
    # enrollment span per robot: start month and length
    con.execute(f"""CREATE OR REPLACE TABLE spans AS SELECT robot,
        CAST(floor({u(1, 'robot')} * 40) AS INT) AS m0,
        LEAST({MONTHS}, CAST(floor({u(1, 'robot')} * 40) AS INT) + 6 + CAST(floor({u(2, 'robot')} * 60) AS INT)) AS m1
      FROM robots""")
    con.execute(f"""CREATE OR REPLACE TABLE mm AS
      SELECT s.robot, CAST(date_add(DATE '{START}', INTERVAL (m) MONTH) AS DATE) AS month,
        CASE WHEN {u(3, 's.robot')} < 0.55 THEN 'ABD-dual' WHEN {u(3, 's.robot')} < 0.85 THEN 'ABD-non-dual' ELSE 'LTSS' END AS rate_cell
      FROM spans s, range(s.m0, s.m1) t(m)""")
    # the hybrid Derpy tall table: county moves once for some robots, dual status flips, chronic flags packed
    con.execute(f"""CREATE OR REPLACE TABLE tall AS
      WITH c AS (SELECT robot, m0, m1, CAST(floor({u(4, 'robot')} * 88) AS INT) AS county0,
               CAST(floor({u(5, 'robot')} * 88) AS INT) AS county1,
               CASE WHEN {u(6, 'robot')} < 0.15 THEN m0 + CAST(floor({u(7, 'robot')} * (m1 - m0)) AS INT) END AS moved
             FROM spans)
      SELECT robot AS entity, 'county' AS attr,
             CASE WHEN {u(8, 'robot')} < 0.01 THEN NULL ELSE 'C' || lpad(CAST(county0 AS VARCHAR), 2, '0') END AS value,
             CAST(date_add(DATE '{START}', INTERVAL (m0) MONTH) AS DATE) AS valid_from,
             CAST(date_add(DATE '{START}', INTERVAL (COALESCE(moved, m1)) MONTH) AS DATE) AS valid_to,
             'approved' AS approval,
             CASE WHEN {u(8, 'robot')} < 0.01 THEN 'B04 county code nobody can map' END AS hold
        FROM c
      UNION ALL
      SELECT robot, 'county', 'C' || lpad(CAST(county1 AS VARCHAR), 2, '0'),
             CAST(date_add(DATE '{START}', INTERVAL (moved) MONTH) AS DATE), CAST(date_add(DATE '{START}', INTERVAL (m1) MONTH) AS DATE),
             CASE WHEN {u(9, 'robot')} < 0.2 THEN 'proposed' ELSE 'approved' END, NULL
        FROM c WHERE moved IS NOT NULL
      UNION ALL
      SELECT robot, 'dual', CASE WHEN {u(10, 'robot')} < 0.6 THEN 'full' ELSE 'none' END,
             CAST(date_add(DATE '{START}', INTERVAL (m0) MONTH) AS DATE), CAST(date_add(DATE '{START}', INTERVAL (m1) MONTH) AS DATE), 'approved', NULL
        FROM c
      UNION ALL
      SELECT robot, 'chronic bits', CAST(CAST(floor({u(11, 'robot')} * 1024) AS INT) & CAST(floor({u(12, 'robot')} * 1024) AS INT) AS VARCHAR),
             CAST(date_add(DATE '{START}', INTERVAL (m0) MONTH) AS DATE), CAST(date_add(DATE '{START}', INTERVAL (m1) MONTH) AS DATE), 'approved', NULL
        FROM c""")
    # claims: ~1.2 a member-month; 3% voided and replaced (B13), paid 0-400 days later with a long tail (B01)
    con.execute(f"""CREATE OR REPLACE TABLE claims0 AS
      SELECT row_number() OVER (ORDER BY robot, month, k) AS claim, robot,   -- ordered: an unordered number changed with the thread count (Codex review 12-19)
        CAST(month + CAST(floor({u(13, 'robot', 'CAST(month AS VARCHAR)', 'k')} * 28) AS INT) AS DATE) AS service_day,
        CAST(round(exp(4.6 + 4.2 * {u(14, 'robot', 'CAST(month AS VARCHAR)', 'k')}), 2) AS DECIMAL(12,2)) AS paid,
        CASE WHEN {u(15, 'robot', 'CAST(month AS VARCHAR)', 'k')} < 0.6 THEN 'professional'
             WHEN {u(15, 'robot', 'CAST(month AS VARCHAR)', 'k')} < 0.85 THEN 'pharmacy'
             WHEN {u(15, 'robot', 'CAST(month AS VARCHAR)', 'k')} < 0.95 THEN 'outpatient' ELSE 'inpatient' END AS category,
        CAST(floor(-ln(1 - {u(16, 'robot', 'CAST(month AS VARCHAR)', 'k')} * 0.999) * 35) AS INT) AS lag
      FROM mm, range(3) t(k) WHERE {u(17, 'robot', 'CAST(month AS VARCHAR)', 'k')} < 0.4""")
    con.execute(f"""CREATE OR REPLACE TABLE claims AS
      SELECT claim, robot, service_day, CAST(service_day + lag AS DATE) AS paid_day, paid, category, 'original' AS status, NULL::BIGINT AS replaces FROM claims0
      UNION ALL SELECT claim + 1000000000, robot, service_day, CAST(service_day + lag + 45 AS DATE), -paid, category, 'void', claim FROM claims0 WHERE {u(18, 'claim')} < 0.03
      UNION ALL SELECT claim + 2000000000, robot, service_day, CAST(service_day + lag + 46 AS DATE), CAST(paid * 0.9 AS DECIMAL(12,2)), category, 'replacement', claim FROM claims0 WHERE {u(18, 'claim')} < 0.03""")
    con.execute("DROP TABLE claims0")
    # capitation (820): by coverage month, paid the next month; 2% retro takebacks paid months later (B22)
    con.execute(f"""CREATE OR REPLACE TABLE cap AS
      SELECT mm.robot, mm.month AS coverage_month, CAST(mm.month + INTERVAL 1 MONTH AS DATE) AS paid_month,
        CAST(CASE mm.rate_cell WHEN 'ABD-dual' THEN 1450 WHEN 'ABD-non-dual' THEN 2100 ELSE 5200 END AS DECIMAL(12,2)) AS amount
      FROM mm
      UNION ALL
      SELECT mm.robot, mm.month, CAST(mm.month + INTERVAL (2 + CAST(floor({u(19, 'robot', 'CAST(month AS VARCHAR)')} * 9) AS INT)) MONTH AS DATE),
        CAST(-CASE mm.rate_cell WHEN 'ABD-dual' THEN 1450 WHEN 'ABD-non-dual' THEN 2100 ELSE 5200 END AS DECIMAL(12,2))
      FROM mm WHERE {u(20, 'robot', 'CAST(month AS VARCHAR)')} < 0.02""")
    # payments: cash by check against claim ids; 1% of checks carry no claim id (B30)
    con.execute(f"""CREATE OR REPLACE TABLE payments AS
      SELECT claim + 7 AS check_no, CASE WHEN {u(21, 'claim')} < 0.01 THEN NULL ELSE claim END AS claim,
        CAST(paid_day + CAST(floor({u(22, 'claim')} * 6) AS INT) AS DATE) AS check_day, paid AS amount
      FROM claims""")
    # ledger: account x period, accruals and a reserve, no robot key
    con.execute(f"""CREATE OR REPLACE TABLE ledger AS
      WITH p AS (SELECT CAST(date_add(DATE '{START}', INTERVAL (m) MONTH) AS DATE) AS period FROM range({MONTHS}) t(m)),
      cr AS (SELECT coverage_month AS period, sum(amount) AS v FROM cap GROUP BY 1),
      ci AS (SELECT date_trunc('month', service_day) AS period, sum(paid) AS v FROM claims GROUP BY 1)
      SELECT p.period, 'capitation revenue' AS account, CAST(cr.v * (1 + ({u(23, 'CAST(p.period AS VARCHAR)')} - 0.5) * 0.01) AS DECIMAL(14,2)) AS amount FROM p JOIN cr USING (period)
      UNION ALL SELECT p.period, 'claims expense', CAST(ci.v * 1.04 AS DECIMAL(14,2)) FROM p JOIN ci USING (period)
      UNION ALL SELECT p.period, 'IBNR reserve change', CAST(ci.v * (0.02 + {u(24, 'CAST(p.period AS VARCHAR)')} * 0.03) AS DECIMAL(14,2)) FROM p JOIN ci USING (period)
      UNION ALL SELECT p.period, 'admin expense', CAST(cr.v * 0.08 AS DECIMAL(14,2)) FROM p JOIN cr USING (period)""")
    con.execute("DROP TABLE spans")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scale", type=int, default=1)
    ap.add_argument("--db", default=None)
    a = ap.parse_args()
    db = a.db or "/tmp/scale-%d.duckdb" % a.scale
    if os.path.exists(db):
        os.remove(db)
    con = duckdb.connect(db)
    t = time.time()
    build(con, a.scale)
    rows = {tb: con.execute("SELECT count(*) FROM " + tb).fetchone()[0] for tb in ["robots", "tall", "mm", "claims", "cap", "payments", "ledger"]}
    con.close()
    print({"scale": a.scale, "seconds": round(time.time() - t, 1), "rows": rows, "bytes": os.path.getsize(db)})


if __name__ == "__main__":
    main()
