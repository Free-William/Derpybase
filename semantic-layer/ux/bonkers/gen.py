# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Bonkers: a century of invented robot health care, made from rows (rows/*.csv) in DuckDB SQL so it scales.

Synthetic (docs/33-how-we-make-synthetic-data.md). The members are robots; the conditions, procedures, code
systems and the dates things arrived are real in shape only (each row's note says so). Every value comes from
hash(key, salt), so a scale's data is the same on any machine and any thread count.

scale 1 = 10,000 robots. --years sets the span ending at --end (default 100 years, 1926-2025): any span works,
because every setting, procedure and code era carries its own dates as rows.

Tables written:
  robots    robot, born, joined, left (years)
  episodes  episode, robot, day, dx (the true condition: the answer key, never read by the rolls)
  steps     episode, step, from_setting, to_setting (the patient flow)
  lines     line, robot, episode, step, day, setting, prev, nxt (where the robot went next: discharge status),
            px, system, code, paid, unit (what a plan receives,
            busters planted: see rows/busters.csv)
"""
import argparse
import csv
import os
import tempfile
import time

import duckdb

HERE = os.path.dirname(os.path.abspath(__file__))
ROWS = os.path.join(HERE, "rows")


def rows(name):
    with open(os.path.join(ROWS, name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def u(salt, *cols):
    """a uniform 0..1 from a hash of the columns and a salt"""
    return "((hash(%s, %d) %% 1000003) / 1000003.0)" % (", ".join(cols), salt)


def curve(anchors, year, default=1.0):
    """linear between anchor years, flat outside them"""
    if not anchors:
        return default
    pts = sorted(anchors)
    if year <= pts[0][0]:
        return pts[0][1]
    if year >= pts[-1][0]:
        return pts[-1][1]
    for (y0, m0), (y1, m1) in zip(pts, pts[1:]):
        if y0 <= year <= y1:
            return m0 + (m1 - m0) * (year - y0) / (y1 - y0)
    return default


def tables(y0, y1):
    """turn the rows into per-year weight tables (cumulative lo/hi bands, so SQL picks with one range join)"""
    tr = {}
    for r in rows("trends.csv"):
        tr.setdefault((r["kind"], r["key"]), []).append((int(r["year"]), float(r["mult"])))
    settings = {r["setting"]: r for r in rows("settings.csv")}
    dx = rows("dx.csv")
    px = {r["px"]: r for r in rows("px.csv")}
    ages = rows("ages.csv")
    years = list(range(y0, y1 + 1))

    def alive(r, y):
        return int(r["from_year"]) <= y <= int(r["to_year"])

    yr = [(y, curve(tr.get(("price", "index")), y), curve(tr.get(("people", "enrolled")), y)) for y in years]
    pmax = curve(tr.get(("price", "index")), y1)

    def bands(groups):
        out = []
        for key, items in groups.items():
            tot = sum(w for _, w in items)
            if tot <= 0:
                continue
            acc = 0.0
            for val, w in items:
                if w <= 0:
                    continue
                out.append(key + (val, acc / tot, (acc + w) / tot))
                acc += w
        return out

    # condition by year and age band: base weight x trend x closeness of the band to the condition's typical age
    g = {}
    for y in years:
        for a in ages:
            mid = min((int(a["lo"]) + min(int(a["hi"]), 95)) / 2, 92)
            for d in dx:
                w = float(d["weight"]) * curve(tr.get(("dx", d["dx"])), y) * pow(2.718, -((mid - float(d["age"])) / 22) ** 2)
                g.setdefault((y, a["band"]), []).append((d["dx"], w))
    dxw = bands(g)

    # flow: next setting by year, condition group and current setting; a setting outside its years can't be entered
    groups = sorted({d["group"] for d in dx})
    trs = rows("transitions.csv")
    g = {}
    for y in years:
        for grp in groups:
            for t in trs:
                if t["group"] and t["group"] != grp:
                    continue
                to = settings[t["to"]]
                if not alive(to, y) or not alive(settings[t["from"]], y):
                    continue
                w = float(t["weight"]) * curve(tr.get(("setting", t["to"])), y)
                g.setdefault((y, grp, t["from"]), {}).setdefault(t["to"], 0.0)
                g[(y, grp, t["from"])][t["to"]] += w
    trw = bands({k: list(v.items()) for k, v in g.items()})

    # procedures: the condition's pairings at that setting, plus the setting's own generic line
    prs = rows("pairs.csv")
    g = {}
    for y in years:
        for d in dx:
            for s, srow in settings.items():
                if not srow["generic_px"] or not alive(srow, y):
                    continue
                items = [(srow["generic_px"], 4.0)]
                for p in prs:
                    if p["dx"] == d["dx"] and p["setting"] == s and alive(px[p["px"]], y):
                        items.append((p["px"], float(p["weight"]) * curve(tr.get(("px", p["px"])), y)))
                g[(y, d["dx"], s)] = items
    pxw = bands(g)
    return dict(yr=yr, pmax=pmax, dxw=dxw, trw=trw, pxw=pxw, dx=dx, px=px, settings=settings, ages=ages,
                groups={d["dx"]: d["group"] for d in dx})


def load(con, name, cols, data):
    """a small rows-derived table, through a CSV file (executemany is far slower for 100k rows)"""
    con.execute(f"CREATE OR REPLACE TABLE {name} ({cols})")
    if data:
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, name + ".csv")
            with open(path, "w", newline="", encoding="utf-8") as f:
                csv.writer(f).writerows(data)
            con.execute(f"COPY {name} FROM '{path}' (HEADER false)")


def build(con, scale=1.0, years=100, end=2025, steps_max=6, log=print):
    y0, y1 = end - years + 1, end
    con.execute("SET enable_progress_bar = false")
    T = tables(y0, y1)
    t = time.time()
    load(con, "yr", "year INT, price DOUBLE, enrolled DOUBLE", T["yr"])
    load(con, "dxw", "year INT, band VARCHAR, dx VARCHAR, lo DOUBLE, hi DOUBLE", T["dxw"])
    load(con, "trw", "year INT, grp VARCHAR, frm VARCHAR, dst VARCHAR, lo DOUBLE, hi DOUBLE", T["trw"])
    load(con, "pxw", "year INT, dx VARCHAR, setting VARCHAR, px VARCHAR, lo DOUBLE, hi DOUBLE", T["pxw"])
    load(con, "grp", "dx VARCHAR, grp VARCHAR", list(T["groups"].items()))
    load(con, "ages", "band VARCHAR, lo INT, hi INT", [(a["band"], int(a["lo"]), int(a["hi"])) for a in T["ages"]])
    load(con, "pxcost", "px VARCHAR, cost DOUBLE", [(k, float(v["cost"])) for k, v in T["px"].items()])
    load(con, "dxcode", "dx VARCHAR, label VARCHAR, icd9 VARCHAR, icd10 VARCHAR",
         [(d["dx"], d["label"], d["icd9"], d["icd10"]) for d in T["dx"]])
    # join year: inverse of the enrolled curve (more robots join as the plan grows)
    tot = sum(e for _, _, e in T["yr"])
    acc, ystart = 0.0, []
    for y, _, e in T["yr"]:
        ystart.append((y, acc / tot, (acc + e) / tot))
        acc += e
    load(con, "ystart", "year INT, lo DOUBLE, hi DOUBLE", ystart)
    n = int(10000 * scale)
    con.execute(f"""CREATE OR REPLACE TABLE robots AS
      WITH r AS (SELECT range AS robot, {u(1, 'range')} AS a, {u(2, 'range')} AS b, {u(3, 'range')} AS c FROM range({n}))
      SELECT r.robot, s.year - CAST(floor(r.b * 86) AS INT) AS born, s.year AS joined,
             LEAST({y1}, s.year + CAST(floor(-ln(1 - r.c * 0.999) * 14) AS INT)) AS left_year
      FROM r ASOF JOIN ystart s ON r.a >= s.lo""")
    # episodes: up to 3 a robot-year, likelier with age
    con.execute(f"""CREATE OR REPLACE TABLE ep0 AS
      SELECT r.robot, y.year, k, y.year - r.born AS age
      FROM robots r, range(r.joined, r.left_year + 1) y(year), range(3) t(k)
      WHERE {u(4, 'r.robot', 'y.year', 'k')} < 0.15 + 0.006 * (y.year - r.born)""")
    con.execute(f"""CREATE OR REPLACE TABLE episodes AS
      WITH e AS (SELECT e.*, a.band, {u(6, 'e.robot', 'e.year', 'e.k')} AS pick
                 FROM ep0 e JOIN ages a ON e.age BETWEEN a.lo AND a.hi)
      SELECT row_number() OVER (ORDER BY e.robot, e.year, e.k) AS episode, e.robot,
             CAST(make_date(e.year, 1, 1) + CAST(floor({u(5, 'e.robot', 'e.year', 'e.k')} * 340) AS INT) AS DATE) AS day,
             w.dx, e.band
      FROM e ASOF JOIN dxw w ON w.year = e.year AND w.band = e.band AND e.pick >= w.lo""")
    con.execute("DROP TABLE ep0")
    log(f"  robots {n:,}, episodes {con.execute('SELECT count(*) FROM episodes').fetchone()[0]:,} ({time.time() - t:.1f}s)")
    # the flow: walk the transition table one step at a time until home or death
    con.execute("""CREATE OR REPLACE TABLE steps (episode BIGINT, step INT, frm VARCHAR, dst VARCHAR)""")
    con.execute("""CREATE OR REPLACE TEMP TABLE cur AS
      SELECT e.episode, year(e.day) AS year, g.grp, 'home' AS at FROM episodes e JOIN grp g USING (dx)""")
    for k in range(steps_max):
        last = k == steps_max - 1
        # an ASOF join picks the band whose lo is the largest at or below the hash: no row blow-up at any scale
        con.execute(f"""CREATE OR REPLACE TEMP TABLE nxt AS
          SELECT c.episode, c.year, c.grp, c.at AS frm,
                 {"CASE WHEN w.dst IN ('home','death') THEN w.dst ELSE 'home' END" if last else "w.dst"} AS dst
          FROM (SELECT *, {u(7, 'episode', str(k))} AS pick FROM cur) c
          ASOF JOIN trw w ON w.year = c.year AND w.grp = c.grp AND w.frm = c.at AND c.pick >= w.lo""")
        con.execute(f"INSERT INTO steps SELECT episode, {k}, frm, dst FROM nxt")
        con.execute("""CREATE OR REPLACE TEMP TABLE cur AS SELECT episode, year, grp, dst AS at FROM nxt
                       WHERE dst NOT IN ('home', 'death')""")
    log(f"  steps {con.execute('SELECT count(*) FROM steps').fetchone()[0]:,} ({time.time() - t:.1f}s)")
    # lines: one or two procedures at each setting the robot passed through
    con.execute(f"""CREATE OR REPLACE TABLE lines0 AS
      WITH s AS (SELECT s.episode, e.robot, s.step, CAST(e.day + 3 * s.step AS DATE) AS day, year(e.day) AS year,
                        s.dst AS setting, s.frm AS prev, e.dx, j, {u(8, 's.episode', 's.step', 'j')} AS pick
                 FROM steps s JOIN episodes e USING (episode), range(6) t(j)
                 WHERE s.dst NOT IN ('home', 'death') AND (j = 0 OR {u(9, 's.episode', 's.step', 'j')} < 0.6 / j))
      SELECT s.episode, s.robot, s.step, s.day, s.setting, s.prev, p.px, s.dx, s.j
      FROM s ASOF JOIN pxw p ON p.year = s.year AND p.dx = s.dx AND p.setting = s.setting AND s.pick >= p.lo""")
    # B03: drop care after death, except a planted few that keep one later episode
    con.execute("""CREATE OR REPLACE TABLE died AS SELECT e.robot, min(CAST(e.day + 3 * s.step AS DATE)) AS day
                   FROM steps s JOIN episodes e USING (episode) WHERE s.dst = 'death' GROUP BY 1""")
    con.execute(f"""DELETE FROM lines0 WHERE episode IN (
        SELECT e.episode FROM episodes e JOIN died d USING (robot)
        WHERE e.day > d.day AND NOT ({u(10, 'e.robot')} < 0.005
          AND e.episode = (SELECT min(e2.episode) FROM episodes e2 WHERE e2.robot = e.robot AND e2.day > d.day)))""")
    # the coded line, as a plan would receive it (code system by service date; B01, B02, B04, B05, B06 planted)
    con.execute(f"""CREATE OR REPLACE TABLE lines AS
      WITH l AS (SELECT row_number() OVER (ORDER BY l.episode, l.step, j) AS line, l.*, n.dst AS nxt, c.label, c.icd9, c.icd10, x.cost
                 FROM lines0 l JOIN dxcode c USING (dx) JOIN pxcost x USING (px)
                 JOIN steps n ON n.episode = l.episode AND n.step = l.step + 1)
      SELECT line, robot, episode, step, day, setting, prev, nxt, px,
        CASE WHEN day < DATE '1979-01-01' THEN 'words' WHEN day < DATE '2015-10-01' THEN 'ICD-9-CM' ELSE 'ICD-10-CM' END AS system,
        CASE WHEN day < DATE '1979-01-01' THEN
               CASE WHEN {u(11, 'line')} < 0.02 THEN lower(label) || 'e' ELSE label END
             WHEN day < DATE '2015-10-01' THEN icd9
             WHEN icd10 = 'M54.5' AND day >= DATE '2021-10-01' AND {u(12, 'line')} >= 0.02 THEN 'M54.50'
             ELSE icd10 END AS code,
        CAST(round(cost * (SELECT price FROM yr WHERE yr.year = year(l.day)) / {T['pmax']}
                   * exp(0.35 * ({u(13, 'line')} - 0.5) * 2)
                   * CASE WHEN year(day) = 1974 AND month(day) = 3 THEN 100 ELSE 1 END, 2) AS DECIMAL(14,2)) AS paid,
        CASE WHEN year(day) = 1974 AND month(day) = 3 THEN 'cents' ELSE 'dollars' END AS unit
      FROM l
      WHERE NOT (day >= DATE '1987-07-01' AND day < DATE '1987-10-01')""")
    con.execute(f"INSERT INTO lines SELECT * FROM lines WHERE {u(14, 'line')} < 0.01")
    con.execute("DROP TABLE lines0")
    nl = con.execute("SELECT count(*) FROM lines").fetchone()[0]
    log(f"  lines {nl:,} ({time.time() - t:.1f}s)")
    return dict(robots=n, lines=nl, seconds=time.time() - t, y0=y0, y1=y1)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--scale", type=float, default=1)
    ap.add_argument("--years", type=int, default=100)
    ap.add_argument("--end", type=int, default=2025)
    ap.add_argument("--db", default=os.path.join(HERE, "out", "bonkers.duckdb"))
    ap.add_argument("--memory", help="DuckDB memory_limit, e.g. 8GB")
    ap.add_argument("--threads", type=int)
    a = ap.parse_args()
    os.makedirs(os.path.dirname(a.db), exist_ok=True)
    if os.path.exists(a.db):
        os.remove(a.db)
    con = duckdb.connect(a.db)
    if a.memory:
        con.execute(f"SET memory_limit = '{a.memory}'")
    if a.threads:
        con.execute(f"SET threads = {a.threads}")
    print(build(con, a.scale, a.years, a.end))
