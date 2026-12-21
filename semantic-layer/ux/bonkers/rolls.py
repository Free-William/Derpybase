# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Read the lines the way a plan must (crosswalk by date, holds instead of guesses) and roll them for the page.

The rolls never read episodes.dx (the answer key): each line's condition comes from its code through the dated
crosswalk built from rows/dx.csv, rows/eras.csv and rows/code_changes.csv. Busters (rows/busters.csv) are
handled here, and every line that can't be read honestly lands in holds with its buster id.

Rolls (each measure additive at its grain, so the page can add them up any way without double counting):
  steps  year, band, dx, prev, setting, nxt -> steps (an episode passing through a setting), lines, paid
  procs  year, band, dx, prev, setting, nxt, px -> lines, paid
  years  year -> robots enrolled, robots with care, deaths (distinct counts, exact only at this grain)
  holds  year, buster -> lines
"""
import csv
import os
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROWS = os.path.join(HERE, "rows")


def rows(name):
    with open(os.path.join(ROWS, name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def crosswalk():
    """(system, code, dx, valid_from, valid_to) from the rows: one row per code per era"""
    eras = {r["system"]: r for r in rows("eras.csv")}
    changed = {(r["dx"], r["system"]) for r in rows("code_changes.csv")}
    out = []
    for d in rows("dx.csv"):
        for system, code in (("words", d["label"]), ("ICD-9-CM", d["icd9"]), ("ICD-10-CM", d["icd10"])):
            if code and (d["dx"], system) not in changed:
                out.append((system, code, d["dx"], eras[system]["from"], eras[system]["to"]))
    for r in rows("code_changes.csv"):
        out.append((r["system"], r["code"], r["dx"], r["from"], r["to"]))
    return out


def build(con, log=print):
    t = time.time()
    con.execute("CREATE OR REPLACE TABLE xwalk (system VARCHAR, code VARCHAR, dx VARCHAR, vfrom DATE, vto DATE)")
    con.executemany("INSERT INTO xwalk VALUES (?, ?, ?, ?, ?)", crosswalk())
    # B04 one row per line id; B06 cents read as cents; B07/B05 dated crosswalk; B01 unmapped words held;
    # B03 care after the roster's death day held
    con.execute("""CREATE OR REPLACE TABLE read AS
      WITH one AS (SELECT * FROM lines QUALIFY row_number() OVER (PARTITION BY line) = 1)
      SELECT o.line, o.robot, o.episode, o.step, o.day, year(o.day) AS year, o.setting, o.prev, o.nxt, o.px,
             x.dx, a.band,
             CASE WHEN o.unit = 'cents' THEN o.paid / 100 ELSE o.paid END AS paid,
             CASE WHEN x.dx IS NULL AND o.system = 'words' THEN 'B01'
                  WHEN x.dx IS NULL THEN 'B05'
                  WHEN d.day IS NOT NULL AND o.day > d.day THEN 'B03' END AS hold
      FROM one o
      LEFT JOIN xwalk x ON x.system = o.system AND x.code = o.code AND o.day BETWEEN x.vfrom AND x.vto
      LEFT JOIN died d ON d.robot = o.robot
      JOIN robots r ON r.robot = o.robot
      JOIN ages a ON year(o.day) - r.born BETWEEN a.lo AND a.hi""")
    con.execute("""CREATE OR REPLACE TABLE r_steps AS
      SELECT year, band, dx, prev, setting, nxt, count(DISTINCT (episode, step)) AS steps, count(*) AS lines,
             sum(paid) AS paid
      FROM read WHERE hold IS NULL GROUP BY ALL""")
    con.execute("""CREATE OR REPLACE TABLE r_procs AS
      SELECT year, band, dx, prev, setting, nxt, px, count(*) AS lines, sum(paid) AS paid
      FROM read WHERE hold IS NULL GROUP BY ALL""")
    con.execute("""CREATE OR REPLACE TABLE r_years AS
      WITH e AS (SELECT y.year, count(*) AS enrolled FROM robots r, range(r.joined, r.left_year + 1) y(year) GROUP BY 1),
           c AS (SELECT year, count(DISTINCT robot) AS cared FROM read WHERE hold IS NULL GROUP BY 1),
           d AS (SELECT year(day) AS year, count(*) AS deaths FROM died GROUP BY 1)
      SELECT e.year, e.enrolled, coalesce(c.cared, 0) AS cared, coalesce(d.deaths, 0) AS deaths
      FROM e LEFT JOIN c USING (year) LEFT JOIN d USING (year) ORDER BY 1""")
    con.execute("""CREATE OR REPLACE TABLE r_holds AS
      SELECT year, hold AS buster, count(*) AS lines FROM read WHERE hold IS NOT NULL GROUP BY ALL
      UNION ALL SELECT year(day), 'B04', count(*) - count(DISTINCT line) FROM lines GROUP BY 1 HAVING count(*) > count(DISTINCT line)""")
    n = {k: con.execute(f"SELECT count(*) FROM {k}").fetchone()[0] for k in ("r_steps", "r_procs", "r_years", "r_holds")}
    log(f"  rolls {n} ({time.time() - t:.1f}s)")
    return n
