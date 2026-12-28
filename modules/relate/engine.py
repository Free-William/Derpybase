"""The relate engine as SQL rows: the same relationships, run inside a database, so a delivery of any size fits.

relate.py holds every record in Python memory, which is fine for a 400-member sample and too much for 5 million rows.
Here each delivered feed is loaded once into its own SQLite table on disk, and the relationships are the SQL steps in
rows/engine.csv. A step with an `over` query runs once per row of it (each column, each link, each pair of dates),
with that row's fields filling the step's {placeholders} and parameters; the settings are parameters too. The only
Python is the loader, the step runner and three small functions SQLite lacks, each built from rows: shape() from the
`shape` normalizer's character map, as_day() from rows/date-shapes.csv, and REGEXP.

Relations ported so far: profile, same_as (link, not found), unique, order. test_relate.py and `engine.py compare` hold
them equal to relate.py's proposals for the same relations.

    python engine.py run --staging /tmp/gw/staging --out /tmp/relate-sql
    python engine.py compare --python /tmp/relate --sql /tmp/relate-sql
"""
import argparse
import csv
import datetime
import os
import re
import sqlite3
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import relate  # noqa: E402

PORTED = {"same_as", "unique", "order"}
OUT_COLUMNS = ["relation", "action", "feed", "column", "other_feed", "other_column", "normalizer", "value",
               "other_value", "support", "rests_on", "count", "evidence", "drop_", "k1"]


def functions(conn):
    """The three functions SQLite lacks, each read from rows."""
    spec = {r["normalizer"]: r for r in relate.NORMALIZERS}
    table = str.maketrans(spec["shape"]["from"], spec["shape"]["to"])
    shapes = relate.DATE_SHAPES
    cache = {}

    def shape(v):
        return None if v is None else v.translate(table)

    def as_day(v):
        if v is None or v == "":
            return None
        if v not in cache:
            cache[v] = relate.as_day(v, v.translate(table)) if v.translate(table) in shapes else None
            if len(cache) > 500000:
                cache.clear()
        return cache[v]

    def regexp(pattern, v):
        return v is not None and re.fullmatch(pattern, v) is not None
    conn.create_function("shape", 1, shape, deterministic=True)
    conn.create_function("as_day", 1, as_day, deterministic=True)
    conn.create_function("regexp", 2, regexp, deterministic=True)


def load(conn, staging):
    """Each feed into its own table: _rid (delivery order), _drop, _file, _line, _hdr, then one text column per column
    the feed ever sent ('' where a file lacks it, as relate.py reads it)."""
    with open(os.path.join(staging, "MANIFEST.csv"), newline="", encoding="utf-8-sig") as f:
        manifest = list(csv.DictReader(f))
    headers, files = {}, []
    for m in manifest:
        path = os.path.join(staging, m["delivery_month"], m["file"])
        if not os.path.exists(path):
            continue
        with open(path, newline="", encoding="utf-8-sig") as f:
            header = next(csv.reader(f), None)
        if not header:
            continue
        cols = headers.setdefault(m["feed"], [])
        for c in header:
            if c not in cols:
                cols.append(c)
        files.append((m, path, header))
    conn.execute("CREATE TABLE catalog (feed TEXT, col TEXT, t TEXT, c TEXT)")
    conn.execute("CREATE TABLE catalog_sig (feed TEXT, sig TEXT)")
    names = {}
    for i, (feed, cols) in enumerate(headers.items()):
        t = "f%02d" % i
        names[feed] = (t, {c: "c%03d" % j for j, c in enumerate(cols)})
        conn.execute("CREATE TABLE %s (_rid INTEGER PRIMARY KEY, _drop TEXT, _file TEXT, _line INT, _hdr TEXT, %s)" % (
            t, ", ".join("%s TEXT NOT NULL DEFAULT ''" % names[feed][1][c] for c in cols)))
        conn.executemany("INSERT INTO catalog VALUES (?,?,?,?)", [(feed, c, t, names[feed][1][c]) for c in cols])
        conn.execute("INSERT INTO catalog_sig VALUES (?,?)", (feed, " || char(31) || ".join(
            ["_hdr"] + [names[feed][1][c] for c in cols])))
    rid = 0
    for m, path, header in files:
        t, cmap = names[m["feed"]]
        sql = "INSERT INTO %s (_rid, _drop, _file, _line, _hdr, %s) VALUES (%s)" % (
            t, ", ".join(cmap[c] for c in header), ",".join("?" * (5 + len(header))))
        hdr = "\x1f".join(header)
        batch = []
        with open(path, newline="", encoding="utf-8-sig") as f:
            reader = csv.reader(f)
            next(reader)
            for i, line in enumerate(reader, start=2):
                rid += 1
                batch.append([rid, m["delivery_month"], m["file"], i, hdr] +
                             [line[j] if j < len(line) else "" for j in range(len(header))])
        conn.executemany(sql, batch)
    for feed, (t, cmap) in names.items():
        conn.execute("CREATE INDEX %s_drop ON %s (_drop)" % (t, t))
    conn.commit()
    return rid


def run(staging, out):
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, "engine.sqlite")
    if os.path.exists(path):
        os.remove(path)
    conn = sqlite3.connect(path)
    conn.execute("PRAGMA journal_mode=OFF")
    conn.execute("PRAGMA synchronous=OFF")
    conn.execute("PRAGMA cache_size=-1000000")
    conn.execute("PRAGMA temp_store=FILE")
    functions(conn)
    t0 = time.time()
    receipts = []
    n = load(conn, staging)
    receipts.append({"step": "load", "runs": 1, "seconds": round(time.time() - t0, 1), "detail": "%d records" % n})
    links = [r for r in relate.NORMALIZERS if r["kind"] == "sql" and "link" in r["use_for"].split("|")]
    conn.execute("CREATE TABLE norm_order (n TEXT, ord INT, sql TEXT)")
    conn.executemany("INSERT INTO norm_order VALUES (?,?,?)", [(r["normalizer"], i, r["sql"]) for i, r in enumerate(links)])
    conn.execute("CREATE TABLE out (%s)" % ", ".join(OUT_COLUMNS))
    params = dict(relate.SETTINGS, max_evidence=relate.MAX_EVIDENCE, kind_sample=int(relate.SETTINGS["kind_sample"]),
                  amount_shape=relate.PATTERNS["amount_shape"])
    for step in relate.rows("engine.csv"):
        t = time.time()
        drivers = [dict(zip([d[0] for d in cur.description], r)) for cur in [conn.execute(step["over"], params)]
                   for r in cur.fetchall()] if step["over"] else [{}]
        for d in drivers:
            sql = step["sql"]
            for k, v in d.items():
                sql = sql.replace("{%s}" % k, str(v))
            names = set(re.findall(r":(\w+)", sql))
            conn.execute(sql, {k: v for k, v in dict(params, **d).items() if k in names})
        conn.commit()
        receipts.append({"step": step["step"], "runs": len(drivers), "seconds": round(time.time() - t, 1), "detail": ""})
        print("%-14s x%-5d %6.1fs" % (step["step"], len(drivers), time.time() - t), flush=True)
    cur = conn.execute("SELECT %s FROM out" % ", ".join(OUT_COLUMNS))
    rows_ = [dict(zip(OUT_COLUMNS, r)) for r in cur.fetchall()]
    proposals = []
    for i, r in enumerate(sorted(rows_, key=lambda r: tuple(str(r[c]) for c in OUT_COLUMNS))):
        p = dict.fromkeys(relate.PROPOSAL_COLUMNS, "")
        p.update({c: ("" if r[c] is None else r[c]) for c in OUT_COLUMNS if c in p})
        p["drop"] = r["drop_"] or ""
        p["proposal"] = "S%06d" % (i + 1)
        p["origin"], p["approval"] = "inferred", "proposed"
        if p["count"] in ("", None):
            p["count"] = len([e for e in str(p["evidence"]).split("|") if e]) if p["evidence"] else 0
        proposals.append(p)
    relate.write(os.path.join(out, "proposals.csv"), proposals, relate.PROPOSAL_COLUMNS)
    relate.write(os.path.join(out, "receipts.csv"), receipts)
    return proposals


KEY = ["relation", "action", "feed", "column", "other_feed", "other_column", "normalizer", "value", "other_value",
       "support", "rests_on", "count", "evidence", "drop"]


def canon(p):
    out = []
    for k in KEY:
        v = "" if p.get(k) is None else str(p[k])
        if k in ("support",) and v:
            v = repr(round(float(v), 6))
        if k in ("rests_on", "count") and v:
            v = str(int(float(v)))
        out.append(v)
    return tuple(out)


def compare(python_rows, sql_rows):
    """The proposals of the ported relations, as sets: what only relate.py proposed and what only the SQL did."""
    a = {canon(p) for p in python_rows if p["relation"] in PORTED and p["action"] != "succession"}
    b = {canon(p) for p in sql_rows if p["relation"] in PORTED}
    return sorted(a - b), sorted(b - a), len(a & b)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=["run", "compare"])
    ap.add_argument("--staging")
    ap.add_argument("--out")
    ap.add_argument("--python")
    ap.add_argument("--sql")
    a = ap.parse_args(argv)
    if a.cmd == "run":
        ps = run(a.staging, a.out)
        print("%d proposals" % len(ps))
    else:
        read = lambda d: list(csv.DictReader(open(os.path.join(d, "proposals.csv"), newline="", encoding="utf-8")))
        only_py, only_sql, same = compare(read(a.python), read(a.sql))
        print("same %d, only relate.py %d, only SQL %d" % (same, len(only_py), len(only_sql)))
        for r in only_py[:8]:
            print("  py ", r[:12])
        for r in only_sql[:8]:
            print("  sql", r[:12])
        return 1 if only_py or only_sql else 0


if __name__ == "__main__":
    sys.exit(main())
